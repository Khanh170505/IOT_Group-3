using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace Iaq.Api.Persistence.Migrations
{
    /// <inheritdoc />
    public partial class AlertCleanupIndex : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.CreateIndex(
                name: "IX_alert_episodes_closed_at",
                table: "alert_episodes",
                column: "closed_at"
            );
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropIndex(
                name: "IX_alert_episodes_closed_at",
                table: "alert_episodes"
            );
        }
    }
}
