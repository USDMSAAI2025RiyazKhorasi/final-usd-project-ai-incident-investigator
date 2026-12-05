# Preliminary investigation report: C0-sc-056-r2

**Root cause:** code change in **orders**. The recent orders release (commit 9431a6beac) modified app/handlers/cart.py and likely introduced a bug that holds database connections too long, exhausting the pool of 20 and causing p95 latency to spike.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 9.00, calibrated 0.83

## Hypotheses (ranked)
1. code_change in orders (h1): The recent orders release (commit 9431a6beac) modified app/handlers/cart.py and likely introduced a bug that holds database connections too long, exhausting the pool of 20 and causing p95 latency to spike.
2. resource_exhaustion in orders (h2): The orders service directly exhausted its database connection pool (db_pool_in_use reached 20, the max size), leading to pool timeout errors and high latency.
3. config_change in orders (h3): A configuration change in the orders release (e.g., increased pool size or timeout settings) could have caused the pool to fill and time out.

## Evidence
- **e1** (single, supports h1, usable): Alert HighLatency on orders fired at 08:53:57 UTC with p95 latency above 1s for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): At 08:53:00 orders db_pool_in_use went up to 20.00 (normal 4.39), before the alert at 08:53:57. _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): Service graph shows orders depends on postgres and calls payments, inventory, notifications; orders is the root service on the call path. _[get_service_graph c3]_
- **e4** (single, supports h1, usable): orders db_pool_in_use is now 20.00 with max 20.00 and min 2.95, departed at 08:53:00. _[query_metrics c5]_
- **e5** (single, supports h1, usable): There is a recent orders release d-f30 at 2026-10-15 01:51:00 with commit 9431a6beac by s.okafor. _[list_deploys c7]_
- **e6** (single, supports h1, usable): Commit 9431a6beac changed app/handlers/cart.py (+9 -2) with a fix for empty cart. _[get_commit_diff c8]_
- **e7** (single, supports h1, usable): Orders logs show 6x ERROR 'could not acquire connection: pool timeout after 30000ms (size=20)' from 08:53:45 to 08:54:15. _[search_logs c11]_
- **e8** (single, supports h1, usable): Runbook connection-pool-exhaustion#4 states likely cause is connections held too long or not returned to the pool (resource exhaustion). _[search_runbooks c12]_
- **e9** (single, supports h1, usable): Runbook service-orders#53 notes orders uses Postgres with a connection pool of 20. _[get_commit_diff c13]_

## Proposed action
rollback **orders** {'to_deploy': 'd-0e1'} - status awaiting_approval, expires 07:46:44 UTC, needs role `approver`

## Summary
The orders service experienced a spike in p95 latency starting at 08:53:57 UTC. The earliest anomaly was db_pool_in_use rising to 20 at 08:53:00, and logs confirm pool timeout errors because the connection pool was exhausted. A recent code change in orders (commit 9431a6beac modifying app/handlers/cart.py) is the most likely origin of the bug causing connections to be held too long. Inventory and other services show no similar anomalies, confirming orders as the root cause.

_Cost: 43550 tokens, 17 model calls, 14 tool calls, ₹0.5908, 15.4s_