# Preliminary investigation report: C0-sc-058-r2

**Root cause:** database performance in **inventory**. Inventory's database query latency spiked to 1.81s at 22:43:20 due to a slow UPDATE stock query, causing downstream orders and gateway latency to rise.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's database query latency spiked to 1.81s at 22:43:20 due to a slow UPDATE stock query, causing downstream orders and gateway latency to rise.
2. dependency_unavailable in orders (h2): Orders could be seen as slow because it calls inventory, but this is a symptom, not the root cause.
3. code_change in inventory (h3): The inventory release d-221 at 14:42:00 changed cart.py, but the anomaly started 8 hours later and the log points to a slow query, not the code change.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed inventory latency_p95 and db_query_p95 went up at 22:43:20, before orders at 22:43:25 and gateway at 22:43:35. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): query_metrics for inventory db_query_p95 showed normal 0.012, now 1.81, departed at 22:43:20. _[query_metrics c4]_
- **e3** (single, supports h1, usable): search_logs for inventory WARN with query 'slow' found 5x 'slow query detected (71 ms): UPDATE stock SET reserved = reserved + $1' from first 22:43:20 to last 22:45:10. _[search_logs c10]_
- **e4** (single, supports h1, usable): get_service_graph shows orders calls inventory, so inventory slowness propagates to orders and then gateway. _[get_service_graph c3]_
- **e5** (single, contradicts h2, usable): query_metrics for orders latency_p95 showed 1.30 with departure at 22:43:25, but orders db_query_p95 was normal at 0.029, confirming orders is a downstream symptom. _[query_metrics c8]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-02f'} - status awaiting_approval, expires 07:47:49 UTC, needs role `approver`

## Summary
The root cause is inventory database performance degradation starting at 22:43:20, evidenced by db_query_p95 rising to 1.81s and slow query logs for an UPDATE stock statement. This caused orders latency to spike at 22:43:25 and gateway at 22:43:35, making them symptoms rather than root causes.

_Cost: 26662 tokens, 14 model calls, 11 tool calls, ₹0.3499, 9.7s_