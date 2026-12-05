# Preliminary investigation report: C0-sc-059-r1

**Root cause:** database performance in **inventory**. Inventory's database queries became slow starting at 05:01:25, with db_query_p95 rising from 0.023s to 1.82s and logs showing slow UPDATE stock queries.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 3.00, calibrated 0.83

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's database queries became slow starting at 05:01:25, with db_query_p95 rising from 0.023s to 1.82s and logs showing slow UPDATE stock queries.
2. dependency_unavailable in orders (h2): Orders could be slow due to inventory being unavailable, but this is a downstream effect of the inventory database issue.
3. dependency_unavailable in gateway (h3): Gateway shows latency and error rate increases after orders, but it is only affected by the upstream orders and inventory problems.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed inventory latency_p95 and db_query_p95 went up at 05:01:25, before orders at 05:01:35 and gateway at 05:02:00. _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): get_service_graph confirmed orders calls inventory, making inventory upstream of the alerting service. _[get_service_graph c2]_
- **e3** (single, supports h1, usable): query_metrics for inventory db_query_p95 showed normal 0.023, now 1.82, departed at 05:01:25. _[query_metrics c4]_
- **e4** (single, supports h1, usable): search_logs for inventory with query 'slow' found 17x WARN 'slow query detected (543 ms): UPDATE stock SET reserved = reserved + $1' from 05:01:50 to 05:03:40. _[search_logs c8]_
- **e5** (single, contradicts h1, usable): list_deploys showed only a dependency bump commit at 04:00:00, which is unlikely to cause the database performance issue. _[list_deploys c5]_

## Open contradictions
- e5 against h1

## Proposed action
rollback **inventory** {'to_deploy': 'd-a27'} - status awaiting_approval, expires 07:48:06 UTC, needs role `approver`

## Summary
The root cause is inventory, whose database query performance degraded starting at 05:01:25 (db_query_p95 from 0.023s to 1.82s). This is evidenced by the earliest anomaly in the timeline and log entries showing slow UPDATE stock queries. The orders and gateway latency/error rate increases are downstream symptoms. A recent deploy was only a dependency bump and does not explain the issue.

_Cost: 21225 tokens, 11 model calls, 9 tool calls, ₹0.2879, 8.8s_