using System.Text.Json;
using Iaq.Api.Domain;
using Iaq.Api.Persistence;
using Microsoft.EntityFrameworkCore;

namespace Iaq.Api.Services;

public sealed record Ack(
    string DeviceId,
    string ReportId,
    string Status,
    bool Duplicate,
    DateTimeOffset StoredAt
);

public sealed record StatusReply(
    [property: System.Text.Json.Serialization.JsonRequired] string DeviceId,
    [property: System.Text.Json.Serialization.JsonRequired] Guid CommandId,
    [property: System.Text.Json.Serialization.JsonRequired] string State,
    [property: System.Text.Json.Serialization.JsonRequired] int BufferSize,
    [property: System.Text.Json.Serialization.JsonRequired] int DiscardCount,
    [property: System.Text.Json.Serialization.JsonRequired] string Source
);

public class Ingestion(IaqDb db, ILogger<Ingestion> log)
{
    public static object View(Measurement measurement)
    {
        var original = JsonSerializer.Deserialize<Telemetry>(measurement.ImmutableJson, Wire.Json)!;
        return new
        {
            measurement.DeviceId,
            measurement.ReportId,
            original.MeasuredAt,
            measurement.TemperatureC,
            measurement.HumidityRh,
            measurement.Eco2Ppm,
            measurement.Aqi,
            measurement.Valid,
            measurement.Source,
            measurement.Replayed,
            measurement.ReceivedAt,
            measurement.StoredAt,
        };
    }

    public async Task<Ack?> Receive(
        string id,
        ReadOnlyMemory<byte> bytes,
        bool retained,
        DateTimeOffset received,
        CancellationToken ct
    )
    {
        // Serialize updates for this device so telemetry, alerts, and settings stay consistent.
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        var device = await db.LockDevice(id, ct);
        if (device is null)
            return null;
        if (device.LastContactAt is null || received > device.LastContactAt)
            device.LastContactAt = received;
        var alertStates = await db.AlertStates.Where(x => x.DeviceId == id).ToListAsync(ct);
        Telemetry? report = null;
        if (!retained && bytes.Length <= 16384)
        {
            try
            {
                report = JsonSerializer.Deserialize<Telemetry>(bytes.Span, Wire.Json);
            }
            catch (JsonException) { }
        }
        if (report is null || !TelemetryRules.IsValid(report, id, received))
        {
            foreach (var state in alertStates)
                state.Reset();
            await db.SaveChangesAsync(ct);
            await transaction.CommitAsync(ct);
            return null;
        }
        var existingReport = await db.Measurements.SingleOrDefaultAsync(
            x => x.DeviceId == id && x.ReportId == report.ReportId,
            ct
        );
        // A retry after a lost acknowledgement must leave the stored report and alert streaks alone.
        if (existingReport is not null)
        {
            await db.SaveChangesAsync(ct);
            await transaction.CommitAsync(ct);
            if (
                !TelemetryRules.Same(
                    JsonSerializer.Deserialize<Telemetry>(existingReport.ImmutableJson, Wire.Json)!,
                    report
                )
            )
            {
                log.LogWarning(
                    "Conflicting immutable report {Device}/{Report}",
                    id,
                    report.ReportId
                );
                return null;
            }
            return new(id, report.ReportId, "stored", true, existingReport.StoredAt);
        }
        // Match PostgreSQL microsecond precision in the first ack, latest view and retries.
        var storedAt = DateTimeOffset.UtcNow;
        var measurement = new Measurement
        {
            DeviceId = id,
            ReportId = report.ReportId,
            MeasuredAt = report.MeasuredAt,
            ImmutableJson = JsonSerializer.Serialize(report, Wire.Json),
            ReceivedAt = received,
            StoredAt = storedAt.AddTicks(-(storedAt.Ticks % TimeSpan.TicksPerMicrosecond)),
            TemperatureC = report.TemperatureC,
            HumidityRh = report.HumidityRh,
            Eco2Ppm = report.Eco2Ppm,
            Aqi = report.Aqi,
            Valid = report.Valid,
            Source = report.Source,
            Replayed = report.Replayed,
        };
        db.Measurements.Add(measurement);
        using var latestDocument = device.LatestJson is null
            ? null
            : JsonDocument.Parse(device.LatestJson);
        var latestMeasuredAt =
            latestDocument?.RootElement.GetProperty("measured_at").GetDateTimeOffset()
            ?? device.LatestMeasuredAt;
        var countsForLiveAlerts = TelemetryRules.Fresh(report, latestMeasuredAt, received);
        // Backfill may update the latest reading without counting toward a live alert.
        if (report.Valid && (!latestMeasuredAt.HasValue || report.MeasuredAt > latestMeasuredAt))
        {
            device.LatestMeasuredAt = report.MeasuredAt;
            device.LatestJson = JsonSerializer.Serialize(View(measurement), Wire.Json);
        }
        var settings = (await db.ThresholdSettings.SingleAsync(x => x.DeviceId == id, ct)).Value();
        foreach (var state in alertStates)
        {
            if (!countsForLiveAlerts)
            {
                state.Reset();
                continue;
            }
            var value = state.Metric switch
            {
                "temperature" => report.TemperatureC,
                "humidity" => report.HumidityRh,
                "eco2" => report.Eco2Ppm,
                _ => report.Aqi,
            };
            state.LastValue = value;
            var change = state.Apply(
                settings.Breach(state.Metric, report),
                true,
                report.MeasuredAt
            );
            if (change == 1)
            {
                var episode = new AlertEpisode
                {
                    DeviceId = id,
                    Metric = state.Metric,
                    OpenedAt = report.MeasuredAt,
                    LastValue = value,
                };
                db.AlertEpisodes.Add(episode);
                state.EpisodeId = episode.Id;
            }
            else if (state.EpisodeId.HasValue)
            {
                var episode = await db.AlertEpisodes.SingleAsync(x => x.Id == state.EpisodeId, ct);
                episode.LastValue = value;
                if (change == -1)
                {
                    episode.ClosedAt = report.MeasuredAt;
                    state.EpisodeId = null;
                }
            }
        }
        await db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);
        // The worker can acknowledge this report once the transaction has committed.
        return new(id, report.ReportId, "stored", false, measurement.StoredAt);
    }

    public async Task ReceiveStatus(
        string id,
        ReadOnlyMemory<byte> bytes,
        bool retained,
        DateTimeOffset received,
        CancellationToken ct
    )
    {
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        var device = await db.LockDevice(id, ct);
        if (device is null)
            return;
        if (device.LastContactAt is null || received > device.LastContactAt)
            device.LastContactAt = received;
        StatusReply? reply = null;
        if (!retained && bytes.Length <= 16384)
        {
            try
            {
                reply = JsonSerializer.Deserialize<StatusReply>(bytes.Span, Wire.Json);
            }
            catch (JsonException) { }
        }
        if (
            reply is not null
            && reply.DeviceId == id
            && !string.IsNullOrWhiteSpace(reply.State)
            && reply.State.Length <= 96
            && reply.BufferSize is >= 0 and <= 60
            && reply.DiscardCount >= 0
            && reply.Source is "wokwi" or "local-publisher"
        )
        {
            var request = await db.StatusRequests.SingleOrDefaultAsync(
                x => x.CommandId == reply.CommandId && x.DeviceId == id,
                ct
            );
            // Keep the first matching reply that arrived before the deadline.
            if (
                request is not null
                && request.RepliedAt is null
                && received >= request.RequestedAt
                && received - request.RequestedAt < TimeSpan.FromSeconds(15)
            )
            {
                request.RepliedAt = received;
                request.ReplyJson = JsonSerializer.Serialize(reply, Wire.Json);
                device.LastStatusJson = request.ReplyJson;
                device.LastStatusAt = received;
            }
        }
        await db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);
    }

    public async Task<Settings?> SetSettings(string id, Settings settings, CancellationToken ct)
    {
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        if (await db.LockDevice(id, ct) is null)
            return null;
        var saved = await db.ThresholdSettings.SingleAsync(x => x.DeviceId == id, ct);
        var previous = saved.Value();
        foreach (var state in await db.AlertStates.Where(x => x.DeviceId == id).ToListAsync(ct))
        {
            var changed = state.Metric switch
            {
                "temperature" => previous.TemperatureMin != settings.TemperatureMin
                    || previous.TemperatureMax != settings.TemperatureMax,
                "humidity" => previous.HumidityMin != settings.HumidityMin
                    || previous.HumidityMax != settings.HumidityMax,
                "eco2" => previous.Eco2Max != settings.Eco2Max,
                _ => previous.AqiMax != settings.AqiMax,
            };
            if (changed)
                state.Reset();
        }
        saved.Set(settings);
        await db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);
        return settings;
    }
}
