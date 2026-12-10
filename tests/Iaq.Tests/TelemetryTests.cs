using Iaq.Api.Domain;
using Xunit;

namespace Iaq.Tests;

public class TelemetryTests
{
    static readonly DateTimeOffset Now = DateTimeOffset.Parse("2026-12-04T00:00:00Z");
    static Telemetry Sample => new("room-01", "r1", Now, 25, 50, 600, 2, true, "wokwi", false);

    [Fact]
    public void Boundaries_are_normal_but_exceeding_them_is_a_breach()
    {
        var s = new Settings();
        Assert.False(s.Breach("temperature", Sample with { TemperatureC = 30 }));
        Assert.True(s.Breach("temperature", Sample with { TemperatureC = 30.01 }));
        Assert.True(s.Breach("humidity", Sample with { HumidityRh = 29 }));
        Assert.True(s.Breach("eco2", Sample with { Eco2Ppm = 1001 }));
        Assert.True(s.Breach("aqi", Sample with { Aqi = 4 }));
    }

    [Fact]
    public void Validation_rejects_bad_identity_future_nan_ranges_and_source()
    {
        Assert.True(TelemetryRules.IsValid(Sample, "room-01", Now));
        Assert.False(TelemetryRules.IsValid(Sample, "room-02", Now));
        Assert.False(
            TelemetryRules.IsValid(Sample with { TemperatureC = double.NaN }, "room-01", Now)
        );
        Assert.False(
            TelemetryRules.IsValid(Sample with { MeasuredAt = Now.AddSeconds(6) }, "room-01", Now)
        );
        Assert.False(TelemetryRules.IsValid(Sample with { Eco2Ppm = 399 }, "room-01", Now));
        Assert.False(TelemetryRules.IsValid(Sample with { Source = "hardware" }, "room-01", Now));
    }

    [Fact]
    public void Fresh_requires_new_valid_nonreplay_recent_evidence()
    {
        Assert.True(TelemetryRules.Fresh(Sample, null, Now));
        Assert.False(TelemetryRules.Fresh(Sample, Now, Now));
        Assert.False(TelemetryRules.Fresh(Sample with { Replayed = true }, null, Now));
        Assert.False(TelemetryRules.Fresh(Sample with { Valid = false }, null, Now));
        Assert.False(
            TelemetryRules.Fresh(Sample with { MeasuredAt = Now.AddSeconds(-91) }, null, Now)
        );
    }

    [Fact]
    public void Duplicate_comparison_excludes_only_delivery_replay_metadata()
    {
        Assert.True(TelemetryRules.Same(Sample, Sample with { Replayed = true }));
        Assert.False(TelemetryRules.Same(Sample, Sample with { TemperatureC = 26 }));
        Assert.False(TelemetryRules.Same(Sample, Sample with { MeasuredAt = Now.AddSeconds(-1) }));
    }

    [Fact]
    public void Settings_enforce_finite_sensor_ranges_and_order()
    {
        Assert.True(new Settings().IsValid());
        Assert.False(new Settings(30, 18).IsValid());
        Assert.False(new Settings(double.NaN).IsValid());
        Assert.False(new Settings(Eco2Max: 399).IsValid());
        Assert.False(new Settings(AqiMax: 6).IsValid());
    }
}
