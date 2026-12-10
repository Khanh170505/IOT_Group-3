using System.Text.Json;
using Iaq.Api.Domain;
using Xunit;

namespace Iaq.Tests;

public class StrictWireTests
{
    const string SettingsJson =
        """{"temperature_min":18,"temperature_max":30,"humidity_min":30,"humidity_max":70,"eco2_max":1000,"aqi_max":3}""";

    [Theory]
    [InlineData("\"18\"", "temperature_min")]
    [InlineData("\"1000\"", "eco2_max")]
    public void Numeric_fields_reject_quoted_numbers(string quoted, string field)
    {
        var original = field == "temperature_min" ? "18" : "1000";
        var json = SettingsJson.Replace($"\"{field}\":{original}", $"\"{field}\":{quoted}");
        Assert.Throws<JsonException>(() => JsonSerializer.Deserialize<Settings>(json, Wire.Json));
    }

    [Fact]
    public void Property_names_require_exact_contract_case()
    {
        Assert.Throws<JsonException>(() =>
            JsonSerializer.Deserialize<Settings>(
                SettingsJson.Replace("temperature_min", "TEMPERATURE_MIN"),
                Wire.Json
            )
        );
    }

    [Theory]
    [InlineData("2026-12-04T00:00:00")]
    [InlineData("2026-12-04T07:00:00+07:00")]
    [InlineData("2026-12-04")]
    public void Timestamp_requires_explicit_utc_designator(string text)
    {
        Assert.Throws<JsonException>(() =>
            JsonSerializer.Deserialize<DateTimeOffset>(JsonSerializer.Serialize(text), Wire.Json)
        );
    }

    [Theory]
    [InlineData("2026-12-04T00:00:00Z")]
    [InlineData("2026-12-04T00:00:00.1234567+00:00")]
    public void Explicit_utc_timestamp_preserves_precision(string text)
    {
        var value = JsonSerializer.Deserialize<DateTimeOffset>(
            JsonSerializer.Serialize(text),
            Wire.Json
        );
        Assert.Equal(TimeSpan.Zero, value.Offset);
        Assert.Contains("2026-12-04", value.ToString("O"));
    }

    [Theory]
    [InlineData("0001-01-01T00:00:00Z")]
    [InlineData("2026-12-04T00:00:00")]
    [InlineData("2026-12-04T07:00:00+07:00")]
    [InlineData("12/04/2026 00:00:00")]
    [InlineData("nonsense")]
    public void History_rejects_invalid_to_without_throwing(string to)
    {
        Assert.False(
            HistoryWindow.TryCreate(
                null,
                to,
                DateTimeOffset.Parse("2026-12-04T00:00:00Z"),
                out _,
                out _
            )
        );
    }

    [Fact]
    public void History_valid_utc_defaults_to_previous_24h()
    {
        Assert.True(
            HistoryWindow.TryCreate(
                null,
                "2026-12-04T00:00:00Z",
                DateTimeOffset.UtcNow,
                out var from,
                out var to
            )
        );
        Assert.Equal(DateTimeOffset.Parse("2026-12-03T00:00:00Z"), from);
        Assert.Equal(TimeSpan.FromDays(1), to - from);
    }
}
