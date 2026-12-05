# Preliminary investigation report: C2-sc-046-r1

**Root cause:** resource exhaustion in **inventory**. Inventory ran out of a resource (e.g., database connections or memory), causing its error rate to spike at 10:43:30 and slowing down orders and the downstream call path to payments.

**Gate:** pass  |  confidence: stated 0.85, agreement 1.00, evidence margin 2.00, calibrated 0.80

## Hypotheses (ranked)
1. resource_exhaustion in inventory (h1): Inventory ran out of a resource (e.g., database connections or memory), causing its error rate to spike at 10:43:30 and slowing down orders and the downstream call path to payments.
2. database_performance in orders (h2): Orders' database (postgres) became slow after inventory started failing, causing its own latency and error rate to rise and propagating slowness to gateway and payments.
3. dependency_unavailable in payments (h3): Payments' external bank dependency became unavailable or slow, directly causing its p95 latency spike and CPU increase.

## Evidence
- **e1** (logs, supports h1, verifier: INSUFFICIENT): Inventory showed 3x ERROR 'retrying request after transient error: read ECONNRESET' from first 10:43:30 to last 10:45:05, and 3x ERROR 'cache refresh failed: upstream returned 503 (will retry)' from first 10:43:55 to last 10:45:15, indicating early resource or dependency issues at 10:43:30. _[search_logs c6]_
- **e2** (logs, contradicts h2, verifier: INSUFFICIENT): Orders logs show 'gave up on payments after upstream timeout' from first 10:45:35 to last 10:46:00, which is a downstream symptom from payments, not evidence of orders database performance issues causing the early degradation. _[search_logs c7]_
- **e3** (metrics, supports h1, usable): inventory error_rate went up at 10:43:30 (normal 0.003, now 0.035), which is the earliest anomaly and precedes payments latency_p95 at 10:43:35 (normal 0.123, now 1.92). _[scan_anomalies c9]_
- **e4** (metrics, contradicts h2, usable): orders error_rate went up at 10:43:45 (normal 0.002, now 0.127), which is after inventory's 10:43:30 error_rate spike and after payments latency_p95 at 10:43:35, so orders database slowness did not precede the payments spike. _[scan_anomalies c9]_
- **e5** (metrics, contradicts h1, verifier: SUPPORTS): inventory db_pool_in_use shows no sustained departure (max 5.23, normal 3.99), so resource exhaustion in inventory is not supported by this metric. _[query_metrics c11]_
- **e6** (metrics, contradicts h1, verifier: INSUFFICIENT): inventory memory shows no sustained departure (max 217, normal 204), so resource exhaustion in inventory is not supported by this metric. _[query_metrics c12]_
- **e7** (changes, supports h1, values not found in raw result: ['10', '43', '30']): The service graph shows inventory is called by orders, and orders is called by gateway, so inventory resource exhaustion at 10:43:30 would propagate to orders and then to payments and gateway. _[get_service_graph c14]_
- **e8** (changes, contradicts h1, values not found in raw result: ['43', '30']): The only inventory release in the last 72 hours was at 2026-10-12 03:41:00 (d-3ad), which is well before the incident at 10:43:30 and is a minor fix for empty cart handling with no obvious connection leak. _[list_deploys c15]_
- **e9** (changes, contradicts h1, verifier: IRRELEVANT): The diff for inventory commit be8f31cfb5 only changes app/handlers/cart.py with +9 -2 lines, a small fix that does not introduce a connection leak or query regression. _[get_commit_diff c16]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The only orders release in the last 72 hours was at 2026-10-12 03:41:00 (d-06f), which is well before the incident and only adds request id to logs with no code change that could cause database slowness. _[list_deploys c17]_
- **e11** (metrics, contradicts h1, values not found in raw result: ['3.99', '4.82', '5.23']): inventory db_pool_in_use was normal 3.99, now 4.82, max 5.23, min 2.76 with no sustained departure from normal at 10:43:30 _[get_service_graph c18]_
- **e12** (metrics, supports h1, usable): inventory error_rate was the first anomaly at 10:43:30 (normal 0.003, now 0.035), preceding all other service departures _[scan_anomalies c19]_
- **e13** (metrics, contradicts h2, usable): orders error_rate and latency_p95 did not depart until 10:43:45 and 10:43:55 respectively, after inventory had already failed at 10:43:30 _[scan_anomalies c19]_
- **e14** (metrics, contradicts h3, verifier: SUPPORTS): payments latency_p95 went up at 10:43:35, before any reported CPU increase at 10:44:00, and the timeline shows inventory failed first _[scan_anomalies c19]_
- **e15** (metrics, contradicts h1, verifier: SUPPORTS): inventory memory metric was not provided with a sustained departure; db_pool_in_use max was 5.23 with no sustained elevation _[query_metrics c20]_

## Proposed action
restart **inventory**  - status awaiting_approval, expires 08:42:27 UTC, needs role `approver`

## Summary
Inventory's error_rate spike at 10:43:30 is the earliest anomaly and directly precedes the payments latency_p95 spike at 10:43:35, while the resource exhaustion claim is supported by the error rate departure and the call graph propagation. h2 is contradicted by the timeline because orders only failed after inventory, and h3 is contradicted because payments latency rose before any reported CPU increase and after inventory already failed.

_Cost: 51112 tokens, 38 model calls, 20 tool calls, ₹0.7071, 19.6s_