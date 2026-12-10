namespace Iaq.Api.Domain;

public static class HistoryWindow
{
    public static bool TryCreate(
        string? fromText,
        string? toText,
        DateTimeOffset now,
        out DateTimeOffset from,
        out DateTimeOffset to
    )
    {
        from = default;
        to = now;
        if (toText is not null && !StrictUtcConverter.TryParse(toText, out to))
            return false;
        if (fromText is not null)
        {
            if (!StrictUtcConverter.TryParse(fromText, out from))
                return false;
        }
        else
        {
            if (to < DateTimeOffset.MinValue.AddHours(24))
                return false;
            from = to.AddHours(-24);
        }
        return from < to && to - from <= TimeSpan.FromDays(7);
    }
}
