# Course review and decisions

This review follows [Chapter 5](https://drive.google.com/file/d/1z24tpr_-igPmzK0Ida3h0qiegjKoP1f0/view), slides 8 to 17 and the examples below. All 27 mistakes listed on slides 8 to 16 have a decision. The [verification register](../VERIFICATION.md) contains developer evidence. Role 5 records independent verdicts in the [matrix](../role%202/REQUIREMENTS_MATRIX.md).

## Design

| Slide | Mistake | Decision and evidence |
|---|---|---|
| 8 | Buying parts before defining the problem | Keep the D1 scope. Classroom and office staff need to see simulated ventilation conditions. No purchase is required. |
| 8 | A feature list without a user problem | Keep D1's users, objectives and acceptance cases. Add survey evidence to the report only if the team has it. |
| 8 | Missing measurable limits | Keep the 60-second cadence, 30-second recovery, 5-second display target and ten identities. Duration evidence is still open. |
| 9 | Choosing by price alone | The reference design maps temperature and humidity to AHT21, eCO2 and AQI to ENS160. No sensor accuracy is claimed. Before physical procurement compare durability, accuracy, environmental tolerance, power and cost against measured needs. |
| 9 | Ignoring placement | Indoor simulation only. No physical exposure or calibration is implied. Keep D2's ventilation and heat separation guidance for a prototype. |
| 9 | Omitting spares | D2 already separates the optional 263,000 VND allowance. Do not charge it to the simulator. |
| 10 | One protocol label for every hop | Updated D3 with Wi-Fi, forwarding, MQTT/TLS, HTTPS and PostgreSQL on the corresponding links. |
| 10 | A generic architecture diagram | Kept the project-specific four layers and added D4's actual serial diagram. Neither physical sensor is wired in Wokwi. |
| 10 | Unassigned responsibilities | Updated the [submission index](README.md). Role 5 owns final D6 through D8. The original authors still resolve defects in their components. |
| 11 | Selecting tools by familiarity | Added trade-offs to D3. See the six network constraints below. |
| 11 | Assuming someone can pay for cloud infrastructure | Keep local services. Verify simulator licence and gateway access on the receiving machine before scheduling the demo. |
| 11 | Ignoring service quotas | No hosted telemetry quota. Check Wokwi access for the planned duration. The helper can demonstrate the backend only. |

The six questions in section 2.2.11 are answered by the simulated route to a local host, continuous host power, one bounded JSON message per minute per node, a status downlink due in under 15 seconds, ten logical identities without a physical density requirement and team-operated network services with an external Wokwi dependency. Wi-Fi range and battery life are outside scope.

## Implementation and verification

| Slide | Mistake | Decision and evidence |
|---|---|---|
| 12 | Calling a short run reliable | Open. The two publisher trials stopped after about 34 minutes. Run an uninterrupted 24-hour firmware test and a seven-day system trial. Preserve actual daily counts. |
| 12 | Blocking the firmware loop | Keep the 10 ms loop delay and elapsed-time scheduling. The [firmware](../firmware/src/main.cpp) can wait for Wi-Fi and NTP at startup. Test unavailable startup services and recovery before claiming unattended startup. |
| 12 | Publishing credentials | Keep generated credentials, CA private keys and compiled binaries outside Git. The example uses the simulator network. Inspect the final archive and Postman export separately. |
| 13 | Returning entire tables | Keep the history range limit of seven days and page size of 500. D6 documents the separate alert history cap. |
| 13 | Missing device and time index | Keep the composite history index documented in D5 and [SQL](../database/schema.sql). |
| 13 | Duplicate storage after retries | Keep the device/report key, conflict handling and stored acknowledgement. Ten retry pairs and one Wokwi lost-ack trace confirmed the fix. |
| 14 | Styling before validating data | The combined run matched all 76 first-boot SQL records to API history and traced one report to Edge. Repeat before taking D7 screenshots. |
| 14 | Unbounded charts | The [dashboard](../backend/Iaq.Api/wwwroot/app.js) selects at most 500 observations for display. Keep the bound and test a full history window. |
| 14 | Mixing storage and display time | Keep UTC in storage and Asia/Ho_Chi_Minh in the UI. Compare one known timestamp across serial, SQL and screen. |
| 15 | Testing only normal conditions | Repeat the four faults on the candidate. Also test WAN loss separately. The broker partition is narrower than whole-host WAN loss. |
| 15 | Relying on a single screenshot | Keep automated regression, browser and live serial scripts. Save commands, inputs, expected results, actual results and revision for each independent run. |
| 15 | Failing to record defects | Role 5 should use the two documented incidents below as starting evidence for D8 and add independent findings. |
| 16 | Reporting actions without reasons | Use D3's alternatives, D5's index rationale and the distinction between storage and transport acknowledgements. Explain limitations in the final report. |
| 16 | No fallback video | Open. Record a local video with the data source, dashboard, fault and recovery visible. Check playback with networking disabled. |
| 16 | Rehearsing too late | Open. Reserve a timed ten-minute rehearsal before defence. Try two minutes for the problem and design, five for the demo, two for evidence and one for limitations. |

## Example projects and other warnings

- Slide 25. No mains relay or motion sensor is installed. The transferable risk is an unconfirmed command. The UI waits for a matching status UUID and can show a timeout. A saved threshold is a server setting.
- Slides 45 and 47. Soil-probe corrosion and outdoor ingress do not apply. D2 budgets cabling and accessories separately. Keep price sources, survey dates and allowances distinct. The history index addresses the repeated database warning.
- Slide 54. Bin-wall reflections and lid position do not apply. Invalid samples stay out of latest and live alerts. Two fresh breaches reduce transient alarms. Do not add a median filter that would change D1 behaviour.
- Slide 67. The simulator has no physical drift measurement. For real deployment, establish reference measurements, stabilization, comparison intervals and calibration records before making accuracy claims. Simulated eCO2 cannot establish actual CO2.
- Slides 72 and 75. Preserve work allocation and Git history. Maintain an owner, likelihood, impact and fallback per risk. Keep regular integration and meeting records. Physical supply delays and failed sensors are outside this build. Gateway policy, absent teammates and venue connectivity still matter.
- Chapter 3, part 3 slide 7 and part 4 slide 2. Radio shutdown and flushing serial output before deep sleep do not apply to the continuously connected simulator.

## Evidence to carry into D8

| Observed fault | Cause and correction | Retest and lesson |
|---|---|---|
| First and duplicate acknowledgement times differed | PostgreSQL kept microseconds. The backend now normalizes precision before producing the first timestamp. | Ten identical retry pairs in [developer verification](../VERIFICATION.md#phase-7-combined-release-check-20-december-2026). Test the serialized values across the database boundary. |
| Restore comparison failed despite identical rows | Four episodes opened together. SQL permits any order within a tie. The test now checks descending time and matches tied rows by ID. | Restored API reads and the isolated write passed in Phase 7. Assert the specified order and compare every field. |

## Before scoring the report

The team still needs to substantiate benefit. For a transparent sensitivity example, assume a staff member visits ten rooms once per day. At two minutes per room versus five minutes to review one dashboard, potential review time saved is 15 minutes per day. At four minutes per room versus ten minutes for the dashboard, it is 30 minutes. These are illustrative assumptions, not observations or proof of avoided inspections. Validate the baseline with users or label it as a model. The simulator cannot replace a physical inspection.

Use the [handover guide](HANDOVER.md) for the slide 17 rebuild test. The [submission index](README.md) tracks the remaining slide 79 and 80 self-assessment items. A successful local build does not prove another team can operate the package.
