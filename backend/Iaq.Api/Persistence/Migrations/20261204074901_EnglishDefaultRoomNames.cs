using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace Iaq.Api.Persistence.Migrations
{
    /// <inheritdoc />
    public partial class EnglishDefaultRoomNames : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            // Translate only the exact original generated labels; preserve custom names.
            migrationBuilder.Sql(
                @"
                UPDATE devices
                SET name = 'Room ' || right(device_id, 2)
                WHERE device_id ~ '^room-(0[1-9]|10)$'
                  AND name = U&'Ph\00F2ng ' || right(device_id, 2);
                "
            );
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.Sql(
                @"
                UPDATE devices
                SET name = U&'Ph\00F2ng ' || right(device_id, 2)
                WHERE device_id ~ '^room-(0[1-9]|10)$'
                  AND name = 'Room ' || right(device_id, 2);
                "
            );
        }
    }
}
