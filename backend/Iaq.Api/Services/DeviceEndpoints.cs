using System.Data;
using System.Text.Json;
using Iaq.Api.Domain;
using Iaq.Api.Persistence;
using Microsoft.EntityFrameworkCore;

namespace Iaq.Api.Services;

public static class DeviceEndpoints
{
    static IResult Missing() => Results.NotFound(new { error = "Unknown device or command" });

    static IResult Invalid(string error) => Results.BadRequest(new { error });

    static bool Old(DateTimeOffset? at, DateTimeOffset now) =>
        at is null || now - at >= TimeSpan.FromSeconds(180);

    static object Active(AlertState a) =>
        new
        {
            a.Metric,
            a.OpenedAt,
            a.LastValue,
        };

    static object Status(StatusRequest r, DateTimeOffset now) =>
        new
        {
            r.CommandId,
            state = r.RepliedAt.HasValue ? "replied"
            : now - r.RequestedAt >= TimeSpan.FromSeconds(15) ? "timeout"
            : "pending",
            r.RequestedAt,
            r.RepliedAt,
            reply = r.ReplyJson is null
                ? (JsonElement?)null
                : JsonSerializer.Deserialize<JsonElement>(r.ReplyJson),
        };

    public static void Map(WebApplication app)
    {
        var api = app.MapGroup("/api/devices").RequireAuthorization();
        api.MapGet(
            "",
            async (IaqDb db, CancellationToken ct) =>
            {
                var devices = await db
                    .Devices.AsNoTracking()
                    .OrderBy(d => d.DeviceId)
                    .ToListAsync(ct);
                var now = DateTimeOffset.UtcNow;
                return Results.Ok(
                    devices.Select(d => new
                    {
                        d.DeviceId,
                        d.Name,
                        d.LastContactAt,
                        offline = Old(d.LastContactAt, now),
                        stale = Old(d.LatestMeasuredAt, now),
                        source = d.LatestJson is null
                            ? null
                            : JsonDocument
                                .Parse(d.LatestJson)
                                .RootElement.GetProperty("source")
                                .GetString(),
                    })
                );
            }
        );
        api.MapGet(
            "/{id}/latest",
            async (string id, IaqDb db, CancellationToken ct) =>
            {
                // Read the latest measurement and alerts from the same database snapshot.
                await using var snapshot = await db.Database.BeginTransactionAsync(
                    IsolationLevel.RepeatableRead,
                    ct
                );
                await db.Database.ExecuteSqlRawAsync("SET TRANSACTION READ ONLY", ct);
                var d = await db
                    .Devices.AsNoTracking()
                    .SingleOrDefaultAsync(x => x.DeviceId == id, ct);
                if (d is null)
                    return Missing();
                var now = DateTimeOffset.UtcNow;
                var alerts = await db
                    .AlertStates.AsNoTracking()
                    .Where(x => x.DeviceId == id && x.Active)
                    .ToListAsync(ct);
                await snapshot.CommitAsync(ct);
                return Results.Ok(
                    new
                    {
                        d.DeviceId,
                        d.LastContactAt,
                        offline = Old(d.LastContactAt, now),
                        stale = Old(d.LatestMeasuredAt, now),
                        latest = d.LatestJson is null
                            ? (JsonElement?)null
                            : JsonSerializer.Deserialize<JsonElement>(d.LatestJson),
                        active_alerts = alerts.Select(Active),
                        last_status = d.LastStatusJson is null
                            ? (JsonElement?)null
                            : JsonSerializer.Deserialize<JsonElement>(d.LastStatusJson),
                        last_status_at = d.LastStatusAt,
                    }
                );
            }
        );
        api.MapGet(
            "/{id}/history",
            async (string id, HttpRequest request, IaqDb db, CancellationToken ct) =>
            {
                if (!await db.Devices.AnyAsync(d => d.DeviceId == id, ct))
                    return Missing();
                var q = request.Query;
                int page = 1,
                    size = 100;
                if (
                    !HistoryWindow.TryCreate(
                        q.ContainsKey("from") ? q["from"].ToString() : null,
                        q.ContainsKey("to") ? q["to"].ToString() : null,
                        DateTimeOffset.UtcNow,
                        out var from,
                        out var to
                    )
                )
                    return Invalid("History requires an ISO8601 UTC range <=7 days with from<to");
                if (q.ContainsKey("page") && !int.TryParse(q["page"], out page))
                    return Invalid("Invalid page");
                if (q.ContainsKey("pageSize") && !int.TryParse(q["pageSize"], out size))
                    return Invalid("Invalid pageSize");
                if (
                    from >= to
                    || to - from > TimeSpan.FromDays(7)
                    || page < 1
                    || size is < 1 or > 500
                    || (long)(page - 1) * size > int.MaxValue
                )
                    return Invalid("Range must be <=7 days, page>=1, pageSize 1..500");
                var query = db
                    .Measurements.AsNoTracking()
                    .Where(m => m.DeviceId == id && m.MeasuredAt >= from && m.MeasuredAt < to);
                var total = await query.CountAsync(ct);
                var items = await query
                    .OrderBy(x => x.MeasuredAt)
                    .ThenBy(x => x.Id)
                    .Skip((page - 1) * size)
                    .Take(size)
                    .ToListAsync(ct);
                return Results.Ok(
                    new
                    {
                        items = items.Select(Ingestion.View),
                        page,
                        page_size = size,
                        total,
                    }
                );
            }
        );
        api.MapGet(
            "/{id}/alerts",
            async (string id, IaqDb db, CancellationToken ct) =>
            {
                await using var snapshot = await db.Database.BeginTransactionAsync(
                    IsolationLevel.RepeatableRead,
                    ct
                );
                await db.Database.ExecuteSqlRawAsync("SET TRANSACTION READ ONLY", ct);
                if (!await db.Devices.AnyAsync(d => d.DeviceId == id, ct))
                    return Missing();
                var cutoff = DateTimeOffset.UtcNow.AddDays(-7);
                var active = await db
                    .AlertStates.AsNoTracking()
                    .Where(a => a.DeviceId == id && a.Active)
                    .ToListAsync(ct);
                var history = await db
                    .AlertEpisodes.AsNoTracking()
                    .Where(a => a.DeviceId == id && (a.OpenedAt >= cutoff || a.ClosedAt >= cutoff))
                    .OrderByDescending(a => a.OpenedAt)
                    .Take(500)
                    .Select(a => new
                    {
                        a.Id,
                        a.Metric,
                        a.OpenedAt,
                        a.ClosedAt,
                        a.LastValue,
                    })
                    .ToListAsync(ct);
                await snapshot.CommitAsync(ct);
                return Results.Ok(new { active = active.Select(Active), history });
            }
        );
        api.MapGet(
            "/{id}/settings",
            async (string id, IaqDb db, CancellationToken ct) =>
            {
                var s = await db
                    .ThresholdSettings.AsNoTracking()
                    .SingleOrDefaultAsync(x => x.DeviceId == id, ct);
                return s is null ? Missing() : Results.Ok(s.Value());
            }
        );
        api.MapPut(
            "/{id}/settings",
            async (string id, Settings input, Ingestion ingestion, CancellationToken ct) =>
            {
                if (!input.IsValid())
                    return Invalid("Invalid threshold settings");
                var saved = await ingestion.SetSettings(id, input, ct);
                return saved is null ? Missing() : Results.Ok(saved);
            }
        );
        api.MapPost(
            "/{id}/status",
            async (
                string id,
                IaqDb db,
                MqttWorker mqtt,
                ILoggerFactory logs,
                CancellationToken ct
            ) =>
            {
                if (!mqtt.Connected)
                    return Results.Json(new { error = "MQTT unavailable" }, statusCode: 503);
                StatusRequest request;
                await using (var tx = await db.Database.BeginTransactionAsync(ct))
                {
                    if (await db.LockDevice(id, ct) is null)
                        return Missing();
                    request = new() { DeviceId = id, RequestedAt = DateTimeOffset.UtcNow };
                    db.StatusRequests.Add(request);
                    await db.SaveChangesAsync(ct);
                    await tx.CommitAsync(ct);
                }
                try
                {
                    // The request is already committed so an immediate reply can find it.
                    await mqtt.Publish(
                        id,
                        "command",
                        new { request.CommandId, action = "status" },
                        ct
                    );
                }
                catch (Exception ex)
                {
                    logs.CreateLogger("Commands").LogWarning(ex, "Status publish failed");
                    await using var tx = await db.Database.BeginTransactionAsync(
                        CancellationToken.None
                    );
                    await db.LockDevice(id, CancellationToken.None);
                    await db
                        .StatusRequests.Where(r => r.CommandId == request.CommandId)
                        .ExecuteDeleteAsync(CancellationToken.None);
                    await tx.CommitAsync(CancellationToken.None);
                    return Results.Json(
                        new { error = "MQTT publication unavailable" },
                        statusCode: 503
                    );
                }
                return Results.Json(
                    new
                    {
                        request.CommandId,
                        state = "pending",
                        request.RequestedAt,
                    },
                    statusCode: 202
                );
            }
        );
        api.MapGet(
            "/{id}/status/{commandId}",
            async (string id, string commandId, IaqDb db, CancellationToken ct) =>
            {
                if (!Guid.TryParse(commandId, out var guid))
                    return Missing();
                var r = await db
                    .StatusRequests.AsNoTracking()
                    .SingleOrDefaultAsync(x => x.DeviceId == id && x.CommandId == guid, ct);
                return r is null ? Missing() : Results.Ok(Status(r, DateTimeOffset.UtcNow));
            }
        );
    }
}
