# Preliminary investigation report: C0-sc-058-r3

**Root cause:** database performance in **inventory**. inventory's database query latency (db_query_p95) spiked to 1.81s at 22:43:20 while all other resources remained normal, causing orders latency to rise shortly after.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 8.00, calibrated 0.85

## Hypotheses (ranked)
1. database_performance in inventory (h1): inventory's database query latency (db_query_p95) spiked to 1.81s at 22:43:20 while all other resources remained normal, causing orders latency to rise shortly after.
2. code_change in orders (h2): orders p95 latency rose to 1.30s at 22:43:25, but its own db_query_p95 and error_rate stayed normal, indicating it is a symptom of inventory's slowness rather than a root cause.
3. resource_exhaustion in inventory (h3): inventory could theoretically be out of memory or CPU, but cpu (0.170), memory (218 MB), and db_pool_in_use (2.86) all remained within normal ranges, contradicting this hypothesis.

## Evidence
- **e1** (single, supports h1, usable): inventory latency_p95 and db_query_p95 went up at 22:43:20, the earliest departure, before orders at 22:43:25 and gateway at 22:43:35. _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): inventory db_query_p95 was 1.81s (normal 0.012) at 22:43:20, confirming severe database query slowdown. _[query_metrics c3]_
- **e3** (single, supports h1, usable): inventory cpu was 0.170 (normal 0.193), showing no CPU exhaustion. _[query_metrics c5]_
- **e4** (single, supports h1, usable): inventory memory was 218 MB (normal 212), showing no memory exhaustion. _[query_metrics c6]_
- **e5** (single, supports h1, usable): inventory db_pool_in_use was 2.86 (normal 3.30), showing no connection pool exhaustion. _[query_metrics c4]_
- **e6** (single, supports h1, usable): inventory dependency_up was 1.00, showing the database is reachable and the issue is query performance, not unavailability. _[query_metrics c7]_
- **e7** (single, supports h1, usable): inventory logs at 22:43:20 showed 'slow query detected (71 ms): UPDATE stock SET reserved = reserved + $1', aligning with the db_query_p95 spike. _[search_logs c11]_
- **e8** (single, supports h1, usable): get_service_graph shows orders calls inventory, so inventory slowness propagates to orders, explaining the alert on orders. _[get_service_graph c2]_
- **e9** (single, contradicts h2, usable): orders db_query_p95 was 0.029 (normal 0.024), so orders itself is not experiencing slow database queries. _[query_metrics c8]_
- **e10** (single, contradicts h2, usable): orders error_rate was 0.002 (normal), so orders is not failing with errors, only slow. _[query_metrics c12]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-02f'} - status awaiting_approval, expires 07:47:57 UTC, needs role `approver`

## Summary
The earliest anomaly at 22:43:20 was in inventory, where db_query_p95 jumped to 1.81s while all resource metrics stayed normal. Because orders calls inventory (per the service graph), orders latency rose five seconds later. The alert on orders is therefore a symptom. The root cause is inventory's database performance degradation.

_Cost: 30790 tokens, 15 model calls, 12 tool calls, ₹0.4096, 8.6s_