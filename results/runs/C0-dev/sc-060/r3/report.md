# Preliminary investigation report: C0-sc-060-r3

**Root cause:** database performance in **inventory**. Inventory's database queries became slow starting at 12:19:10, with db_query_p95 spiking to 1.82s and slow query warnings for an UPDATE stock statement appearing at 12:19:20.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 5.00, calibrated 0.86

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's database queries became slow starting at 12:19:10, with db_query_p95 spiking to 1.82s and slow query warnings for an UPDATE stock statement appearing at 12:19:20.
2. database_performance in orders (h2): Orders latency spiked at 12:19:30 due to calling the slow inventory service, but this is a downstream symptom rather than the root cause.
3. code_change in inventory (h3): The only recent deploy was a dependency bump on 2026-10-16, but the commit diff shows no functional changes, making this unlikely.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed inventory latency_p95 and db_query_p95 went up at 12:19:10, the earliest departure, before orders at 12:19:30 and gateway at 12:19:50. _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): query_metrics for inventory db_query_p95 reported normal 0.019, now 1.82, max 1.82, min 0.014, departed at 12:19:10. _[query_metrics c3]_
- **e3** (single, supports h1, usable): query_metrics for inventory db_pool_in_use reported normal 4.76, now 6.78, max 6.78, min 2.82 with no sustained departure, ruling out connection pool exhaustion. _[query_metrics c4]_
- **e4** (single, supports h1, usable): search_logs for inventory at level ALL found 16x WARN first 12:19:20 last 12:21:35: slow query detected (297 ms): UPDATE stock SET reserved = reserved + $1. _[search_logs c10]_
- **e5** (single, supports h1, usable): get_service_graph showed orders calls inventory, confirming orders latency spike at 12:19:30 is downstream of inventory's earlier anomaly. _[get_service_graph c2]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-80e'} - status awaiting_approval, expires 07:48:49 UTC, needs role `approver`

## Summary
The earliest anomaly is in inventory at 12:19:10 where db_query_p95 rose to 1.82s and latency_p95 rose to 1.88s. Orders, which calls inventory, saw its latency_p95 spike 20 seconds later at 12:19:30. Inventory logs confirm slow query warnings for an UPDATE stock statement starting at 12:19:20. The db_pool_in_use was not exhausted, and dependency_up remained 1.00, so the root cause is database_performance in inventory.

_Cost: 27003 tokens, 13 model calls, 11 tool calls, ₹0.3591, 7.8s_