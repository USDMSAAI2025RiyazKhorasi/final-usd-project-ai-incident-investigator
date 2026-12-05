# Preliminary investigation report: C0-sc-055-r2

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool (db_pool_in_use reached max 20.00), causing p95 latency to spike and downstream gateway errors.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 3.00, calibrated 0.83

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool (db_pool_in_use reached max 20.00), causing p95 latency to spike and downstream gateway errors.
2. code_change in orders (h2): The recent settings loader refactor (commit a369894282) may have introduced a connection leak or improper connection handling that led to pool exhaustion.
3. database_performance in orders (h3): Although db_query_p95 is normal, a transient database slowdown could have contributed to connection hold times.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed orders db_pool_in_use went up at 01:55:55 (normal 3.31, now 20.00), then error_rate and latency_p95 at 01:58:35 (normal 0.002, now 0.050 and normal 0.070, now 2.47). _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics for orders db_pool_in_use confirmed normal 3.31, now 20.00, max 20.00, min 2.27, departed at 01:55:55. _[query_metrics c4]_
- **e3** (single, supports h1, usable): query_metrics for orders db_query_p95 showed normal 0.018, now 0.019, max 0.023, min 0.014, with no sustained departure from normal. _[query_metrics c5]_
- **e4** (single, supports h1, usable): search_logs for orders returned 2x ERROR first 01:58:35 last 01:58:45: pool timeout: QueuePool limit of size 20 overflow 0 reached, connection timed out after 30s. _[search_logs c9]_
- **e5** (single, contradicts h1, usable): query_metrics for orders request_rate showed normal 43.94, now 45.13, max 49.41, min 36.44, with no sustained departure from normal, ruling out a traffic surge. _[query_metrics c11]_

## Open contradictions
- e5 against h1

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 07:46:10 UTC, needs role `approver`

## Summary
The orders service experienced a database connection pool exhaustion (db_pool_in_use maxed at 20.00, normal 3.31) starting at 01:55:55 UTC, which led to p95 latency spiking above 1s and error_rate rising at 01:58:35 UTC. Gateway was affected only as a downstream caller. The most likely trigger is the code change in the recent settings loader refactor (commit a369894282), though the immediate root-cause category is resource_exhaustion.

_Cost: 41964 tokens, 17 model calls, 13 tool calls, ₹0.5420, 10.5s_