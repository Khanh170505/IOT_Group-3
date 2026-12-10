using System.Security.Claims;
using System.Threading.RateLimiting;
using Iaq.Api.Domain;
using Iaq.Api.Persistence;
using Iaq.Api.Services;
using Microsoft.AspNetCore.Antiforgery;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);
builder.Services.Configure<Microsoft.AspNetCore.Routing.RouteHandlerOptions>(o =>
    o.ThrowOnBadRequest = true
);
builder.Services.ConfigureHttpJsonOptions(o => Wire.Configure(o.SerializerOptions));
builder.Services.AddDbContext<IaqDb>(o =>
    o.UseNpgsql(
        builder.Configuration.GetConnectionString("Iaq")
            ?? throw new InvalidOperationException("ConnectionStrings:Iaq required")
    )
);
builder.Services.AddScoped<Ingestion>();
builder.Services.AddSingleton<MqttWorker>();
builder.Services.AddHostedService(s => s.GetRequiredService<MqttWorker>());
builder.Services.AddHostedService<Retention>();
builder
    .Services.AddAuthentication(CookieAuthenticationDefaults.AuthenticationScheme)
    .AddCookie(o =>
    {
        o.Cookie.Name = "iaq.session";
        o.Cookie.HttpOnly = true;
        o.Cookie.SecurePolicy = CookieSecurePolicy.Always;
        o.Cookie.SameSite = SameSiteMode.Strict;
        o.ExpireTimeSpan = TimeSpan.FromHours(8);
        o.SlidingExpiration = false;
        o.Events.OnRedirectToLogin = c =>
        {
            c.Response.StatusCode = 401;
            return c.Response.WriteAsJsonAsync(new { error = "Authentication required" });
        };
        o.Events.OnRedirectToAccessDenied = c =>
        {
            c.Response.StatusCode = 403;
            return c.Response.WriteAsJsonAsync(new { error = "Forbidden" });
        };
    });
builder.Services.AddAuthorization();
builder.Services.AddAntiforgery(o =>
{
    o.HeaderName = "X-CSRF-TOKEN";
    o.Cookie.SecurePolicy = CookieSecurePolicy.Always;
    o.Cookie.SameSite = SameSiteMode.Strict;
});
builder
    .Services.AddDataProtection()
    .SetApplicationName("iaq-local")
    .PersistKeysToFileSystem(
        new DirectoryInfo(
            builder.Configuration["DataProtection:KeyPath"]
                ?? throw new InvalidOperationException("DataProtection:KeyPath required")
        )
    );
builder.Services.AddRateLimiter(o =>
{
    o.RejectionStatusCode = 429;
    o.AddPolicy(
        "login",
        c =>
            RateLimitPartition.GetFixedWindowLimiter(
                c.Connection.RemoteIpAddress?.ToString() ?? "unknown",
                _ => new FixedWindowRateLimiterOptions
                {
                    PermitLimit = 5,
                    Window = TimeSpan.FromMinutes(1),
                    QueueLimit = 0,
                }
            )
    );
    o.OnRejected = async (c, ct) =>
        await c.HttpContext.Response.WriteAsJsonAsync(
            new { error = "Too many login attempts; retry later" },
            ct
        );
});
var username = builder.Configuration["Auth:Username"];
var passwordHash = builder.Configuration["Auth:PasswordHash"];
if (string.IsNullOrWhiteSpace(username) || string.IsNullOrWhiteSpace(passwordHash))
    throw new InvalidOperationException("Auth:Username and Auth:PasswordHash required");
var app = builder.Build();
using (var scope = app.Services.CreateScope())
{
    var db = scope.ServiceProvider.GetRequiredService<IaqDb>();
    await db.Database.MigrateAsync();
    await db.Seed(CancellationToken.None);
}
app.Use(
    async (context, next) =>
    {
        try
        {
            await next();
        }
        catch (BadHttpRequestException ex)
        {
            context.Response.StatusCode = 400;
            await context.Response.WriteAsJsonAsync(new { error = ex.Message });
        }
        catch (Exception ex)
        {
            app.Logger.LogError(ex, "Request failed");
            if (!context.Response.HasStarted)
            {
                context.Response.StatusCode = 503;
                await context.Response.WriteAsJsonAsync(
                    new { error = "Service temporarily unavailable" }
                );
            }
        }
    }
);
app.UseHsts();
app.UseHttpsRedirection();
app.UseDefaultFiles();
app.UseStaticFiles();
app.UseAuthentication();
app.UseAuthorization();
app.UseRateLimiter();
app.Use(
    async (context, next) =>
    {
        if (
            context.Request.Path.StartsWithSegments("/api")
            && context.Request.Method is "POST" or "PUT" or "DELETE" or "PATCH"
        )
        {
            try
            {
                await context
                    .RequestServices.GetRequiredService<IAntiforgery>()
                    .ValidateRequestAsync(context);
            }
            catch (AntiforgeryValidationException)
            {
                context.Response.StatusCode = 403;
                await context.Response.WriteAsJsonAsync(new { error = "Invalid CSRF token" });
                return;
            }
        }
        await next();
    }
);
app.MapGet(
    "/api/session",
    (HttpContext c, IAntiforgery af) =>
        new
        {
            authenticated = c.User.Identity?.IsAuthenticated ?? false,
            username = c.User.Identity?.Name,
            csrf_token = af.GetAndStoreTokens(c).RequestToken,
        }
);
app.MapPost(
        "/api/login",
        async (Login input, HttpContext c) =>
        {
            if (
                string.IsNullOrWhiteSpace(input.Username)
                || string.IsNullOrEmpty(input.Password)
                || input.Username.Length > 128
                || input.Password.Length > 1024
            )
                return Results.BadRequest(
                    new { error = "Username and password are required within allowed limits" }
                );
            var valid = false;
            if (input.Password is not null && input.Password.Length <= 1024)
                try
                {
                    valid =
                        new PasswordHasher<string>().VerifyHashedPassword(
                            username!,
                            passwordHash!,
                            input.Password
                        ) != PasswordVerificationResult.Failed;
                }
                catch (FormatException) { }
            if (input.Username != username || !valid)
                return Results.Json(new { error = "Invalid credentials" }, statusCode: 401);
            await c.SignInAsync(
                CookieAuthenticationDefaults.AuthenticationScheme,
                new ClaimsPrincipal(
                    new ClaimsIdentity(
                        new[] { new Claim(ClaimTypes.Name, username!) },
                        CookieAuthenticationDefaults.AuthenticationScheme
                    )
                )
            );
            return Results.Ok(new { authenticated = true });
        }
    )
    .RequireRateLimiting("login");
app.MapPost(
        "/api/logout",
        async (HttpContext c) =>
        {
            await c.SignOutAsync();
            return Results.Ok(new { authenticated = false });
        }
    )
    .RequireAuthorization();
app.MapGet(
    "/healthz",
    async (IaqDb db, MqttWorker mqtt, CancellationToken ct) =>
    {
        var available = await db.Database.CanConnectAsync(ct);
        var ok = available && mqtt.Connected;
        return Results.Json(
            new
            {
                status = ok ? "ok" : "degraded",
                database = available,
                mqtt = mqtt.Connected,
            },
            statusCode: ok ? 200 : 503
        );
    }
);
DeviceEndpoints.Map(app);
app.Run();

public sealed record Login(
    [property: System.Text.Json.Serialization.JsonRequired] string? Username,
    [property: System.Text.Json.Serialization.JsonRequired] string? Password
);

public partial class Program { }
