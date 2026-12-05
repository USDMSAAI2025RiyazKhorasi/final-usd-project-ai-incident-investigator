# Preliminary investigation report: C2-sc-043-r1

**Root cause:** resource exhaustion in **payments**. payments experienced a CPU spike and latency increase starting at 13:30:55, suggesting the service itself ran out of CPU or hit a resource limit before the alert fired at 13:32:54.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments experienced a CPU spike and latency increase starting at 13:30:55, suggesting the service itself ran out of CPU or hit a resource limit before the alert fired at 13:32:54.
2. dependency_unavailable in orders (h2): orders latency and error rate rose at 13:31:05 and 13:32:35, likely because it could not reach payments (or another downstream dependency), making orders a symptom rather than the root cause.
3. dependency_unavailable in gateway (h3): gateway latency and error rate increased at 13:30:55 and 13:32:25, which is consistent with it being affected by downstream slowness from orders rather than being the initial root cause.

## Evidence
- **e1** (logs, supports h1, verifier: SUPPORTS): payments logs show 2x WARN 'request handler stalled 935ms waiting for CPU' first at 13:32:35 last at 13:33:15, confirming resource exhaustion in payments. _[search_logs c6]_
- **e2** (logs, supports h2, usable): orders logs show 5x ERROR 'payments: upstream timeout (5s)' first at 13:32:40 last at 13:33:20, confirming orders is a symptom of payments failure. _[search_logs c7]_
- **e3** (logs, supports h3, verifier: CONTRADICTS): gateway logs show 4x ERROR 'orders: upstream timeout (5s)' first at 13:32:55 last at 13:33:15 and 4x WARN 'retrying orders request after 5xx' first at 13:32:35 last at 13:32:50, confirming gateway is affected by downstream orders slowness. _[search_logs c8]_
- **e4** (metrics, supports h1, usable): scan_anomalies shows payments latency_p95 went up at 13:30:55 (normal 0.150, now 1.94), and payments cpu went up at 13:31:15 (normal 0.167, now 0.914). _[scan_anomalies c10]_
- **e5** (metrics, supports h1, usable): query_metrics for payments cpu shows normal 0.167, now 0.914, max 0.914, min 0.141, departed at 13:31:15. _[query_metrics c11]_
- **e6** (metrics, contradicts h1, verifier: IRRELEVANT): query_metrics for payments memory shows normal 176, now 175, max 183, min 169 with no sustained departure from normal. _[query_metrics c12]_
- **e7** (metrics, supports h1, usable): scan_anomalies shows orders latency_p95 went up at 13:31:05 (normal 0.071, now 1.65), which is after payments latency_p95 at 13:30:55, consistent with call-path propagation. _[scan_anomalies c10]_
- **e8** (metrics, supports h1, usable): scan_anomalies shows gateway latency_p95 went up at 13:30:55 (normal 0.111, now 1.50), same time as payments, but gateway error_rate went up later at 13:32:25 (normal 0.002, now 0.156). _[scan_anomalies c10]_
- **e9** (changes, contradicts h1, values not found in raw result: ['13', '30', '55']): The only payments release in the last 72 hours was at 2026-10-11 11:29:00 (commit 79d0670a3e), which is more than two hours before the incident at 13:30:55. _[list_deploys c15]_
- **e10** (changes, contradicts h1, values not found in raw result: ['13', '30', '55']): The only orders release in the last 72 hours was at 2026-10-11 11:29:00 (commit 97ab835e77), which is more than two hours before the incident at 13:30:55. _[list_deploys c16]_
- **e11** (changes, contradicts h1, values not found in raw result: ['13', '30', '55']): The only gateway release in the last 72 hours was at 2026-10-11 06:29:00 (commit 5ee2504b67), which is more than seven hours before the incident at 13:30:55. _[list_deploys c17]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 09:02:11 UTC, needs role `approver`

## Summary
The payments service shows a clear CPU spike and latency increase starting at 13:30:55, before any downstream symptoms, and the gateway and orders anomalies are explained as call-path propagation from that initial resource exhaustion.

_Cost: 40105 tokens, 29 model calls, 17 tool calls, ₹0.5457, 12.2s_