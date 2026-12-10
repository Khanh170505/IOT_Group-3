using System.Text.Json;
using Iaq.Api.Domain;
using Xunit;

namespace Iaq.Tests;

public class WireTests
{
    [Fact]
    public void Login_request_must_contain_both_credentials()
    {
        Assert.Throws<JsonException>(() =>
            JsonSerializer.Deserialize<Login>("{\"username\":\"operator\"}", Wire.Json)
        );
    }

    [Fact]
    public void Settings_request_must_contain_all_six_fields()
    {
        Assert.Throws<JsonException>(() =>
            JsonSerializer.Deserialize<Settings>("{\"temperature_min\":18}", Wire.Json)
        );
    }
}
