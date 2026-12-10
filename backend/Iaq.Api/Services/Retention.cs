using Iaq.Api.Persistence;
using Microsoft.EntityFrameworkCore;

namespace Iaq.Api.Services;

public class Retention(IServiceScopeFactory scopes, ILogger<Retention> logger) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                using var scope = scopes.CreateScope();
                var db = scope.ServiceProvider.GetRequiredService<IaqDb>();
                var cutoff = DateTimeOffset.UtcNow.AddDays(-7);
                await db
                    .Measurements.Where(x => x.MeasuredAt < cutoff)
                    .ExecuteDeleteAsync(stoppingToken);
                await db
                    .AlertEpisodes.Where(x => x.ClosedAt != null && x.ClosedAt < cutoff)
                    .ExecuteDeleteAsync(stoppingToken);
                await db
                    .StatusRequests.Where(x => x.RequestedAt < cutoff)
                    .ExecuteDeleteAsync(stoppingToken);
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception ex)
            {
                logger.LogError(ex, "Retention failed; next retry in one hour");
            }
            try
            {
                await Task.Delay(TimeSpan.FromHours(1), stoppingToken);
            }
            catch (OperationCanceledException)
            {
                break;
            }
        }
    }
}
