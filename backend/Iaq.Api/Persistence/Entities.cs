namespace Iaq.Api.Persistence;

public class Device
{
    public string DeviceId { get; set; } = "";
    public string Name { get; set; } = "";
    public DateTimeOffset? LastContactAt { get; set; }
    public DateTimeOffset? LatestMeasuredAt { get; set; }
    public string? LatestJson { get; set; }
    public string? LastStatusJson { get; set; }
    public DateTimeOffset? LastStatusAt { get; set; }
}

public class Measurement
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public string DeviceId { get; set; } = "";
    public string ReportId { get; set; } = "";
    public DateTimeOffset MeasuredAt { get; set; }
    public string ImmutableJson { get; set; } = "";
    public DateTimeOffset ReceivedAt { get; set; }
    public DateTimeOffset StoredAt { get; set; }
    public double TemperatureC { get; set; }
    public double HumidityRh { get; set; }
    public int Eco2Ppm { get; set; }
    public int Aqi { get; set; }
    public bool Valid { get; set; }
    public string Source { get; set; } = "";
    public bool Replayed { get; set; }

    public Domain.Telemetry Telemetry() =>
        new(
            DeviceId,
            ReportId,
            MeasuredAt,
            TemperatureC,
            HumidityRh,
            Eco2Ppm,
            Aqi,
            Valid,
            Source,
            Replayed
        );
}

public class ThresholdSettings
{
    public string DeviceId { get; set; } = "";
    public double TemperatureMin { get; set; } = 18;
    public double TemperatureMax { get; set; } = 30;
    public double HumidityMin { get; set; } = 30;
    public double HumidityMax { get; set; } = 70;
    public int Eco2Max { get; set; } = 1000;
    public int AqiMax { get; set; } = 3;

    public Domain.Settings Value() =>
        new(TemperatureMin, TemperatureMax, HumidityMin, HumidityMax, Eco2Max, AqiMax);

    public void Set(Domain.Settings s)
    {
        TemperatureMin = s.TemperatureMin;
        TemperatureMax = s.TemperatureMax;
        HumidityMin = s.HumidityMin;
        HumidityMax = s.HumidityMax;
        Eco2Max = s.Eco2Max;
        AqiMax = s.AqiMax;
    }
}

public class AlertState : Domain.Streak
{
    public string DeviceId { get; set; } = "";
    public string Metric { get; set; } = "";
    public double LastValue { get; set; }
    public Guid? EpisodeId { get; set; }
}

public class AlertEpisode
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public string DeviceId { get; set; } = "";
    public string Metric { get; set; } = "";
    public DateTimeOffset OpenedAt { get; set; }
    public DateTimeOffset? ClosedAt { get; set; }
    public double LastValue { get; set; }
}

public class StatusRequest
{
    public Guid CommandId { get; set; } = Guid.NewGuid();
    public string DeviceId { get; set; } = "";
    public DateTimeOffset RequestedAt { get; set; }
    public DateTimeOffset? RepliedAt { get; set; }
    public string? ReplyJson { get; set; }
}
