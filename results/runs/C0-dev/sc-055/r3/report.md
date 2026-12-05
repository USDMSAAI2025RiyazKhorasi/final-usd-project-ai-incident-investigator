# Preliminary investigation report: C0-sc-055-r3

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool (20/20 in use starting at 01:55:55), causing high latency and downstream gateway errors.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 4.00, calibrated 0.82

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool (20/20 in use starting at 01:55:55), causing high latency and downstream gateway errors.
2. code_change in orders (h2): The recent settings loader refactor (commit a369894282 at 19:53:00) may have introduced a bug that fails to release database connections, leading to pool exhaustion.
3. database_performance in orders (h3): Slow database queries could be holding connections open, though db_query_p95 remained normal at 0.019s.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed orders db_pool_in_use went up at 01:55:55, the earliest departure, while error_rate and latency_p95 rose later at 01:58:35. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics confirmed orders db_pool_in_use is at max 20.00 with normal 3.31, departed at 01:55:55. _[query_metrics c4]_
- **e3** (single, supports h1, usable): query_metrics showed orders request_rate normal at 45.13 with no sustained departure, ruling out a traffic spike. _[query_metrics c10]_
- **e4** (single, supports h1, usable): query_metrics showed orders db_query_p95 normal at 0.019 with no sustained departure, ruling out slow queries as the primary cause. _[query_metrics c5]_
- **e5** (single, supports h2, usable): list_deploys showed a recent orders release d-fbb at 2026-10-14 19:53:00 (commit a369894282) by r.iyer, a code change that could have introduced the connection leak. _[list_deploys c6]_
- **e6** (single, supports h1, usable): search_logs found 2x ERROR at 01:58:35-01:58:45: pool timeout: QueuePool limit of size 20 overflow 0 reached, connection timed out after 30s. _[search_logs c8]_

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 07:46:19 UTC, needs role `approver`

## Summary
The root cause is resource exhaustion in the orders service: its database connection pool (size 20) became fully saturated at 01:55:55, well before the alert at 01:58:25. Request rate and query latency were normal, indicating connections were being held open rather than slow queries. A recent code change (settings loader refactor at 19:53:00) is the likely trigger for the connection leak. Downstream gateway errors and latency at 01:58:45 are symptoms of the orders failure.

_Cost: 30674 tokens, 15 model calls, 13 tool calls, ₹0.4015, 9.0s_