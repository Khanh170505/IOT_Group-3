using Microsoft.EntityFrameworkCore;

namespace Iaq.Api.Persistence;

public class IaqDb(DbContextOptions<IaqDb> options) : DbContext(options)
{
    public DbSet<Device> Devices => Set<Device>();
    public DbSet<Measurement> Measurements => Set<Measurement>();
    public DbSet<ThresholdSettings> ThresholdSettings => Set<ThresholdSettings>();
    public DbSet<AlertState> AlertStates => Set<AlertState>();
    public DbSet<AlertEpisode> AlertEpisodes => Set<AlertEpisode>();
    public DbSet<StatusRequest> StatusRequests => Set<StatusRequest>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.Entity<Device>().ToTable("devices").HasKey(x => x.DeviceId);
        b.Entity<Measurement>().ToTable("measurements").HasKey(x => x.Id);
        b.Entity<ThresholdSettings>().ToTable("threshold_settings").HasKey(x => x.DeviceId);
        b.Entity<AlertState>().ToTable("alert_states").HasKey(x => new { x.DeviceId, x.Metric });
        b.Entity<AlertEpisode>().ToTable("alert_episodes").HasKey(x => x.Id);
        b.Entity<StatusRequest>().ToTable("status_requests").HasKey(x => x.CommandId);
        b.Entity<Measurement>().HasIndex(x => new { x.DeviceId, x.ReportId }).IsUnique();
        b.Entity<Measurement>()
            .HasIndex(x => new
            {
                x.DeviceId,
                x.MeasuredAt,
                x.Id,
            });
        b.Entity<Measurement>().HasIndex(x => x.MeasuredAt);
        b.Entity<AlertEpisode>().HasIndex(x => new { x.DeviceId, x.OpenedAt });
        b.Entity<AlertEpisode>().HasIndex(x => x.ClosedAt);
        b.Entity<StatusRequest>().HasIndex(x => x.RequestedAt);
        b.Entity<Measurement>()
            .HasOne<Device>()
            .WithMany()
            .HasForeignKey(x => x.DeviceId)
            .OnDelete(DeleteBehavior.Cascade);
        b.Entity<ThresholdSettings>()
            .HasOne<Device>()
            .WithMany()
            .HasForeignKey(x => x.DeviceId)
            .OnDelete(DeleteBehavior.Cascade);
        b.Entity<AlertState>()
            .HasOne<Device>()
            .WithMany()
            .HasForeignKey(x => x.DeviceId)
            .OnDelete(DeleteBehavior.Cascade);
        b.Entity<AlertEpisode>()
            .HasOne<Device>()
            .WithMany()
            .HasForeignKey(x => x.DeviceId)
            .OnDelete(DeleteBehavior.Cascade);
        b.Entity<StatusRequest>()
            .HasOne<Device>()
            .WithMany()
            .HasForeignKey(x => x.DeviceId)
            .OnDelete(DeleteBehavior.Cascade);
        b.Entity<Measurement>().Property(x => x.ImmutableJson).HasColumnType("jsonb");
        b.Entity<Device>().Property(x => x.LatestJson).HasColumnType("jsonb");
        b.Entity<Device>().Property(x => x.LastStatusJson).HasColumnType("jsonb");
        b.Entity<StatusRequest>().Property(x => x.ReplyJson).HasColumnType("jsonb");
        foreach (var e in b.Model.GetEntityTypes())
        foreach (var p in e.GetProperties())
        {
            p.SetColumnName(System.Text.Json.JsonNamingPolicy.SnakeCaseLower.ConvertName(p.Name));
            if (p.ClrType == typeof(string) && p.GetColumnType() != "jsonb")
                p.SetMaxLength(p.Name == "ReportId" ? 96 : 128);
        }
    }

    public Task<Device?> LockDevice(string id, CancellationToken ct) =>
        Devices
            .FromSqlInterpolated($"SELECT * FROM devices WHERE device_id = {id} FOR UPDATE")
            .SingleOrDefaultAsync(ct);

    public async Task Seed(CancellationToken ct)
    {
        for (var i = 1; i <= 10; i++)
        {
            var id = $"room-{i:00}";
            if (await Devices.AnyAsync(d => d.DeviceId == id, ct))
                continue;
            Devices.Add(new() { DeviceId = id, Name = $"Room {i:00}" });
            ThresholdSettings.Add(new() { DeviceId = id });
            foreach (var m in new[] { "temperature", "humidity", "eco2", "aqi" })
                AlertStates.Add(new() { DeviceId = id, Metric = m });
        }
        await SaveChangesAsync(ct);
    }
}
