using System.Text.Json;
using System.Text.Json.Serialization;

namespace Iaq.Api.Domain;

public sealed class StrictUtcConverter : JsonConverter<DateTimeOffset>
{
    static bool ExplicitUtc(string? text) =>
        text is { Length: >= 20 and <= 40 }
        && text[10] == 'T'
        && (text.EndsWith('Z') || text.EndsWith("+00:00", StringComparison.Ordinal));

    public static bool TryParse(string? text, out DateTimeOffset value)
    {
        value = default;
        if (!ExplicitUtc(text))
            return false;
        var reader = new Utf8JsonReader(JsonSerializer.SerializeToUtf8Bytes(text));
        return reader.Read()
            && reader.TryGetDateTimeOffset(out value)
            && value.Offset == TimeSpan.Zero;
    }

    public override DateTimeOffset Read(
        ref Utf8JsonReader reader,
        Type type,
        JsonSerializerOptions options
    )
    {
        if (
            reader.TokenType != JsonTokenType.String
            || !ExplicitUtc(reader.GetString())
            || !reader.TryGetDateTimeOffset(out var value)
            || value.Offset != TimeSpan.Zero
        )
            throw new JsonException("Timestamp must be ISO8601 with explicit UTC Z or +00:00");
        return value;
    }

    public override void Write(
        Utf8JsonWriter writer,
        DateTimeOffset value,
        JsonSerializerOptions options
    ) => writer.WriteStringValue(value.ToUniversalTime());
}
