using System.Net.Security;
using System.Security.Authentication;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using Iaq.Publisher;
using MQTTnet;
using MQTTnet.Client;
using MQTTnet.Protocol;

if (args.Contains("--help"))
{
    Console.WriteLine(
        """
IAQ LOCAL SIMULATION publisher (source=local-publisher; not Wokwi firmware)
--device room-01|all   --scenario normal|high|recovery|invalid|malformed|replay|duplicate
--count N             finite measurement cycles (default: unlimited)
--interval SECONDS    default 60; any override is logged as a TEST OVERRIDE
--host localhost      --port 8883
--secrets PATH        default .secrets/credentials.json
--ca PATH             default .secrets/ca.crt
--listen-only         no telemetry; respond to correlated status commands
--listen-seconds N    default 30 with --listen-only; finite runs wait up to 10s for ack
--output PATH         optional JSONL evidence (contains telemetry, never credentials)
Stop with Ctrl+C. Do not run firmware and this tool under the same identity simultaneously.
"""
    );
    return;
}
try
{
    var options = Options.Parse(args);
    using var cancellation = new CancellationTokenSource();
    Console.CancelKeyPress += (_, e) =>
    {
        e.Cancel = true;
        cancellation.Cancel();
    };
    var credentials =
        JsonSerializer.Deserialize<Credentials>(File.ReadAllText(options.Secrets))
        ?? throw new InvalidDataException("Invalid secrets file");
    var devices =
        options.Device == "all"
            ? credentials.Devices
            : credentials.Devices.Where(d => d.Username == options.Device).ToList();
    if (devices.Count == 0)
        throw new ArgumentException("Device is not registered in local credentials.");
    using var root = X509CertificateLoader.LoadCertificateFromFile(options.Ca);
    using var evidence = options.Output is null
        ? null
        : new StreamWriter(options.Output, append: true) { AutoFlush = true };
    var outputLock = new object();
    void Log(object item)
    {
        var line = JsonSerializer.Serialize(item);
        lock (outputLock)
        {
            Console.WriteLine(line);
            evidence?.WriteLine(line);
        }
    }
    Log(
        new
        {
            event_type = "run",
            source = "local-publisher",
            scenario = options.Scenario,
            device_count = devices.Count,
            interval_seconds = options.Interval,
            test_interval_override = options.Interval != 60,
            measurement_count = options.Count,
            listen_only = options.ListenOnly,
            started_at = DateTimeOffset.UtcNow,
        }
    );
    await Task.WhenAll(
        devices.Select(device => RunDevice(device, options, root, Log, cancellation.Token))
    );
}
catch (OperationCanceledException) { }
catch (Exception ex)
{
    // Broker/library errors must never serialize credentials or complete client options.
    Console.Error.WriteLine(
        $"Publisher failed ({ex.GetType().Name}). Check TLS hostname/CA, broker availability, credentials and command arguments."
    );
    Environment.ExitCode = 1;
}

static async Task RunDevice(
    DeviceCredential identity,
    Options options,
    X509Certificate2 root,
    Action<object> log,
    CancellationToken token
)
{
    using var client = new MqttFactory().CreateMqttClient();
    var pending = new PendingReportBuffer<Report>(60);
    var discarded = 0;
    var prefix = $"iaq/v1/{identity.Username}";
    var clientOptions = new MqttClientOptionsBuilder()
        .WithTcpServer(options.Host, options.Port)
        .WithClientId(identity.Username)
        .WithCredentials(identity.Username, identity.Password)
        .WithCleanSession()
        .WithKeepAlivePeriod(TimeSpan.FromSeconds(20))
        .WithTimeout(TimeSpan.FromSeconds(8))
        .WithTlsOptions(tls =>
            tls.UseTls()
                .WithTargetHost(options.Host)
                .WithSslProtocols(SslProtocols.Tls12 | SslProtocols.Tls13)
                .WithCertificateValidationHandler(context =>
                {
                    if (
                        context.Certificate is null
                        || (
                            context.SslPolicyErrors
                            & (
                                SslPolicyErrors.RemoteCertificateNameMismatch
                                | SslPolicyErrors.RemoteCertificateNotAvailable
                            )
                        ) != 0
                    )
                        return false;
                    using var leaf = X509CertificateLoader.LoadCertificate(
                        context.Certificate.GetRawCertData()
                    );
                    using var chain = new X509Chain();
                    chain.ChainPolicy.TrustMode = X509ChainTrustMode.CustomRootTrust;
                    chain.ChainPolicy.CustomTrustStore.Add(root);
                    chain.ChainPolicy.RevocationMode = X509RevocationMode.NoCheck; // Private local CA has no revocation endpoint.
                    chain.ChainPolicy.VerificationFlags = X509VerificationFlags.NoFlag;
                    chain.ChainPolicy.ApplicationPolicy.Add(
                        new System.Security.Cryptography.Oid("1.3.6.1.5.5.7.3.1")
                    );
                    if (context.Chain is not null)
                        foreach (
                            var element in context
                                .Chain.ChainElements.Cast<X509ChainElement>()
                                .Skip(1)
                        )
                            chain.ChainPolicy.ExtraStore.Add(element.Certificate);
                    return chain.Build(leaf);
                })
        )
        .Build();
    client.ApplicationMessageReceivedAsync += context =>
    {
        try
        {
            if (context.ApplicationMessage.Retain)
                return Task.CompletedTask;
            using var document = JsonDocument.Parse(context.ApplicationMessage.PayloadSegment);
            var body = document.RootElement;
            if (context.ApplicationMessage.Topic == prefix + "/ack")
            {
                if (
                    body.GetProperty("device_id").GetString() == identity.Username
                    && body.GetProperty("status").GetString() == "stored"
                )
                {
                    var reportId = body.GetProperty("report_id").GetString()!;
                    pending.Remove(reportId);
                    log(
                        new
                        {
                            event_type = "stored_ack",
                            device_id = identity.Username,
                            report_id = reportId,
                            duplicate = body.GetProperty("duplicate").GetBoolean(),
                            received_at = DateTimeOffset.UtcNow,
                        }
                    );
                }
            }
            else if (
                context.ApplicationMessage.Topic == prefix + "/command"
                && body.GetProperty("action").GetString() == "status"
            )
            {
                var commandId = body.GetProperty("command_id").GetString();
                if (!Guid.TryParse(commandId, out _))
                    return Task.CompletedTask;
                var reply = new
                {
                    device_id = identity.Username,
                    command_id = commandId,
                    state = "simulated",
                    buffer_size = pending.Count,
                    discard_count = discarded,
                    source = "local-publisher",
                };
                // Return the receive callback before awaiting QoS1 PUBACK, so MQTT receive dispatch cannot deadlock.
                _ = Task.Run(
                    async () =>
                    {
                        try
                        {
                            await client.PublishAsync(
                                new MqttApplicationMessageBuilder()
                                    .WithTopic(prefix + "/status")
                                    .WithPayload(JsonSerializer.Serialize(reply))
                                    .WithQualityOfServiceLevel(
                                        MqttQualityOfServiceLevel.AtLeastOnce
                                    )
                                    .Build(),
                                token
                            );
                            log(
                                new
                                {
                                    event_type = "status_reply",
                                    device_id = identity.Username,
                                    command_id = commandId,
                                    sent_at = DateTimeOffset.UtcNow,
                                    buffer_size = reply.buffer_size,
                                    discard_count = reply.discard_count,
                                }
                            );
                        }
                        catch (Exception ex) when (ex is not OperationCanceledException)
                        {
                            log(
                                new
                                {
                                    event_type = "status_delivery_failed",
                                    device_id = identity.Username,
                                    error_type = ex.GetType().Name,
                                }
                            );
                        }
                    },
                    token
                );
            }
        }
        catch (JsonException)
        {
            log(new { event_type = "ignored_malformed_response", device_id = identity.Username });
        }
        catch (InvalidOperationException)
        {
            log(new { event_type = "ignored_invalid_response", device_id = identity.Username });
        }
        catch (KeyNotFoundException)
        {
            log(new { event_type = "ignored_invalid_response", device_id = identity.Username });
        }
        return Task.CompletedTask;
    };
    async Task<bool> Connect()
    {
        if (client.IsConnected)
            return true;
        try
        {
            await client.ConnectAsync(clientOptions, token);
            await client.SubscribeAsync(
                new MqttClientSubscribeOptionsBuilder()
                    .WithTopicFilter(prefix + "/ack", MqttQualityOfServiceLevel.AtLeastOnce)
                    .WithTopicFilter(prefix + "/command", MqttQualityOfServiceLevel.AtLeastOnce)
                    .Build(),
                token
            );
            log(
                new
                {
                    event_type = "connected",
                    device_id = identity.Username,
                    at = DateTimeOffset.UtcNow,
                }
            );
            return true;
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            log(
                new
                {
                    event_type = "connection_failed",
                    device_id = identity.Username,
                    error_type = ex.GetType().Name,
                    at = DateTimeOffset.UtcNow,
                }
            );
            return false;
        }
    }
    async Task Send(Report report, bool replay)
    {
        await client.PublishAsync(
            new MqttApplicationMessageBuilder()
                .WithTopic(prefix + "/telemetry")
                .WithPayload(
                    JsonSerializer.Serialize(report with { replayed = report.replayed || replay })
                )
                .WithQualityOfServiceLevel(MqttQualityOfServiceLevel.AtLeastOnce)
                .Build(),
            token
        );
        log(
            new
            {
                event_type = "published",
                device_id = identity.Username,
                report_id = report.report_id,
                measured_at = report.measured_at,
                scenario = options.Scenario,
                replayed = report.replayed || replay,
                at = DateTimeOffset.UtcNow,
            }
        );
    }
    if (options.ListenOnly)
    {
        var end = DateTimeOffset.UtcNow.AddSeconds(options.ListenSeconds);
        while (DateTimeOffset.UtcNow < end)
        {
            await Connect();
            await Task.Delay(500, token);
        }
        if (!client.IsConnected)
            throw new IOException("Broker unavailable during listen window");
        return;
    }
    Report? duplicateOriginal = null;
    using var measurementTimer = new PeriodicTimer(TimeSpan.FromSeconds(options.Interval));
    for (var cycle = 0; options.Count == 0 || cycle < options.Count; cycle++)
    {
        token.ThrowIfCancellationRequested();
        var high = options.Scenario == "high" || (options.Scenario == "recovery" && cycle % 4 < 2);
        var report =
            options.Scenario == "duplicate" && cycle % 2 == 1
                ? duplicateOriginal! with
                {
                    replayed = true,
                }
                : new Report(
                    identity.Username,
                    Guid.NewGuid().ToString("N"),
                    DateTimeOffset.UtcNow.AddMinutes(options.Scenario == "replay" ? -5 : 0),
                    high ? 35 : 24,
                    high ? 85 : 50,
                    high ? 1800 : 650,
                    high ? 5 : 2,
                    options.Scenario != "invalid",
                    "local-publisher",
                    options.Scenario == "replay"
                );
        duplicateOriginal = report;
        if (options.Scenario != "malformed")
        {
            discarded += pending.Put(report.report_id, report);
            log(
                new
                {
                    event_type = "queued",
                    report.device_id,
                    report.report_id,
                    report.measured_at,
                    buffer_size = pending.Count,
                    discard_count = discarded,
                }
            );
        }
        if (await Connect())
        {
            try
            {
                if (options.Scenario == "malformed")
                {
                    await client.PublishAsync(
                        new MqttApplicationMessageBuilder()
                            .WithTopic(prefix + "/telemetry")
                            .WithPayload("{malformed-json")
                            .WithQualityOfServiceLevel(MqttQualityOfServiceLevel.AtLeastOnce)
                            .Build(),
                        token
                    );
                    log(
                        new
                        {
                            event_type = "published_malformed",
                            device_id = identity.Username,
                            at = DateTimeOffset.UtcNow,
                        }
                    );
                }
                else
                {
                    await Send(report, false); // A new sample is sent ahead of backlog.
                    foreach (
                        var buffered in pending
                            .Snapshot()
                            .Where(p => p.report_id != report.report_id)
                            .OrderBy(p => p.measured_at)
                            .Take(10)
                    )
                        await Send(buffered, true);
                }
            }
            catch (Exception ex) when (ex is not OperationCanceledException)
            {
                log(
                    new
                    {
                        event_type = "delivery_pending",
                        device_id = identity.Username,
                        error_type = ex.GetType().Name,
                        buffer_size = pending.Count,
                    }
                );
            }
        }
        if (options.Count == 0 || cycle + 1 < options.Count)
            await measurementTimer.WaitForNextTickAsync(token);
    }
    var deadline = DateTimeOffset.UtcNow.AddSeconds(10);
    while (pending.Count > 0 && DateTimeOffset.UtcNow < deadline)
        await Task.Delay(100, token);
    log(
        new
        {
            event_type = "complete",
            device_id = identity.Username,
            pending_count = pending.Count,
            discard_count = discarded,
            at = DateTimeOffset.UtcNow,
        }
    );
    if (pending.Count > 0)
        Environment.ExitCode = 2;
    if (client.IsConnected)
        await client.DisconnectAsync(new MqttClientDisconnectOptions(), token);
}

record DeviceCredential(string Username, string Password);

record Credentials(List<DeviceCredential> Devices);

record Report(
    string device_id,
    string report_id,
    DateTimeOffset measured_at,
    double temperature_c,
    double humidity_rh,
    int eco2_ppm,
    int aqi,
    bool valid,
    string source,
    bool replayed
);

record Options(
    string Device,
    string Scenario,
    int Count,
    double Interval,
    string Host,
    int Port,
    string Secrets,
    string Ca,
    bool ListenOnly,
    double ListenSeconds,
    string? Output
)
{
    public static Options Parse(string[] args)
    {
        var values = new Dictionary<string, string>();
        var allowed = new[]
        {
            "--device",
            "--scenario",
            "--count",
            "--interval",
            "--host",
            "--port",
            "--secrets",
            "--ca",
            "--listen-seconds",
            "--output",
        };
        var listen = false;
        for (var i = 0; i < args.Length; i++)
        {
            if (args[i] == "--listen-only")
            {
                listen = true;
                continue;
            }
            if (!allowed.Contains(args[i]) || i + 1 == args.Length)
                throw new ArgumentException("Unknown or missing option");
            values.Add(args[i], args[++i]);
        }
        string Get(string name, string fallback) => values.GetValueOrDefault(name, fallback);
        var device = Get("--device", "room-01");
        var scenario = Get("--scenario", "normal");
        var count = int.Parse(Get("--count", "0"));
        var interval = double.Parse(
            Get("--interval", "60"),
            System.Globalization.CultureInfo.InvariantCulture
        );
        var port = int.Parse(Get("--port", "8883"));
        var seconds = double.Parse(
            Get("--listen-seconds", "30"),
            System.Globalization.CultureInfo.InvariantCulture
        );
        if (
            !new[]
            {
                "normal",
                "high",
                "recovery",
                "invalid",
                "malformed",
                "replay",
                "duplicate",
            }.Contains(scenario)
            || count < 0
            || !double.IsFinite(interval)
            || interval < .1
            || port is < 1 or > 65535
            || !double.IsFinite(seconds)
            || seconds <= 0
        )
            throw new ArgumentException("Invalid scenario/count/interval/port/listen duration");
        return new(
            device,
            scenario,
            count,
            interval,
            Get("--host", "localhost"),
            port,
            Get("--secrets", ".secrets/credentials.json"),
            Get("--ca", ".secrets/ca.crt"),
            listen,
            seconds,
            values.GetValueOrDefault("--output")
        );
    }
}
