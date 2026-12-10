using Iaq.Api.Domain;
using Xunit;

namespace Iaq.Tests;

public class StreakTests
{
    static readonly DateTimeOffset Now = DateTimeOffset.Parse("2026-12-04T00:00:00Z");

    [Fact]
    public void Two_breaches_activate_and_two_normals_clear()
    {
        var s = new Streak();
        Assert.Equal(0, s.Apply(true, true, Now));
        Assert.False(s.Active);
        Assert.Equal(1, s.Apply(true, true, Now.AddMinutes(1)));
        Assert.True(s.Active);
        Assert.Equal(0, s.Apply(false, true, Now.AddMinutes(2)));
        Assert.True(s.Active);
        Assert.Equal(-1, s.Apply(false, true, Now.AddMinutes(3)));
        Assert.False(s.Active);
    }

    [Fact]
    public void Invalid_or_replay_breaks_pending_evidence_preserving_active()
    {
        var s = new Streak();
        s.Apply(true, true, Now);
        s.Apply(true, false, Now);
        s.Apply(true, true, Now);
        Assert.False(s.Active);
        s.Apply(true, true, Now);
        Assert.True(s.Active);
        s.Apply(false, true, Now);
        s.Apply(false, false, Now);
        s.Apply(false, true, Now);
        Assert.True(s.Active);
    }

    [Fact]
    public void Explicit_reset_discards_both_streaks_without_clearing_active()
    {
        var s = new Streak();
        s.Apply(true, true, Now);
        s.Reset();
        s.Apply(true, true, Now);
        Assert.False(s.Active);
        s.Apply(true, true, Now);
        s.Reset();
        Assert.True(s.Active);
    }
}
