namespace Iaq.Publisher;

/// <summary>Bounded FIFO of unacknowledged IDs. Duplicate delivery preserves its original queue position.</summary>
public sealed class PendingReportBuffer<T>(int capacity)
{
    private readonly object gate = new();
    private readonly LinkedList<string> order = new();

    // Index list nodes so acknowledgements can remove reports without scanning the queue.
    private readonly Dictionary<string, (T Value, LinkedListNode<string> Node)> items = new();

    public int Count
    {
        get
        {
            lock (gate)
                return items.Count;
        }
    }

    public int Put(string id, T value)
    {
        lock (gate)
        {
            if (items.TryGetValue(id, out var existing))
            {
                items[id] = (value, existing.Node);
                return 0;
            }
            if (capacity <= 0)
                throw new ArgumentOutOfRangeException(nameof(capacity));
            var discarded = 0;
            if (items.Count == capacity)
            {
                var oldest = order.First!;
                items.Remove(oldest.Value);
                order.RemoveFirst();
                discarded = 1;
            }
            items.Add(id, (value, order.AddLast(id)));
            return discarded;
        }
    }

    public bool Remove(string id)
    {
        lock (gate)
        {
            if (!items.Remove(id, out var item))
                return false;
            order.Remove(item.Node);
            return true;
        }
    }

    public T[] Snapshot()
    {
        lock (gate)
            return order.Select(id => items[id].Value).ToArray();
    }
}
