using Iaq.Publisher;

var buffer = new PendingReportBuffer<string>(60);
buffer.Put("oldest", "oldest");
for (var i = 0; i < 200; i++)
{
    var id = $"acknowledged-{i}";
    Check(buffer.Put(id, id) == 0, "Acknowledged churn must not overflow");
    Check(buffer.Remove(id), "Acknowledged report is removed");
}
Check(
    buffer.Snapshot().SequenceEqual(new[] { "oldest" }),
    "Oldest pending report survives more than 120 acknowledged samples"
);
for (var i = 0; i < 59; i++)
    Check(buffer.Put($"pending-{i}", $"pending-{i}") == 0, "Fill to capacity");
Check(buffer.Count == 60, "Buffer holds exactly sixty reports");
for (var i = 0; i < 200; i++)
    Check(
        buffer.Put("oldest", "oldest") == 0,
        "Duplicate IDs neither grow FIFO metadata nor overflow"
    );
Check(
    buffer.Put("newest", "newest") == 1,
    "New report at capacity discards exactly one pending record"
);
Check(!buffer.Remove("oldest"), "Overflow discards the actual oldest pending record");
Check(buffer.Snapshot().First() == "pending-0", "Newer pending reports retain FIFO order");
Check(buffer.Count == 60, "Both membership and FIFO remain bounded after duplicate churn");
Check(buffer.Remove("pending-30"), "Out-of-order ack removes its exact FIFO node");
Check(
    buffer.Put("after-ack", "after-ack") == 0,
    "Ack creates one available slot without discarding another report"
);
Check(buffer.Snapshot().Distinct().Count() == 60, "FIFO contains one entry per pending ID");
Console.WriteLine(
    "PASS: oldest-unacked overflow, 200 acknowledged churn, 200 duplicate churn, out-of-order ack, bounded FIFO membership"
);

static void Check(bool condition, string message)
{
    if (!condition)
        throw new InvalidOperationException(message);
}
