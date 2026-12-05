# Preliminary investigation report: C0-sc-058-r1

**Root cause:** database performance in **inventory**. inventory's own database query p95 latency spiked to 1.81s due to a slow UPDATE stock query, causing downstream orders and gateway latency to rise.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 1.00, calibrated 0.74

## Hypotheses (ranked)
1. database_performance in inventory (h1): inventory's own database query p95 latency spiked to 1.81s due to a slow UPDATE stock query, causing downstream orders and gateway latency to rise.
2. dependency_unavailable in orders (h2): orders could be affected by inventory being slow, but its own db_query_p95 remained normal (0.029), so it is not the root cause.
3. dependency_unavailable in gateway (h3): gateway latency rose after orders and inventory, and it has no external dependencies, so it is a downstream symptom.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed inventory latency_p95 and db_query_p95 went up at 22:43:20, before orders at 22:43:25 and gateway at 22:43:35. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): get_service_graph showed orders calls inventory, so inventory slowness propagates to orders and then gateway. _[get_service_graph c3]_
- **e3** (single, supports h1, usable): query_metrics for inventory db_query_p95 showed normal 0.012, now 1.81, departed at 22:43:20. _[query_metrics c4]_
- **e4** (single, contradicts h1, usable): query_metrics for inventory db_pool_in_use showed normal 3.30, now 2.86, no sustained departure, ruling out resource exhaustion of DB connections. _[query_metrics c5]_
- **e5** (single, contradicts h1, usable): query_metrics for inventory cpu showed normal 0.193, now 0.170, no sustained departure, ruling out CPU resource exhaustion. _[query_metrics c6]_
- **e6** (single, contradicts h1, usable): query_metrics for inventory memory showed normal 212, now 218, no sustained departure, ruling out memory resource exhaustion. _[query_metrics c7]_
- **e7** (single, supports h1, usable): search_logs for inventory at WARN level found 5x 'slow query detected (71 ms): UPDATE stock SET reserved = reserved + $1' first seen at 22:43:20, matching the anomaly start time. _[search_logs c8]_
- **e8** (single, contradicts h2, usable): query_metrics for orders db_query_p95 showed normal 0.024, now 0.029, no sustained departure, so orders is not suffering from its own database performance issue. _[query_metrics c10]_

## Open contradictions
- e4 against h1
- e5 against h1
- e6 against h1

## Proposed action
rollback **inventory** {'to_deploy': 'd-02f'} - status awaiting_approval, expires 07:47:39 UTC, needs role `approver`

## Summary
The earliest anomaly at 22:43:20 was in inventory, with db_query_p95 spiking to 1.81s and logs showing a slow UPDATE stock query. orders and gateway latency rose later as downstream effects. inventory's own resource metrics (CPU, memory, db pool) remained normal, and the only recent deploy was hours earlier, confirming a database performance issue in inventory as the root cause.

_Cost: 24859 tokens, 13 model calls, 10 tool calls, ₹0.3331, 7.7s_