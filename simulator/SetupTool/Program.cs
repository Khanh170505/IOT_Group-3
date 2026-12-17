using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Identity;

if (args.Length is not (1 or 3))
    throw new ArgumentException("Usage: SetupTool <absolute-secrets-directory> [https-port mqtt-port]");
var httpsPort = args.Length == 3 ? ushort.Parse(args[1]) : 8443;
var mqttPort = args.Length == 3 ? ushort.Parse(args[2]) : 8883;
var directory = Path.GetFullPath(args[0]);
Directory.CreateDirectory(directory);
var source = Path.Combine(directory, "credentials.json");
var options = new JsonSerializerOptions { WriteIndented = true };
Credentials credentials;
if (File.Exists(source))
{
    credentials =
        JsonSerializer.Deserialize<Credentials>(File.ReadAllText(source))
        ?? throw new InvalidDataException("Invalid credentials file");
    if (
        credentials.Devices.Count != 10
        || credentials.Devices.Any(d => string.IsNullOrWhiteSpace(d.Password))
    )
        throw new InvalidDataException(
            "Existing credentials are incomplete; recover from backup instead of rotating database secrets."
        );
}
else
{
    if (Directory.EnumerateFileSystemEntries(directory).Any())
        throw new InvalidDataException(
            "credentials.json is missing but local secret artifacts survive. Restore the original private credentials from backup; refusing password rotation."
        );
    var password = RandomPassword();
    var hasher = new PasswordHasher<string>();
    credentials = new(
        "iaq_operator",
        password,
        hasher.HashPassword("iaq_operator", password),
        RandomPassword(),
        new("backend", RandomPassword()),
        Enumerable
            .Range(1, 10)
            .Select(i => new MqttCredential($"room-{i:00}", RandomPassword()))
            .ToList()
    );
    File.WriteAllText(source, JsonSerializer.Serialize(credentials, options));
}

var environment =
    $"POSTGRES_PASSWORD='{credentials.DatabasePassword}'\nAUTH_USERNAME='{credentials.OperatorUsername}'\nAUTH_PASSWORD_HASH='{credentials.OperatorPasswordHash}'\nMQTT_BACKEND_PASSWORD='{credentials.Backend.Password}'\n";
File.WriteAllText(Path.Combine(directory, "compose.env"), environment, new UTF8Encoding(false));
var users = new[] { credentials.Backend }.Concat(credentials.Devices);
File.WriteAllLines(
    Path.Combine(directory, "mosquitto.passwd"),
    users.Select(user => $"{user.Username}:{MosquittoHash(user.Password)}"),
    new UTF8Encoding(false)
);
var acl = new StringBuilder(
    "# Default deny: only exact listed device topics are authorized.\nuser backend\n"
);
foreach (var user in credentials.Devices)
{
    acl.AppendLine($"topic read iaq/v1/{user.Username}/telemetry");
    acl.AppendLine($"topic read iaq/v1/{user.Username}/status");
    acl.AppendLine($"topic write iaq/v1/{user.Username}/ack");
    acl.AppendLine($"topic write iaq/v1/{user.Username}/command");
}
foreach (var user in credentials.Devices)
{
    acl.AppendLine($"\nuser {user.Username}");
    acl.AppendLine($"topic write iaq/v1/{user.Username}/telemetry");
    acl.AppendLine($"topic write iaq/v1/{user.Username}/status");
    acl.AppendLine($"topic read iaq/v1/{user.Username}/ack");
    acl.AppendLine($"topic read iaq/v1/{user.Username}/command");
}
File.WriteAllText(
    Path.Combine(directory, "mosquitto.acl"),
    acl.ToString(),
    new UTF8Encoding(false)
);
File.WriteAllText(
    Path.Combine(directory, "ACCESS.md"),
    $"""
# Local access — SECRET, do not share or commit

Dashboard: https://localhost:{httpsPort}
Username: {credentials.OperatorUsername}
Password: {credentials.OperatorPassword}

Trust only the generated `ca.crt` after confirming this workspace owns it. Browser trust installation is manual; do not bypass certificate validation.

MQTT TLS: localhost:{mqttPort} (Wokwi gateway: host.wokwi.internal:{mqttPort}).
Individual MQTT and database credentials are in `credentials.json`; keep that file private.
Never paste `compose.env`, `credentials.json`, this guide, private keys or full `docker compose config` output into logs.
Do not delete PostgreSQL volumes or rotate these passwords on rerun. Back up this whole directory securely along with PostgreSQL backups.
""",
    new UTF8Encoding(false)
);
Console.WriteLine(
    "Local credentials ready. See ACCESS.md in the selected private directory."
);

static string RandomPassword() =>
    Convert.ToHexString(RandomNumberGenerator.GetBytes(32)).ToLowerInvariant();
static string MosquittoHash(string password)
{
    var salt = RandomNumberGenerator.GetBytes(12);
    const int iterations = 210000;
    var hash = Rfc2898DeriveBytes.Pbkdf2(
        Encoding.UTF8.GetBytes(password),
        salt,
        iterations,
        HashAlgorithmName.SHA512,
        64
    );
    return $"$7${iterations}${Convert.ToBase64String(salt)}${Convert.ToBase64String(hash)}";
}

record MqttCredential(string Username, string Password);

record Credentials(
    string OperatorUsername,
    string OperatorPassword,
    string OperatorPasswordHash,
    string DatabasePassword,
    MqttCredential Backend,
    List<MqttCredential> Devices
);
