using System.Text.Json;
using Iaq.Api.Domain;
using Iaq.Api.Persistence;
using Microsoft.EntityFrameworkCore;
namespace Iaq.Api.Services;
public sealed record Ack(string DeviceId,string ReportId,string Status,bool Duplicate,DateTimeOffset StoredAt);
public sealed record StatusReply([property:System.Text.Json.Serialization.JsonRequired]string DeviceId,[property:System.Text.Json.Serialization.JsonRequired]Guid CommandId,[property:System.Text.Json.Serialization.JsonRequired]string State,[property:System.Text.Json.Serialization.JsonRequired]int BufferSize,[property:System.Text.Json.Serialization.JsonRequired]int DiscardCount,[property:System.Text.Json.Serialization.JsonRequired]string Source);
public class Ingestion(IaqDb db,ILogger<Ingestion> log) {
 public static object View(Measurement m) {var original=JsonSerializer.Deserialize<Telemetry>(m.ImmutableJson,Wire.Json)!;return new {m.DeviceId,m.ReportId,original.MeasuredAt,m.TemperatureC,m.HumidityRh,m.Eco2Ppm,m.Aqi,m.Valid,m.Source,m.Replayed,m.ReceivedAt,m.StoredAt};}
 public async Task<Ack?> Receive(string id,ReadOnlyMemory<byte> bytes,bool retained,DateTimeOffset received,CancellationToken ct) {
  await using var tx=await db.Database.BeginTransactionAsync(ct);
  var device=await db.LockDevice(id,ct); if(device is null)return null;
  if(device.LastContactAt is null||received>device.LastContactAt)device.LastContactAt=received;
  var states=await db.AlertStates.Where(x=>x.DeviceId==id).ToListAsync(ct);
  Telemetry? t=null;
  if(!retained&&bytes.Length<=16384)try{t=JsonSerializer.Deserialize<Telemetry>(bytes.Span,Wire.Json);}catch(JsonException){}
  if(t is null||!TelemetryRules.IsValid(t,id,received)) {
   foreach(var s in states)s.Reset(); await db.SaveChangesAsync(ct); await tx.CommitAsync(ct);return null;
  }
  var old=await db.Measurements.SingleOrDefaultAsync(x=>x.DeviceId==id&&x.ReportId==t.ReportId,ct);
  if(old is not null) {
   await db.SaveChangesAsync(ct); await tx.CommitAsync(ct);
   if(!TelemetryRules.Same(JsonSerializer.Deserialize<Telemetry>(old.ImmutableJson,Wire.Json)!,t)){log.LogWarning("Conflicting immutable report {Device}/{Report}",id,t.ReportId);return null;}
   return new(id,t.ReportId,"stored",true,old.StoredAt);
  }
  var m=new Measurement{DeviceId=id,ReportId=t.ReportId,MeasuredAt=t.MeasuredAt,ImmutableJson=JsonSerializer.Serialize(t,Wire.Json),ReceivedAt=received,StoredAt=DateTimeOffset.UtcNow,TemperatureC=t.TemperatureC,HumidityRh=t.HumidityRh,Eco2Ppm=t.Eco2Ppm,Aqi=t.Aqi,Valid=t.Valid,Source=t.Source,Replayed=t.Replayed};
  db.Measurements.Add(m);
  using var latestDocument=device.LatestJson is null?null:JsonDocument.Parse(device.LatestJson);
  var latestTime=latestDocument?.RootElement.GetProperty("measured_at").GetDateTimeOffset()??device.LatestMeasuredAt;
  var fresh=TelemetryRules.Fresh(t,latestTime,received);
  if(t.Valid&&(!latestTime.HasValue||t.MeasuredAt>latestTime)) {device.LatestMeasuredAt=t.MeasuredAt;device.LatestJson=JsonSerializer.Serialize(View(m),Wire.Json);}
  var settings=(await db.ThresholdSettings.SingleAsync(x=>x.DeviceId==id,ct)).Value();
  foreach(var state in states) {
   if(!fresh){state.Reset();continue;}
   var value=state.Metric switch{"temperature"=>t.TemperatureC,"humidity"=>t.HumidityRh,"eco2"=>t.Eco2Ppm,_=>t.Aqi};
   state.LastValue=value;
   var change=state.Apply(settings.Breach(state.Metric,t),true,t.MeasuredAt);
   if(change==1){var episode=new AlertEpisode{DeviceId=id,Metric=state.Metric,OpenedAt=t.MeasuredAt,LastValue=value};db.AlertEpisodes.Add(episode);state.EpisodeId=episode.Id;}
   else if(state.EpisodeId.HasValue){var ep=await db.AlertEpisodes.SingleAsync(x=>x.Id==state.EpisodeId,ct);ep.LastValue=value;if(change==-1){ep.ClosedAt=t.MeasuredAt;state.EpisodeId=null;}}
  }
  await db.SaveChangesAsync(ct);await tx.CommitAsync(ct);
  return new(id,t.ReportId,"stored",false,m.StoredAt);
 }
 public async Task ReceiveStatus(string id,ReadOnlyMemory<byte> bytes,bool retained,DateTimeOffset received,CancellationToken ct) {
  await using var tx=await db.Database.BeginTransactionAsync(ct);var device=await db.LockDevice(id,ct);if(device is null)return;
  if(device.LastContactAt is null||received>device.LastContactAt)device.LastContactAt=received;
  StatusReply? r=null;if(!retained&&bytes.Length<=16384)try{r=JsonSerializer.Deserialize<StatusReply>(bytes.Span,Wire.Json);}catch(JsonException){}
  if(r is not null&&r.DeviceId==id&&!string.IsNullOrWhiteSpace(r.State)&&r.State.Length<=96&&r.BufferSize is >=0 and <=60&&r.DiscardCount>=0&&r.Source is "wokwi" or "local-publisher") {
   var request=await db.StatusRequests.SingleOrDefaultAsync(x=>x.CommandId==r.CommandId&&x.DeviceId==id,ct);
   if(request is not null&&request.RepliedAt is null&&received>=request.RequestedAt&&received-request.RequestedAt<TimeSpan.FromSeconds(15)) {
    request.RepliedAt=received;request.ReplyJson=JsonSerializer.Serialize(r,Wire.Json);device.LastStatusJson=request.ReplyJson;device.LastStatusAt=received;
   }
  }
  await db.SaveChangesAsync(ct);await tx.CommitAsync(ct);
 }
 public async Task<Settings?> SetSettings(string id,Settings settings,CancellationToken ct) {
  await using var tx=await db.Database.BeginTransactionAsync(ct);if(await db.LockDevice(id,ct) is null)return null;
  var saved=await db.ThresholdSettings.SingleAsync(x=>x.DeviceId==id,ct);var old=saved.Value();
  foreach(var s in await db.AlertStates.Where(x=>x.DeviceId==id).ToListAsync(ct)) {
   var changed=s.Metric switch{"temperature"=>old.TemperatureMin!=settings.TemperatureMin||old.TemperatureMax!=settings.TemperatureMax,"humidity"=>old.HumidityMin!=settings.HumidityMin||old.HumidityMax!=settings.HumidityMax,"eco2"=>old.Eco2Max!=settings.Eco2Max,_=>old.AqiMax!=settings.AqiMax};if(changed)s.Reset();
  }
  saved.Set(settings);await db.SaveChangesAsync(ct);await tx.CommitAsync(ct);return settings;
 }
}


