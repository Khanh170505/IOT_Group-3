using System.Net.Security;
using System.Security.Authentication;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;
using System.Threading.Channels;
using Iaq.Api.Domain;
using MQTTnet;
using MQTTnet.Client;
using MQTTnet.Protocol;

namespace Iaq.Api.Services;

public class MqttWorker(IServiceScopeFactory scopes, IConfiguration config, ILogger<MqttWorker> log)
    : BackgroundService
{
    readonly IMqttClient client = new MqttFactory().CreateMqttClient();
    readonly Channel<(string Device, Ack Ack)> acknowledgments = Channel.CreateBounded<(
        string,
        Ack
    )>(
        new BoundedChannelOptions(256)
        {
            SingleReader = true,
            FullMode = BoundedChannelFullMode.Wait,
        }
    );
    volatile bool subscribed;
    public bool Connected => client.IsConnected && subscribed;

    public async Task Publish(string id, string suffix, object body, CancellationToken ct)
    {
        if (!Connected)
            throw new InvalidOperationException("MQTT unavailable");
        var result = await client.PublishAsync(
            new MqttApplicationMessageBuilder()
                .WithTopic($"iaq/v1/{id}/{suffix}")
                .WithPayload(JsonSerializer.Serialize(body, Wire.Json))
                .WithQualityOfServiceLevel(MqttQualityOfServiceLevel.AtLeastOnce)
                .WithRetainFlag(false)
                .Build(),
            ct
        );
        if ((int)result.ReasonCode >= 128)
            throw new InvalidOperationException("Broker rejected publication");
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        var caPath =
            config["Mqtt:CaFile"] ?? throw new InvalidOperationException("Mqtt:CaFile required");
        using var ca = X509CertificateLoader.LoadCertificateFromFile(caPath);
        var options = new MqttClientOptionsBuilder()
            .WithClientId(config["Mqtt:ClientId"] ?? "iaq-backend")
            .WithTcpServer(
                config["Mqtt:Host"] ?? throw new InvalidOperationException("Mqtt:Host required"),
                config.GetValue<int?>("Mqtt:Port") ?? 8883
            )
            .WithCredentials(
                config["Mqtt:Username"]
                    ?? throw new InvalidOperationException("Mqtt:Username required"),
                config["Mqtt:Password"]
                    ?? throw new InvalidOperationException("Mqtt:Password required")
            )
            .WithCleanSession()
            .WithKeepAlivePeriod(TimeSpan.FromSeconds(20))
            .WithTlsOptions(t =>
                t.UseTls()
                    .WithSslProtocols(SslProtocols.Tls12 | SslProtocols.Tls13)
                    .WithCertificateValidationHandler(args =>
                    {
                        if (
                            args.Certificate is null
                            || (
                                args.SslPolicyErrors & SslPolicyErrors.RemoteCertificateNameMismatch
                            ) != 0
                            || (
                                args.SslPolicyErrors & SslPolicyErrors.RemoteCertificateNotAvailable
                            ) != 0
                        )
                            return false;
                        using var cert = X509CertificateLoader.LoadCertificate(
                            args.Certificate.GetRawCertData()
                        );
                        using var chain = new X509Chain();
                        chain.ChainPolicy.TrustMode = X509ChainTrustMode.CustomRootTrust;
                        chain.ChainPolicy.CustomTrustStore.Add(ca);
                        chain.ChainPolicy.RevocationMode = X509RevocationMode.NoCheck;
                        chain.ChainPolicy.ApplicationPolicy.Add(new Oid("1.3.6.1.5.5.7.3.1"));
                        if (args.Chain is not null)
                            foreach (var element in args.Chain.ChainElements)
                                chain.ChainPolicy.ExtraStore.Add(element.Certificate);
                        return chain.Build(cert);
                    })
            )
            .Build();
        client.DisconnectedAsync += _ =>
        {
            subscribed = false;
            return Task.CompletedTask;
        };
        client.ApplicationMessageReceivedAsync += async args =>
        {
            var received = DateTimeOffset.UtcNow;
            try
            {
                var parts = args.ApplicationMessage.Topic.Split('/');
                if (parts.Length != 4 || parts[0] != "iaq" || parts[1] != "v1")
                    return;
                using var scope = scopes.CreateScope();
                var ingest = scope.ServiceProvider.GetRequiredService<Ingestion>();
                var payload = args.ApplicationMessage.PayloadSegment.AsMemory();
                if (parts[3] == "telemetry")
                {
                    var ack = await ingest.Receive(
                        parts[2],
                        payload,
                        args.ApplicationMessage.Retain,
                        received,
                        stoppingToken
                    );
                    if (ack is not null && !acknowledgments.Writer.TryWrite((parts[2], ack)))
                        log.LogWarning(
                            "Stored acknowledgment queue full; device must retry {Device}/{Report}",
                            parts[2],
                            ack.ReportId
                        );
                }
                else if (parts[3] == "status")
                    await ingest.ReceiveStatus(
                        parts[2],
                        payload,
                        args.ApplicationMessage.Retain,
                        received,
                        stoppingToken
                    );
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested) { }
            catch (Exception ex)
            {
                log.LogError(
                    ex,
                    "MQTT handling failed; no stored acknowledgment issued for uncommitted work"
                );
            }
        };
        var sender = SendAcknowledgments(stoppingToken);
        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                if (!client.IsConnected)
                {
                    subscribed = false;
                    await client.ConnectAsync(options, stoppingToken);
                }
                if (!subscribed)
                {
                    var subscription = await client.SubscribeAsync(
                        new MqttClientSubscribeOptionsBuilder()
                            .WithTopicFilter(f =>
                                f.WithTopic("iaq/v1/+/telemetry")
                                    .WithQualityOfServiceLevel(
                                        MqttQualityOfServiceLevel.AtLeastOnce
                                    )
                            )
                            .WithTopicFilter(f =>
                                f.WithTopic("iaq/v1/+/status")
                                    .WithQualityOfServiceLevel(
                                        MqttQualityOfServiceLevel.AtLeastOnce
                                    )
                            )
                            .Build(),
                        stoppingToken
                    );
                    if (subscription.Items.Any(x => (int)x.ResultCode >= 128))
                        throw new InvalidOperationException("MQTT subscription rejected");
                    subscribed = true;
                    log.LogInformation("MQTT connected and subscriptions active");
                }
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception ex)
            {
                log.LogWarning(ex, "MQTT connection failed; retry in 3 seconds");
            }
            try
            {
                await Task.Delay(TimeSpan.FromSeconds(3), stoppingToken);
            }
            catch (OperationCanceledException)
            {
                break;
            }
        }
        acknowledgments.Writer.TryComplete();
        await sender;
    }

    // Acknowledgments are sent independently so QoS1 PUBACK processing never waits on its own receive callback.
    private async Task SendAcknowledgments(CancellationToken ct)
    {
        try
        {
            await foreach (var item in acknowledgments.Reader.ReadAllAsync(ct))
            {
                try
                {
                    await Publish(item.Device, "ack", item.Ack, ct);
                }
                catch (OperationCanceledException) when (ct.IsCancellationRequested)
                {
                    break;
                }
                catch (Exception ex)
                {
                    log.LogWarning(
                        ex,
                        "Stored acknowledgment publication failed; client retry recovers"
                    );
                }
            }
        }
        catch (OperationCanceledException) when (ct.IsCancellationRequested) { }
    }

    public override void Dispose()
    {
        client.Dispose();
        base.Dispose();
    }
}
