# Preliminary investigation report: C0-sc-060-r1

**Root cause:** database performance in **inventory**. Inventory's database queries became slow starting at 12:19:10, causing orders latency to spike as a downstream symptom.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 4.00, calibrated 0.84

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's database queries became slow starting at 12:19:10, causing orders latency to spike as a downstream symptom.
2. code_change in orders (h2): The orders release d-708 at 05:17:00 could have introduced a bug causing high latency, but the anomaly started in inventory before orders.
3. resource_exhaustion in inventory (h3): Inventory could be out of memory or CPU causing slow queries, but db_pool_in_use and no CPU/memory anomalies were observed.

## Evidence
- **e1** (single, supports h1, usable): inventory latency_p95 and db_query_p95 went up at 12:19:10, before orders latency_p95 at 12:19:30 and gateway at 12:19:50. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): inventory db_query_p95 is 1.82s (normal 0.019) with departure at 12:19:10. _[query_metrics c5]_
- **e3** (single, supports h1, usable): inventory db_pool_in_use is 6.78 (normal 4.76) with no sustained departure, ruling out connection pool exhaustion. _[query_metrics c6]_
- **e4** (single, supports h1, usable): inventory logs show slow query warnings starting at 12:19:20 for UPDATE stock taking 297ms. _[search_logs c7]_
- **e5** (single, contradicts h2, usable): orders calls inventory, so orders latency is a downstream symptom of inventory's database slowdown, not a root cause. _[get_service_graph c1]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-80e'} - status awaiting_approval, expires 07:48:32 UTC, needs role `approver`

## Summary
The earliest anomaly is inventory at 12:19:10 with db_query_p95 rising to 1.82s and slow query logs for an UPDATE stock statement. This caused orders latency to spike at 12:19:30 as a downstream effect. The orders and gateway alerts are symptoms. The root cause is inventory's database performance degradation.

_Cost: 17854 tokens, 10 model calls, 8 tool calls, ₹0.2367, 5.9s_