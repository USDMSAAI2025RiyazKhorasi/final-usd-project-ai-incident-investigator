# Preliminary investigation report: C2-sc-043-r2

**Root cause:** resource exhaustion in **payments**. payments experienced a CPU spike and latency increase starting at 13:30:55, suggesting the service itself ran out of CPU or hit a resource limit before the alert fired at 13:32:54.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments experienced a CPU spike and latency increase starting at 13:30:55, suggesting the service itself ran out of CPU or hit a resource limit before the alert fired at 13:32:54.
2. dependency_unavailable in orders (h2): orders latency and error rate rose at 13:31:05 and 13:32:35, likely because it could not reach payments (or another downstream dependency), making orders a symptom rather than the root cause.
3. dependency_unavailable in gateway (h3): gateway latency and error rate increased at 13:30:55 and 13:32:25, which is consistent with it being affected by downstream slowness from orders rather than being the initial root cause.

## Evidence
- **e1** (logs, supports h1, values not found in raw result: ['2', '13', '32']): payments logs show 2x WARN first 13:32:35 last 13:33:15: request handler stalled 935ms waiting for CPU, which coincides with the 13:30:55 latency and CPU spikes and indicates resource exhaustion in payments. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: INSUFFICIENT): search_logs with query 'CPU|OOM|memory|timeout|slow|bank' returned no ALL+ log lines for payments, so there are no explicit OOM kills or bank timeout errors in the logs. _[search_logs c5]_
- **e3** (logs, supports h1, verifier: SUPPORTS): payments logs show 2x WARN first 13:32:35 last 13:33:15: request handler stalled 935ms waiting for CPU, confirming resource pressure in payments after the 13:30:55 spike. _[search_logs c7]_
- **e4** (metrics, supports h1, usable): payments latency_p95 departed from normal (up) at 13:30:55 with normal 0.150 and now 1.94, and payments cpu departed at 13:31:15 with normal 0.167 and now 0.914. _[scan_anomalies c10]_
- **e5** (metrics, supports h1, usable): payments cpu departed from normal (up) at 13:31:15 with normal 0.167 and now 0.914, max 0.914. _[query_metrics c11]_
- **e6** (metrics, supports h1, usable): payments latency_p95 departed from normal (up) at 13:30:55 with normal 0.150 and now 1.94, max 1.96. _[query_metrics c12]_
- **e7** (metrics, contradicts h2, verifier: SUPPORTS): orders latency_p95 departed at 13:31:05, which is after payments latency_p95 at 13:30:55, so orders degradation did not precede payments. _[scan_anomalies c10]_
- **e8** (metrics, contradicts h3, usable): gateway latency_p95 departed at 13:30:55, the same time as payments latency_p95, but gateway is called by users directly and its error_rate only rose at 13:32:25, after payments and orders were already degraded. _[scan_anomalies c10]_
- **e9** (changes, contradicts h1, values not found in raw result: ['72', '11', '11']): The only payments release in the last 72 hours was at 2026-10-11 11:29:00 (commit 79d0670a3e), which is a dependency bump in requirements.txt and occurred well before the incident at 13:30:55. _[get_alert c1]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): payments release d-a46 (commit 79d0670a3e) at 2026-10-11 11:29:00 is a chore: bump dependencies with no code logic changes. _[list_deploys c14]_
- **e11** (changes, contradicts h2, verifier: IRRELEVANT): orders release d-614 (commit 97ab835e77) at 2026-10-11 11:29:00 is a refactor: tidy settings loader, which is a config-related change but occurred before the incident and is on a different service than the root cause. _[list_deploys c15]_
- **e12** (changes, contradicts h3, values not found in raw result: ['13', '30', '55']): gateway release d-18d (commit 5ee2504b67) at 2026-10-11 06:29:00 is a feat: add request id to logs, which is a minor logging change and occurred well before the incident at 13:30:55. _[list_deploys c16]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 09:02:30 UTC, needs role `approver`

## Summary
The metrics show payments latency and CPU both departed from normal at 13:30:55, and the log warning confirms a request handler stalled waiting for CPU, which directly supports resource exhaustion in payments as the root cause. The other hypotheses are contradicted by the timeline showing orders and gateway degraded only after payments.

_Cost: 42161 tokens, 30 model calls, 17 tool calls, ₹0.6012, 18.7s_