# Preliminary investigation report: C0-sc-059-r2

**Root cause:** database performance in **inventory**. Inventory's db_query_p95 spiked to 1.82s at 05:01:25 due to a slow UPDATE stock query, causing orders latency to rise as a downstream symptom.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 5.00, calibrated 0.85

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's db_query_p95 spiked to 1.82s at 05:01:25 due to a slow UPDATE stock query, causing orders latency to rise as a downstream symptom.
2. code_change in inventory (h2): The 04:00:00 inventory release d-d85 (dependency bump in requirements.txt) may have introduced a driver or library change that caused the slow query.
3. resource_exhaustion in orders (h3): Orders could be suffering from resource exhaustion, but its metrics show normal CPU/memory and the latency spike followed inventory's anomaly.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed inventory latency_p95 and db_query_p95 went up at 05:01:25, before orders latency_p95 at 05:01:35. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): query_metrics for inventory db_query_p95 confirmed normal 0.023s now 1.82s, departed at 05:01:25. _[query_metrics c3]_
- **e3** (single, supports h1, usable): search_logs for inventory showed 17x WARN slow query detected (543 ms): UPDATE stock SET reserved = reserved + $1 from 05:01:50 to 05:03:40. _[search_logs c4]_
- **e4** (single, supports h1, usable): query_metrics for orders latency_p95 showed normal 0.087s now 1.72s, departed at 05:01:35, after inventory's 05:01:25 departure. _[query_metrics c8]_
- **e5** (single, supports h1, usable): get_service_graph showed orders calls inventory, so orders latency is a downstream symptom of inventory's slowness. _[get_service_graph c1]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-a27'} - status awaiting_approval, expires 07:48:17 UTC, needs role `approver`

## Summary
The HighLatency alert on orders is a downstream symptom. The root cause is inventory, whose database query p95 latency spiked to 1.82s at 05:01:25 due to a slow UPDATE on the stock table. This preceded the orders latency increase at 05:01:35. The inventory release d-d85 at 04:00:00 is a possible trigger but the direct cause category is database_performance.

_Cost: 40244 tokens, 16 model calls, 13 tool calls, ₹0.5228, 11.4s_