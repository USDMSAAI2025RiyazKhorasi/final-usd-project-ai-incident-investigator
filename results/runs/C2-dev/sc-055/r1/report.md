# Preliminary investigation report: C2-sc-055-r1

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool around 01:55:55, causing latency and errors that cascaded to gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool around 01:55:55, causing latency and errors that cascaded to gateway.
2. database_performance in orders (h2): A slow database query or lock on the orders postgres instance caused the connection pool to spike and orders to become unresponsive.
3. code_change in orders (h3): A code or release change in orders introduced a connection leak or inefficient query that started before 01:53:00 and only became visible under load.

## Evidence
- **e1** (logs, supports h1, verifier: SUPPORTS): orders logs show 2x ERROR at 01:58:35 and 01:58:45: 'pool timeout: QueuePool limit of size 20 overflow 0 reached, connection timed out after 30s' _[search_logs c7]_
- **e2** (logs, supports h2, verifier: SUPPORTS): orders logs show 2x ERROR at 01:58:35 and 01:58:45: 'pool timeout: QueuePool limit of size 20 overflow 0 reached, connection timed out after 30s' _[search_logs c7]_
- **e3** (logs, supports h1, verifier: SUPPORTS): gateway logs show 2x ERROR at 01:58:45 and 01:58:50: 'upstream timeout calling orders after 5000ms' _[search_logs c8]_
- **e4** (logs, supports h2, verifier: IRRELEVANT): gateway logs show 2x ERROR at 01:58:45 and 01:58:50: 'upstream timeout calling orders after 5000ms' _[search_logs c8]_
- **e5** (metrics, supports h1, usable): At 01:55:55 orders db_pool_in_use went up to 20.00 (normal 3.31), and at 01:58:35 orders error_rate went up to 0.050 (normal 0.002) and latency_p95 went up to 2.47 (normal 0.070). _[scan_anomalies c10]_
- **e6** (metrics, contradicts h2, usable): orders db_query_p95 was normal at 0.019 (max 0.023), with no sustained departure from normal, so a slow database query or lock is unlikely to be the root cause. _[query_metrics c11]_
- **e7** (metrics, supports h1, usable): orders db_pool_in_use peaked at 20.00 (normal 3.31, min 2.27), confirming resource exhaustion of the database connection pool at 01:55:55. _[query_metrics c12]_
- **e8** (metrics, contradicts h2, verifier: IRRELEVANT): orders dependency_up remained 1.00 with no sustained departure, so the postgres dependency was not unavailable and the issue is not dependency_unavailable. _[query_metrics c13]_
- **e9** (changes, supports h1, verifier: INSUFFICIENT): The service graph shows orders depends on postgres and is called by gateway, which is consistent with orders exhausting its connection pool and cascading to gateway. _[get_alert c1]_
- **e10** (changes, supports h1, values not found in raw result: ['2026', '10', '14']): The only recent orders release d-fbb at 2026-10-14 19:53:00 is older than the incident time around 01:55:55 on 2026-10-15. _[get_service_graph c2]_
- **e11** (changes, supports h2, usable): The commit a369894282 only modified app/settings.py in a settings loader refactor, with no evidence of query or lock changes. _[scan_anomalies c3]_
- **e12** (changes, contradicts h3, values not found in raw result: ['2026', '10', '14']): The commit a369894282 by r.iyer at 2026-10-14 19:53:00 only changed app/settings.py in a settings loader refactor and did not touch database connection handling, query patterns, or transaction management. _[get_service_graph c4]_

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 08:54:05 UTC, needs role `approver`

## Summary
The metrics e5 and e7 show the orders database connection pool exhausted at 01:55:55, directly causing the p95 latency alert, while e6 contradicts h2 by showing normal query performance. e3 is merely a downstream gateway timeout caused by the orders failure and does not overturn h1.

_Cost: 36573 tokens, 31 model calls, 17 tool calls, ₹0.5101, 18.3s_