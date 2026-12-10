using System.Text.Json;
using System.Text.Json.Serialization;

namespace Iaq.Api.Domain;

public sealed record Telemetry(
    [property: JsonRequired] string DeviceId,
    [property: JsonRequired] string ReportId,
    [property: JsonRequired] DateTimeOffset MeasuredAt,
    [property: JsonRequired] double TemperatureC,
    [property: JsonRequired] double HumidityRh,
    [property: JsonRequired] int Eco2Ppm,
    [property: JsonRequired] int Aqi,
    [property: JsonRequired] bool Valid,
    [property: JsonRequired] string Source,
    [property: JsonRequired] bool Replayed
);

public static class TelemetryRules
{
    public static bool IsValid(Telemetry t, string topicDevice, DateTimeOffset now) =>
        t.DeviceId == topicDevice
        && !string.IsNullOrWhiteSpace(t.ReportId)
        && t.ReportId.Length <= 96
        && t.MeasuredAt.Offset == TimeSpan.Zero
        && t.MeasuredAt <= now.AddSeconds(5)
        && double.IsFinite(t.TemperatureC)
        && t.TemperatureC is >= -40 and <= 85
        && double.IsFinite(t.HumidityRh)
        && t.HumidityRh is >= 0 and <= 100
        && t.Eco2Ppm is >= 400 and <= 65000
        && t.Aqi is >= 1 and <= 5
        && t.Source is "wokwi" or "local-publisher";

    public static bool Fresh(Telemetry t, DateTimeOffset? latest, DateTimeOffset now) =>
        t.Valid
        && !t.Replayed
        && (!latest.HasValue || t.MeasuredAt > latest)
        && now - t.MeasuredAt <= TimeSpan.FromSeconds(90)
        && t.MeasuredAt <= now.AddSeconds(5);

    public static bool Same(Telemetry a, Telemetry b) =>
        a with { Replayed = false } == b with { Replayed = false };
}

public sealed record Settings(
    [property: JsonRequired] double TemperatureMin = 18,
    [property: JsonRequired] double TemperatureMax = 30,
    [property: JsonRequired] double HumidityMin = 30,
    [property: JsonRequired] double HumidityMax = 70,
    [property: JsonRequired] int Eco2Max = 1000,
    [property: JsonRequired] int AqiMax = 3
)
{
    public bool IsValid() =>
        double.IsFinite(TemperatureMin)
        && double.IsFinite(TemperatureMax)
        && double.IsFinite(HumidityMin)
        && double.IsFinite(HumidityMax)
        && TemperatureMin >= -40
        && TemperatureMax <= 85
        && TemperatureMin < TemperatureMax
        && HumidityMin >= 0
        && HumidityMax <= 100
        && HumidityMin < HumidityMax
        && Eco2Max is >= 400 and <= 65000
        && AqiMax is >= 1 and <= 5;

    public bool Breach(string metric, Telemetry t) =>
        metric switch
        {
            "temperature" => t.TemperatureC < TemperatureMin || t.TemperatureC > TemperatureMax,
            "humidity" => t.HumidityRh < HumidityMin || t.HumidityRh > HumidityMax,
            "eco2" => t.Eco2Ppm > Eco2Max,
            "aqi" => t.Aqi > AqiMax,
            _ => throw new ArgumentException("Unknown metric"),
        };
}

public static class Wire
{
    public static readonly JsonSerializerOptions Json = Create();

    static JsonSerializerOptions Create()
    {
        var options = new JsonSerializerOptions(JsonSerializerDefaults.Web);
        Configure(options);
        return options;
    }

    public static void Configure(JsonSerializerOptions options)
    {
        options.PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower;
        options.UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow;
        options.NumberHandling = JsonNumberHandling.Strict;
        options.PropertyNameCaseInsensitive = false;
        options.Converters.Add(new StrictUtcConverter());
    }
}
