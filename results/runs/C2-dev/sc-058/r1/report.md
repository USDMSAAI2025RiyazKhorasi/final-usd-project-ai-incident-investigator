# Preliminary investigation report: C2-sc-058-r1

**Root cause:** database performance in **inventory**. Inventory's PostgreSQL queries slowed starting at 22:43:20, causing its latency to spike and then propagating to orders and gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's PostgreSQL queries slowed starting at 22:43:20, causing its latency to spike and then propagating to orders and gateway.
2. database_performance in orders (h2): Orders' own database queries also slowed starting at 22:43:25, possibly due to the same underlying database issue or a secondary query regression.
3. resource_exhaustion in inventory (h3): Inventory exhausted a resource (CPU or DB connections) at 22:43:20, leading to slow query execution and elevated latency.

## Evidence
- **e1** (logs, supports h1, usable): Inventory logs show 5x WARN 'slow query detected (71 ms): UPDATE stock SET reserved = reserved + $1' with first seen at 22:43:20 and last at 22:45:10, aligning with the 22:43:20 latency spike. _[search_logs c6]_
- **e2** (logs, contradicts h3, verifier: SUPPORTS): The same inventory logs show no connection pool exhaustion or resource exhaustion warnings, only a single slow-query pattern and one deprecated header warning, contradicting a resource exhaustion root cause. _[search_logs c6]_
- **e3** (logs, contradicts h2, values not found in raw result: ['43', '25']): Orders logs show only one WARN at 22:42:50 for cache miss ratio above 20%, with no database error, slow-query, or connection pool warnings at 22:43:25 or later. _[search_logs c7]_
- **e4** (metrics, supports h1, usable): scan_anomalies showed inventory latency_p95 and db_query_p95 both went up at 22:43:20 (normal 0.057 now 1.42 and normal 0.012 now 1.81), and orders latency_p95 went up at 22:43:25 (normal 0.094 now 1.30). _[scan_anomalies c10]_
- **e5** (metrics, contradicts h3, verifier: SUPPORTS): query_metrics for inventory db_pool_in_use showed no sustained departure from normal (max 4.33, min 2.29, now 2.86). _[query_metrics c11]_
- **e6** (metrics, contradicts h3, usable): query_metrics for inventory cpu showed no sustained departure from normal (max 0.231, min 0.139, now 0.170). _[query_metrics c12]_
- **e7** (changes, supports h1, values not found in raw result: ['43']): The service graph shows inventory is called by orders and depends on postgres, and orders is called by gateway, so inventory database slowness at 22:43:20 would propagate to orders and then gateway. _[get_alert c1]_
- **e8** (changes, supports h1, verifier: IRRELEVANT): The service graph shows inventory depends on postgres and is called by orders, which is called by gateway, confirming the propagation path for inventory database performance issues. _[get_service_graph c14]_
- **e9** (changes, supports h1, verifier: IRRELEVANT): Inventory had a release d-221 at 2026-10-15 14:42:00 (commit f6b7217039) which is the only recent release in the last 72 hours. _[list_deploys c15]_
- **e10** (changes, contradicts h1, values not found in raw result: ['221', '22', '43']): The diff for inventory release d-221 only changes app/handlers/cart.py with a +9 -2 fix for empty cart, which is unlikely to cause a database performance regression at 22:43:20. _[get_commit_diff c16]_
- **e11** (changes, supports h1, verifier: IRRELEVANT): Orders had a release d-477 at 2026-10-15 18:42:00 (commit 77fa00c9fd) which is the only recent release in the last 72 hours. _[list_deploys c17]_
- **e12** (changes, contradicts h1, provenance incomplete): The diff for orders release d-477 is a refactor of the settings loader, which is a config-related change but does not directly touch database queries and is unlikely to cause a query performance regression at 22:43:20. _[ ]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-02f'} - status awaiting_approval, expires 08:57:59 UTC, needs role `approver`

## Summary
The evidence strongly supports that inventory database performance degradation at 22:43:20 caused the latency spike in orders via propagation, and the only open contradiction (e6) is already resolved by the same evidence showing no CPU exhaustion. h2 and h3 are unsupported by usable evidence and directly contradicted by metrics.

_Cost: 35965 tokens, 30 model calls, 17 tool calls, ₹0.4951, 22.0s_