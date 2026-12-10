using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Design;

namespace Iaq.Api.Persistence;

public class DesignTimeDbFactory : IDesignTimeDbContextFactory<IaqDb>
{
    public IaqDb CreateDbContext(string[] args) =>
        new(
            new DbContextOptionsBuilder<IaqDb>()
                .UseNpgsql("Host=localhost;Database=iaq_design_only;Username=design_only")
                .Options
        );
}
