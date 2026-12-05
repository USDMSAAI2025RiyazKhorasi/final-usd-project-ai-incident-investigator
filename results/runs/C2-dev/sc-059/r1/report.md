# Preliminary investigation report: C2-sc-059-r1

**Root cause:** database performance in **inventory**. Inventory's PostgreSQL queries slowed down at 05:01:25, which then caused orders to slow down and eventually error as it waited on inventory.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's PostgreSQL queries slowed down at 05:01:25, which then caused orders to slow down and eventually error as it waited on inventory.
2. resource_exhaustion in inventory (h2): Inventory ran out of a resource (e.g., database connections or memory) at 05:01:25, leading to slow query response and elevated latency.
3. dependency_unavailable in orders (h3): Orders began timing out and erroring at 05:02:45 because inventory became unresponsive or slow, and the error rate then propagated to gateway.

## Evidence
- **e1** (logs, supports h1, usable): Inventory logs show 17x WARN first 05:01:50 last 05:03:40 for slow query detected (543 ms): UPDATE stock SET reserved = reserved + $1, which started after 05:01:25 and supports database_performance in inventory. _[search_logs c5]_
- **e2** (logs, contradicts h2, verifier: SUPPORTS): Inventory logs show no connection pool exhaustion, out-of-memory events, or resource exhaustion patterns between 05:01:00 and 05:02:00, contradicting the resource_exhaustion claim. _[search_logs c5]_
- **e3** (logs, contradicts h3, verifier: SUPPORTS): The slow query in inventory started at 05:01:50, before orders began timing out at 05:02:45, and inventory is the upstream dependency rather than orders being the root cause, contradicting dependency_unavailable in orders. _[search_logs c5]_
- **e4** (metrics, supports h1, usable): inventory db_query_p95 departed from normal (up) at 05:01:25 with max 1.82s from normal 0.023s _[query_metrics c8]_
- **e5** (metrics, contradicts h2, verifier: SUPPORTS): inventory db_pool_in_use showed no sustained departure from normal (max 6.60, min 3.25, normal 4.99) _[query_metrics c7]_
- **e6** (metrics, contradicts h2, verifier: IRRELEVANT): orders db_pool_in_use showed no sustained departure from normal (max 6.81, min 2.64, normal 4.29) _[query_metrics c9]_
- **e7** (metrics, contradicts h3, verifier: IRRELEVANT): orders db_query_p95 showed no sustained departure from normal (max 0.025, min 0.018, normal 0.022) _[query_metrics c10]_
- **e8** (changes, supports h1, values not found in raw result: ['05', '01', '25']): The service graph shows orders calls inventory, which depends on postgres, so inventory database slowness at 05:01:25 can propagate to orders and then gateway. _[get_service_graph c11]_
- **e9** (changes, supports h1, values not found in raw result: ['05', '01', '25']): Inventory had one release d-d85 at 2026-10-16 04:00:00, which is before the 05:01:25 incident time. _[list_deploys c12]_
- **e10** (changes, supports h1, verifier: IRRELEVANT): The inventory release d-d85 commit 32a9db1b3e only changed requirements.txt with a dependency bump, which is a code change that could affect resource usage or database performance. _[get_commit_diff c13]_
- **e11** (changes, supports h1, values not found in raw result: ['05', '01', '25']): Orders had one release d-6d2 at 2026-10-16 03:00:00, which is before the 05:01:25 incident time and could be a contributing code change. _[list_deploys c14]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-a27'} - status awaiting_approval, expires 08:59:10 UTC, needs role `approver`

## Summary
Inventory's database queries demonstrably slowed at 05:01:25 with a 543 ms slow query and elevated p95 latency, which directly propagated to orders and caused the observed high latency alert. The other hypotheses are contradicted by evidence showing no resource exhaustion in inventory and no orders-side dependency failure, as the upstream inventory slowness preceded the orders impact.

_Cost: 39847 tokens, 30 model calls, 14 tool calls, ₹0.5536, 23.5s_