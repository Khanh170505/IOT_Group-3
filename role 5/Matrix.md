# D1 acceptance matrix (earlier run)

See [current results](Results.md) for the merged release candidate.

Run IDs refer to 20 December 2026 UTC directories in evidence/iaq-test. Pass applies to the stated check only. Raw logs remain local. The two integration runs overlap in coverage.

| D1 | Action and acceptance criterion | Observation and evidence | Scope |
|---|---|---|---|
| AT1 | Generate all four values every 60 s in Wokwi | PlatformIO build passed. Demo used 10 s locally | Wokwi run in [supplement](Wokwi.md) |
| AT2 | Repeat a report and reject conflicting data | One history row, duplicate flag on retry, no conflicting ACK. 061139Z | Pass for publisher |
| AT3 | Match a report to the browser within 5 s | Room 09, 26.7 °C, 2.463324 s. 061227Z | Pass for one sample |
| AT4 | Open and clear alerts after two consecutive samples | eCO₂ and AQI passed, including active state during settings changes. 061139Z | All four high and recovery states verified together in Wokwi. Equality, low thresholds and input endpoints verified in the supplement |
| AT5 | Change valid limits, reject invalid ones, restore | Browser 061227Z and Newman verified persistence and restoration | Pass for tested changes |
| AT6 | Correlate command and reply and check offline transition | 061139Z and 061227Z confirmed reply. See timing below | Wokwi reply matched in supplement |
| AT7 | Retry after outage without losing identity | 061154Z confirmed backend restart and retry. BufferChecks passed overflow and churn | Wokwi ACK loss, overflow, replay and reboot verified in the supplement |
| AT8 | Enforce bounded history and retain live state during cleanup | 061139Z bounds, 061212Z retention fixtures, 061227Z chart | Full capacity open |
| AT9 | Reject anonymous reads, missing CSRF and cross-device writes | Newman and 061212Z passed. Browser used temporary TLS exception with separate CA verification | Tested cases passed |
| AT10.1 | Operate with internet disconnected | Local deployment only. No WAN disconnection | Unrun |
| AT10.2 | Run 24 hours | Excluded for presentation deadline | Unrun |
| AT10.3 | Run seven days | Excluded for presentation deadline | Unrun |
| AT10.4 | External rebuild | Internal group only | Unrun |

## Additional evidence

The .NET suite passed 24/24. SetupTool built successfully. Integration passed 7 cases at 061139Z and 8 including restart at 061154Z. Persistence passed 5 at 061212Z. Chromium passed 7 functional checks at 061227Z and 5 UI checks at 061241Z. Newman passed 23 assertions.

The separate iaq-local publisher sent 61 unique reports from 06:03:43 through 06:13:43 UTC. Each ID matched a stored acknowledgement in .runtime/demo.log. This short sample cannot establish long-term reliability.

At 061547Z the real-time check detected offline and stale status after 180.295 seconds. The active eCO₂ alert remained visible. The accepted interval was 175–185 seconds. See D8 for the additional scenarios.
