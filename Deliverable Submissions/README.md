# IAQ submission index

See the [Role 5 results and scope](../role%205/Results.md). Use one [release archive](../RELEASE.md) and record its manifest revision on every result. The [developer results](../VERIFICATION.md) explain what to reproduce. Only the independent tester should change verdicts in the [acceptance matrix](../role%202/REQUIREMENTS_MATRIX.md).

## Technical dossier

| Part | Submission owner | State and remaining work |
|---|---|---|
| [D1. Requirements](D1_REQUIREMENTS%20By%20role%202.md) | Role 2 | Use v1.2 as agreed. Optional review if the scope changes. |
| [D2. Bill of materials](D2_BILL_OF_MATERIALS%20By%20role%203.md) | Role 3 | Complete for simulation. Costs describe a hypothetical physical node. |
| [D3. Architecture](D3_SYSTEM_ARCHITECTURE%20By%20role%201.md) | Role 1 | Four layers, protocols, decisions and ownership recorded. |
| [D4. Wiring](D4_WIRING_REFERENCE%20By%20role%203.md) | Role 3 | Actual Wokwi serial connections and separate prototype pin table included. |
| [D5. Database](D5_DATABASE_DESIGN%20By%20role%204.md) | Role 4 | Schema, keys, indexes and queries documented. |
| [D6. Interfaces](D6_INTERFACE_SPECIFICATION%20By%20role%205.md) | Role 5 | Role 2 supplied the draft. Check every route and permission, attach the runnable Postman collection, a blank environment and pass/fail output. |
| [D7. Screenshots and demo](D7_DEMO%20By%20role%205.md) | Role 5 | Add captioned main screens and a script pairing each action with its expected result. |
| [D8. Fault log and lessons](D8_FAULT_LOG%20By%20role%205.md) | Role 5 | Record each symptom, cause, fix, evidence, retest and lesson. Include failed runs. |

Keep D7 and D8 here with the suffix ` By role 5` before the extension. Keep live credentials and raw private logs outside the package.

## Role 5 run order

1. Read the [test guide](../ROLE_5_IMPLEMENTATION_GUIDE.md) and [course review](COURSE_REVIEW.md). Record the archive revision, OS, tool versions, device IDs, source and UTC times. Check startup from the packaged instructions.
2. Run component, integration and end-to-end tests. Map every D6 endpoint to an automated assertion and run the [Wokwi checks](../RELEASE.md#live-wokwi-checks). Preserve one ID across serial output, stored ack, SQL, API and the dashboard. Record defects even when a retry succeeds.
3. On an isolated stack, record broker link loss, backend restart, malformed payloads and simultaneous sends. Separately test WAN loss while the local network stays available. Do not interrupt a trial. Fix failures with the owner and retest the affected revision.
4. Reserve a stable machine. Capture at least 24 uninterrupted hours of Wokwi firmware operation and a seven-day system trial. Label each source. Keep daily counts of attempts, retries, unique reports, committed rows, gaps, restarts and interventions before retention removes old rows. Report stored records divided by sent messages, explain retries, and separately show unique delivery, longest uninterrupted run and intervention count. The two stopped runs establish neither duration.
5. Give the exact package and [handover dossier](HANDOVER.md) to another team. Record their unaided result. For each matrix row give expected and observed results, evidence path, verdict and owner. State what failed or remains untested before sign-off.

## Beyond D1 through D8

Use [Chapter 5](https://drive.google.com/file/d/1z24tpr_-igPmzK0Ida3h0qiegjKoP1f0/view), slides 15–17, 22, 68–80 and 83. These are linked requirements and supporting records, not eight more standalone reports.

| Item | What to prepare |
|---|---|
| Final report | Follow slide 71. Include cover and team, problem and scope, requirements, design, implementation, testing, evaluation, conclusions and future work, work division and references. Incorporate all eight dossier parts and explain choices. |
| Handover package | Submit the [six parts](HANDOVER.md) with the report, source, Compose files, simulator instructions and the receiving team's rebuild evidence. Obtain section 4.5.5 to finish the security cross-check. |
| Test and trial records | Attach the plan, matrix, four fault cases, device proof, duration logs and three reliability indicators. Follow the [publisher trial instructions](../RELEASE.md#repeat-the-publisher-trials) and report measured results only. |
| Defence | Prepare slides, a timed ten-minute talk, a rehearsed live demo, an offline backup video and a working local access path. Every member should be able to explain the system. |
| Assessment | Score the team against slides 68–70 with evidence. Problem 10, analysis/design 25, implementation 35, testing 10, report/presentation 15, teamwork 5. Each member sends their own 1–5 peer form privately to the lecturer. |
| Earlier milestones | Retain the original outline, quantified benefit and two-scenario analysis, schedule, [risk register and integration log](../role%202/INTEGRATION_LOG.md), progress reports, meeting notes, week-eight demo evidence, work allocation and contribution history. Verify existing records with the team. Do not reconstruct meetings or surveys as if they happened. |
The next decision after testing is whether the evidence supports release. If an item is blocked, record the reason and who can resolve it. Keep the slides and assessment aligned with the observed results.
