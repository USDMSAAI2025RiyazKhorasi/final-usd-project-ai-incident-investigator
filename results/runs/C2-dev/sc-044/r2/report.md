# Preliminary investigation report: C2-sc-044-r2

**Root cause:** resource exhaustion in **inventory**. Inventory CPU spiked at 20:10:55, and if inventory is on the same database cluster as orders/payments, this could have degraded database performance for payments and orders.

**Gate:** pass  |  confidence: stated 0.55, agreement 1.00, evidence margin 2.00, calibrated 0.72

## Hypotheses (ranked)
1. resource_exhaustion in inventory (h2): Inventory CPU spiked at 20:10:55, and if inventory is on the same database cluster as orders/payments, this could have degraded database performance for payments and orders.
2. dependency_unavailable in payments (h1): The bank dependency of payments became unavailable or slow, causing payments p95 latency to spike and propagate to orders and gateway.
3. dependency_unavailable in orders (h3): Orders may be experiencing a database performance issue on its postgres dependency, causing its own latency rise and the later error_rate spike at 20:14:20.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['bank API timeout connection error database query']): No WARN+ log lines for payments matching 'bank API timeout connection error database query' were found (c5). _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: IRRELEVANT): No WARN+ log lines for orders matching 'bank API timeout connection error database query' were found (c6). _[search_logs c6]_
- **e3** (logs, contradicts h2, verifier: IRRELEVANT): No WARN+ log lines for inventory matching 'CPU error retry' were found (c7). _[search_logs c7]_
- **e4** (metrics, contradicts h1, usable): The scan_anomalies c9 shows payments latency_p95 went up at 20:11:05 and orders latency_p95 at 20:11:10, but there is no database connection or query latency anomaly for either service, and payments depends on bank not postgres. _[scan_anomalies c9]_
- **e5** (metrics, contradicts h2, verifier: IRRELEVANT): The query_metrics c10 for orders db_pool_in_use shows normal 3.70 now 3.78 with no sustained departure from normal, contradicting the idea that inventory CPU spike at 20:10:55 degraded database performance for orders via shared postgres. _[query_metrics c10]_
- **e6** (metrics, contradicts h2, verifier: IRRELEVANT): The query_metrics c11 for orders db_query_p95 shows normal 0.025 now 0.021 with no sustained departure from normal, further contradicting the shared database performance degradation hypothesis. _[query_metrics c11]_
- **e7** (metrics, contradicts h2, verifier: IRRELEVANT): The query_metrics c12 for payments db_pool_in_use shows normal 3.90 now 3.32 with no sustained departure from normal, and there is no query latency metric shown to have risen, contradicting the shared database performance degradation hypothesis. _[query_metrics c12]_
- **e8** (changes, contradicts h1, values not found in raw result: ['20', '10', '00']): The service graph shows payments depends on bank and is called by orders, but there is no code or config change in payments between the last known good state and 20:10:00 that could have introduced a new bank API integration or connection pool change. _[get_service_graph c13]_
- **e9** (changes, contradicts h1, verifier: IRRELEVANT): The only payments release in the last 72 hours is d-327 at 2026-10-11 15:08:00, which is a settings loader refactor with no bank API or connection pool changes. _[list_deploys c14]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The commit diff for 9aaa2bdf72 only modifies app/settings.py with a tidy settings loader and does not add new dependency calls or bank API integration changes. _[get_commit_diff c15]_
- **e11** (changes, contradicts h2, values not found in raw result: ['457', '19', '55']): The only orders release in the last 72 hours is d-457 at 2026-10-11 19:08:00, which is a dependency bump and is after 20:10:00, so it cannot explain the inventory CPU spike at 20:10:55. _[list_deploys c14]_
- **e12** (changes, contradicts h3, values not found in raw result: ['457', '19', '14']): The only orders release in the last 72 hours is d-457 at 2026-10-11 19:08:00, which is a dependency bump and is after 20:10:00, so it cannot explain the orders latency rise and error_rate spike at 20:14:20. _[list_deploys c14]_
- **e13** (metrics, contradicts h1, values not found in raw result: ['1.00']): At 20:11:05 payments latency_p95 spiked to 1.72 (normal 0.162), but at 20:10:00 payments dependency_up was 1.00 with no sustained departure from normal (c19). _[scan_anomalies c18]_
- **e14** (metrics, supports h2, usable): At 20:10:55 inventory cpu spiked to 0.811 (normal 0.335), which is the earliest anomaly and precedes the payments latency spike at 20:11:05. _[scan_anomalies c18]_
- **e15** (logs, contradicts h1, usable): No WARN+ log lines for payments matching 'bank API timeout connection error retry' were found in the search. _[search_logs c20]_
- **e16** (logs, contradicts h1, values not found in raw result: ['11']): The only 6 WARN+ lines for payments in the broader search were at 20:12:45 and 20:14:25, outside the 20:10:00-20:11:10 window, and described worker heartbeat delay and config reload skip, not bank API issues. _[search_logs c21]_
- **e17** (logs, contradicts h1, verifier: INSUFFICIENT): No ERROR+ log lines for payments were found at all. _[search_logs c22]_
- **e18** (metrics, contradicts h1, verifier: IRRELEVANT): The service graph shows payments depends on bank and is called by orders, not by gateway directly, so a payments dependency issue would not directly cause gateway errors without orders being affected first. _[get_service_graph c23]_
- **e19** (metrics, contradicts h1, verifier: IRRELEVANT): The service graph shows orders and inventory both depend on postgres, so a payments bank dependency issue would not explain the inventory CPU spike or the shared database path to orders and payments. _[query_metrics c24]_
- **e20** (metrics, contradicts h2, verifier: IRRELEVANT): inventory memory shows normal 223, now 224, max 233, min 212 with no sustained departure from normal, contradicting a sustained resource exhaustion in memory. _[query_metrics c25]_
- **e21** (metrics, supports h2, usable): inventory cpu shows normal 0.335, now 0.811, max 0.879, min 0.264, departed from normal (up) at 20:10:55, consistent with a CPU spike on inventory. _[query_metrics c24]_

## Proposed action
restart **inventory**  - status awaiting_approval, expires 09:04:13 UTC, needs role `approver`

## Summary
Hypothesis h2 is the only one with a verified early anomaly, but its proposed propagation mechanism via shared database performance is contradicted by the available query and pool metrics. Hypothesis h1 is contradicted by the absence of bank API timeout logs and the lack of a database performance anomaly for payments. We need more evidence to resolve the true root cause.

_Cost: 74642 tokens, 57 model calls, 25 tool calls, ₹1.0729, 35.1s_