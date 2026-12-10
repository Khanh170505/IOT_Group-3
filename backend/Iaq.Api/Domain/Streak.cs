namespace Iaq.Api.Domain;

public class Streak
{
    public bool Active { get; set; }
    public int Breaches { get; set; }
    public int Normals { get; set; }
    public DateTimeOffset? OpenedAt { get; set; }

    public int Apply(bool breach, bool fresh, DateTimeOffset now)
    {
        if (!fresh)
        {
            Reset();
            return 0;
        }
        if (breach)
        {
            Normals = 0;
            Breaches = Math.Min(2, Breaches + 1);
            if (!Active && Breaches == 2)
            {
                Active = true;
                OpenedAt = now;
                return 1;
            }
        }
        else
        {
            Breaches = 0;
            Normals = Math.Min(2, Normals + 1);
            if (Active && Normals == 2)
            {
                Active = false;
                OpenedAt = null;
                return -1;
            }
        }
        return 0;
    }

    public void Reset()
    {
        Breaches = 0;
        Normals = 0;
    }
}
