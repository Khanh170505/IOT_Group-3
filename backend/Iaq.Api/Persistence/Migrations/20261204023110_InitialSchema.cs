using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace Iaq.Api.Persistence.Migrations
{
    /// <inheritdoc />
    public partial class InitialSchema : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.CreateTable(
                name: "devices",
                columns: table => new
                {
                    device_id = table.Column<string>(
                        type: "character varying(128)",
                        maxLength: 128,
                        nullable: false
                    ),
                    name = table.Column<string>(
                        type: "character varying(128)",
                        maxLength: 128,
                        nullable: false
                    ),
                    last_contact_at = table.Column<DateTimeOffset>(
                        type: "timestamp with time zone",
                        nullable: true
                    ),
                    latest_measured_at = table.Column<DateTimeOffset>(
                        type: "timestamp with time zone",
                        nullable: true
                    ),
                    latest_json = table.Column<string>(type: "jsonb", nullable: true),
                    last_status_json = table.Column<string>(type: "jsonb", nullable: true),
                    last_status_at = table.Column<DateTimeOffset>(
                        type: "timestamp with time zone",
                        nullable: true
                    ),
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_devices", x => x.device_id);
                }
            );

            migrationBuilder.CreateTable(
                name: "alert_episodes",
                columns: table => new
                {
                    id = table.Column<Guid>(type: "uuid", nullable: false),
                    device_id = table.Column<string>(
                        type: "character varying(128)",
                        maxLength: 128,
                        nullable: false
                    ),
                    metric = table.Column<string>(
                        type: "character varying(128)",
                        maxLength: 128,
                        nullable: false
                    ),
                    opened_at = table.Column<DateTimeOffset>(
                        type: "timestamp with time zone",
                        nullable: false
                    ),
                    closed_at = table.Column<DateTimeOffset>(
                        type: "timestamp with time zone",
                        nullable: true
                    ),
                    last_value = table.Column<double>(type: "double precision", nullable: false),
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_alert_episodes", x => x.id);
                    table.ForeignKey(
                        name: "FK_alert_episodes_devices_device_id",
                        column: x => x.device_id,
                        principalTable: "devices",
                        principalColumn: "device_id",
                        onDelete: ReferentialAction.Cascade
                    );
                }
            );

            migrationBuilder.CreateTable(
                name: "alert_states",
                columns: table => new
                {
                    device_id = table.Column<string>(
                        type: "character varying(128)",
                        maxLength: 128,
                        nullable: false
                    ),
                    metric = table.Column<string>(
                        type: "character varying(128)",
                        maxLength: 128,
                        nullable: false
                    ),
                    last_value = table.Column<double>(type: "double precision", nullable: false),
                    episode_id = table.Column<Guid>(type: "uuid", nullable: true),
                    active = table.Column<bool>(type: "boolean", nullable: false),
                    breaches = table.Column<int>(type: "integer", nullable: false),
                    normals = table.Column<int>(type: "integer", nullable: false),
                    opened_at = table.Column<DateTimeOffset>(
                        type: "timestamp with time zone",
                        nullable: true
                    ),
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_alert_states", x => new { x.device_id, x.metric });
                    table.ForeignKey(
                        name: "FK_alert_states_devices_device_id",
                        column: x => x.device_id,
                        principalTable: "devices",
                        principalColumn: "device_id",
                        onDelete: ReferentialAction.Cascade
                    );
                }
            );

            migrationBuilder.CreateTable(
                name: "measurements",
                columns: table => new
                {
                    id = table.Column<Guid>(type: "uuid", nullable: false),
                    device_id = table.Column<string>(
                        type: "character varying(128)",
                        maxLength: 128,
                        nullable: false
                    ),
                    report_id = table.Column<string>(
                        type: "character varying(96)",
                        maxLength: 96,
                        nullable: false
                    ),
                    measured_at = table.Column<DateTimeOffset>(
                        type: "timestamp with time zone",
                        nullable: false
                    ),
                    immutable_json = table.Column<string>(type: "jsonb", nullable: false),
                    received_at = table.Column<DateTimeOffset>(
                        type: "timestamp with time zone",
                        nullable: false
                    ),
                    stored_at = table.Column<DateTimeOffset>(
                        type: "timestamp with time zone",
                        nullable: false
                    ),
                    temperature_c = table.Column<double>(type: "double precision", nullable: false),
                    humidity_rh = table.Column<double>(type: "double precision", nullable: false),
                    eco2_ppm = table.Column<int>(type: "integer", nullable: false),
                    aqi = table.Column<int>(type: "integer", nullable: false),
                    valid = table.Column<bool>(type: "boolean", nullable: false),
                    source = table.Column<string>(
                        type: "character varying(128)",
                        maxLength: 128,
                        nullable: false
                    ),
                    replayed = table.Column<bool>(type: "boolean", nullable: false),
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_measurements", x => x.id);
                    table.ForeignKey(
                        name: "FK_measurements_devices_device_id",
                        column: x => x.device_id,
                        principalTable: "devices",
                        principalColumn: "device_id",
                        onDelete: ReferentialAction.Cascade
                    );
                }
            );

            migrationBuilder.CreateTable(
                name: "status_requests",
                columns: table => new
                {
                    command_id = table.Column<Guid>(type: "uuid", nullable: false),
                    device_id = table.Column<string>(
                        type: "character varying(128)",
                        maxLength: 128,
                        nullable: false
                    ),
                    requested_at = table.Column<DateTimeOffset>(
                        type: "timestamp with time zone",
                        nullable: false
                    ),
                    replied_at = table.Column<DateTimeOffset>(
                        type: "timestamp with time zone",
                        nullable: true
                    ),
                    reply_json = table.Column<string>(type: "jsonb", nullable: true),
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_status_requests", x => x.command_id);
                    table.ForeignKey(
                        name: "FK_status_requests_devices_device_id",
                        column: x => x.device_id,
                        principalTable: "devices",
                        principalColumn: "device_id",
                        onDelete: ReferentialAction.Cascade
                    );
                }
            );

            migrationBuilder.CreateTable(
                name: "threshold_settings",
                columns: table => new
                {
                    device_id = table.Column<string>(
                        type: "character varying(128)",
                        maxLength: 128,
                        nullable: false
                    ),
                    temperature_min = table.Column<double>(
                        type: "double precision",
                        nullable: false
                    ),
                    temperature_max = table.Column<double>(
                        type: "double precision",
                        nullable: false
                    ),
                    humidity_min = table.Column<double>(type: "double precision", nullable: false),
                    humidity_max = table.Column<double>(type: "double precision", nullable: false),
                    eco2_max = table.Column<int>(type: "integer", nullable: false),
                    aqi_max = table.Column<int>(type: "integer", nullable: false),
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_threshold_settings", x => x.device_id);
                    table.ForeignKey(
                        name: "FK_threshold_settings_devices_device_id",
                        column: x => x.device_id,
                        principalTable: "devices",
                        principalColumn: "device_id",
                        onDelete: ReferentialAction.Cascade
                    );
                }
            );

            migrationBuilder.CreateIndex(
                name: "IX_alert_episodes_device_id_opened_at",
                table: "alert_episodes",
                columns: new[] { "device_id", "opened_at" }
            );

            migrationBuilder.CreateIndex(
                name: "IX_measurements_device_id_measured_at_id",
                table: "measurements",
                columns: new[] { "device_id", "measured_at", "id" }
            );

            migrationBuilder.CreateIndex(
                name: "IX_measurements_device_id_report_id",
                table: "measurements",
                columns: new[] { "device_id", "report_id" },
                unique: true
            );

            migrationBuilder.CreateIndex(
                name: "IX_measurements_measured_at",
                table: "measurements",
                column: "measured_at"
            );

            migrationBuilder.CreateIndex(
                name: "IX_status_requests_device_id",
                table: "status_requests",
                column: "device_id"
            );

            migrationBuilder.CreateIndex(
                name: "IX_status_requests_requested_at",
                table: "status_requests",
                column: "requested_at"
            );
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropTable(name: "alert_episodes");

            migrationBuilder.DropTable(name: "alert_states");

            migrationBuilder.DropTable(name: "measurements");

            migrationBuilder.DropTable(name: "status_requests");

            migrationBuilder.DropTable(name: "threshold_settings");

            migrationBuilder.DropTable(name: "devices");
        }
    }
}
