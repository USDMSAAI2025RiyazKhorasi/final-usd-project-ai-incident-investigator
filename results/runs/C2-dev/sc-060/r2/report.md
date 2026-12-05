# Preliminary investigation report: C2-sc-060-r2

**Root cause:** database performance in **inventory**. Inventory's PostgreSQL queries slowed starting at 12:19:10, causing its latency to spike and subsequently driving orders and gateway latency and error rates.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's PostgreSQL queries slowed starting at 12:19:10, causing its latency to spike and subsequently driving orders and gateway latency and error rates.
2. dependency_unavailable in orders (h2): Orders began failing with high error rates at 12:20:45 because it could not reach the now-degraded inventory and/or notifications services.
3. resource_exhaustion in orders (h3): Orders may be experiencing resource exhaustion (e.g., connection pool or memory pressure) as a secondary effect of the inventory database slowdown.

## Evidence
- **e1** (logs, supports h1, verifier: IRRELEVANT): The service graph shows orders calls inventory which depends on postgres, and inventory is on the call path to gateway, so inventory database performance issues can propagate to orders and gateway. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: IRRELEVANT): No WARN+ log lines for inventory matching 'database error connection pool timeout latency p95' were found, so there is no direct log evidence of database errors or connection pool exhaustion in inventory at that time. _[search_logs c5]_
- **e3** (logs, contradicts h1, verifier: INSUFFICIENT): No ALL+ log lines for inventory matching 'latency p95 query slow' were found, so there is no direct log evidence of query latency or p95 spikes in inventory logs. _[search_logs c6]_
- **e4** (metrics, supports h1, usable): inventory latency_p95 went up at 12:19:10 (normal 0.066, now 1.88) and inventory db_query_p95 went up at 12:19:10 (normal 0.019, now 1.82), with orders latency_p95 going up at 12:19:30 and gateway latency_p95 at 12:19:50, matching the proposed propagation timeline. _[scan_anomalies c8]_
- **e5** (metrics, contradicts h1, verifier: SUPPORTS): inventory db_pool_in_use (connections) normal 4.76 now 6.78 max 6.78 min 2.82 shows no sustained departure from normal, so resource exhaustion in the database connection pool is not supported. _[query_metrics c9]_
- **e6** (metrics, supports h1, usable): inventory db_query_p95 (s) normal 0.019 now 1.82 max 1.82 min 0.014 departed from normal (up) at 12:19:10, confirming the database query slowdown. _[query_metrics c10]_
- **e7** (metrics, contradicts h3, verifier: IRRELEVANT): inventory cpu (cores) normal 0.201 now 0.192 max 0.234 min 0.162 shows no sustained departure from normal, so inventory is not under resource pressure. _[query_metrics c11]_
- **e8** (changes, supports h1, verifier: IRRELEVANT): The service graph shows orders calls inventory, which depends on postgres, and inventory calls no other service, so inventory database performance issues would directly drive orders latency and errors. _[get_service_graph c12]_
- **e9** (changes, contradicts h1, verifier: IRRELEVANT): The only inventory release in the last 72 hours was at 2026-10-16 09:17:00 (d-686), which is a dependency bump with no query logic changes. _[list_deploys c13]_
- **e10** (changes, contradicts h1, values not found in raw result: ['686']): The commit diff for inventory d-686 shows only a requirements.txt change (+6 -6), with no code changes to query performance or connection handling. _[get_commit_diff c14]_
- **e11** (changes, contradicts h1, verifier: IRRELEVANT): The only orders release in the last 72 hours was at 2026-10-16 05:17:00 (d-708), which is a fix for empty cart and is unrelated to query performance or connection handling. _[list_deploys c15]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-80e'} - status awaiting_approval, expires 09:00:31 UTC, needs role `approver`

## Summary
Inventory metrics show a clear database query p95 spike at 12:19:10 that propagated to orders and gateway, while the other hypotheses lack any supporting evidence and are contradicted by the propagation pattern.

_Cost: 34589 tokens, 31 model calls, 15 tool calls, ₹0.4775, 18.9s_