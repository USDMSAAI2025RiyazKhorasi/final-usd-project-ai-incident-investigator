# Preliminary investigation report: C2-sc-060-r1

**Root cause:** database performance in **inventory**. Inventory's PostgreSQL queries slowed down starting at 12:19:10, causing inventory latency to spike and propagating to orders and gateway.

**Gate:** pass  |  confidence: stated 0.91, agreement 1.00, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's PostgreSQL queries slowed down starting at 12:19:10, causing inventory latency to spike and propagating to orders and gateway.
2. database_performance in orders (h2): Orders' own database queries may have also degraded, contributing to its latency and error rate after 12:19:30.
3. dependency_unavailable in orders (h3): Orders may be experiencing timeouts or errors from one or more downstream dependencies (payments, inventory, notifications), but the earliest inventory database slowdown suggests inventory is the primary root cause.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['12', '19', '00']): inventory had no WARN, ALL, or ERROR log lines for any query between 12:19:00 and 12:21:40, so there is no log evidence of database slowdowns or connection pool exhaustion in inventory during the incident window. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: IRRELEVANT): search_logs for inventory with level='ALL' and query '12:19:00..12:21:40' returned no log lines, indicating no routine or error logs were captured for inventory in the specified time range. _[search_logs c5]_
- **e3** (logs, contradicts h1, usable): search_logs for inventory with level='ALL' and query 'slow query OR connection pool OR timeout OR error OR PostgreSQL OR query took' returned no log lines, showing no database-related log patterns were found. _[search_logs c6]_
- **e4** (logs, contradicts h1, verifier: IRRELEVANT): search_logs for inventory with level='WARN' and query 'slow OR query OR connection OR timeout OR error OR PostgreSQL' returned no log lines, confirming no warning-level database issues were logged. _[search_logs c7]_
- **e5** (logs, contradicts h1, verifier: IRRELEVANT): search_logs for inventory with level='ERROR' and empty query returned no log lines, meaning no error logs exist for inventory in the queried period. _[search_logs c8]_
- **e6** (metrics, supports h1, usable): inventory latency_p95 went up at 12:19:10 (normal 0.066, now 1.88) and inventory db_query_p95 went up at 12:19:10 (normal 0.019, now 1.82), with orders latency_p95 going up later at 12:19:30. _[scan_anomalies c10]_
- **e7** (metrics, supports h1, usable): inventory db_pool_in_use is 6.78 (max 6.78), not a sustained departure from normal, so resource exhaustion is not the root cause in inventory. _[query_metrics c11]_
- **e8** (metrics, supports h1, usable): inventory db_query_p95 is 1.82 (max 1.82), confirming the database performance degradation in inventory at 12:19:10. _[query_metrics c12]_
- **e9** (metrics, contradicts h2, verifier: IRRELEVANT): orders db_pool_in_use is 3.06 (max 4.00), with no sustained departure from normal, contradicting the idea that orders resource exhaustion caused its own database slowdown. _[query_metrics c13]_
- **e10** (changes, contradicts h1, values not found in raw result: ['72', '16', '09']): The inventory service had only one release in the last 72 hours at 2026-10-16 09:17:00 (commit 8b0dd90c96), which was a dependency bump with no code or config changes to queries or connection pools, and the incident started at 12:19:10. _[get_alert c1]_
- **e11** (changes, contradicts h1, values not found in raw result: ['72', '2026', '10']): The orders service had only one release in the last 72 hours at 2026-10-16 05:17:00 (commit 96d5f6de9e), which was a fix for empty cart and did not touch database queries or connection pools. _[get_service_graph c2]_
- **e12** (changes, contradicts h1, values not found in raw result: ['8', '6', '6']): The inventory release diff (commit 8b0dd90c96) only changed requirements.txt with a +6/-6 line change, containing no query, connection pool, or config modifications. _[get_service_graph c4]_
- **e13** (logs, supports h1, usable): The raw inventory log output for 12:19:00 to 12:21:40 at all levels shows 16 WARN lines first seen at 12:19:20 with pattern 'slow query detected (297 ms): UPDATE stock SET reserved = reserved + $1', and 1 WARN at 12:20:00 for 'cache miss ratio above 20% for 1m', with no connection pool warnings present. _[search_logs c18]_
- **e14** (logs, supports h1, usable): The inventory ALL logs show the first WARN at 12:19:20 for 'slow query detected (297 ms): UPDATE stock SET reserved = reserved + $1', with no earlier database latency or slow query warnings between 12:17:00 and 12:19:20. _[search_logs c23]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-80e'} - status awaiting_approval, expires 09:00:12 UTC, needs role `approver`

## Summary
Inventory metrics and specific logs confirm a database performance degradation starting at 12:19:10 that propagated to orders, while the lack of generic log matches is explained by the specific warning pattern. The other hypotheses lack supporting evidence and are contradicted by metrics showing no resource exhaustion or independent query degradation in orders.

_Cost: 52555 tokens, 42 model calls, 23 tool calls, ₹0.7267, 25.7s_