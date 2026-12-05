# Preliminary investigation report: C0-sc-056-r1

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool (20/20 connections in use) due to a code change that likely introduced a connection leak, causing pool timeout errors and high latency.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 2.00, calibrated 0.78

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool (20/20 connections in use) due to a code change that likely introduced a connection leak, causing pool timeout errors and high latency.
2. code_change in orders (h2): The recent commit 9431a6beac in orders (app/handlers/cart.py) may have introduced a connection handling bug leading to pool exhaustion.
3. dependency_unavailable in orders (h3): The postgres database could be slow or unavailable, but db_query_p95 is normal and inventory (also using postgres) is unaffected.

## Evidence
- **e1** (single, supports h1, usable): At 08:53:00 orders db_pool_in_use went up to 20.00 (normal 4.39), before gateway and orders error_rate and latency_p95 spikes at 08:53:45. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): orders db_pool_in_use is at max 20.00 with min 2.95, confirming the pool is fully exhausted. _[query_metrics c5]_
- **e3** (single, supports h1, usable): orders logs show 6x ERROR 'could not acquire connection: pool timeout after 30000ms (size=20)' from 08:53:45 to 08:54:15. _[search_logs c6]_
- **e4** (single, contradicts h1, usable): orders db_query_p95 is normal at 0.020s (normal 0.024), ruling out database performance as the cause. _[query_metrics c11]_
- **e5** (single, contradicts h1, usable): orders memory is normal at 198MB (normal 196), ruling out general memory exhaustion. _[query_metrics c13]_
- **e6** (single, supports h1, usable): The only recent orders release in 72 hours is d-f30 at 2026-10-15 01:51:00 (commit 9431a6beac), which is the only code change that could explain the new behavior. _[list_deploys c10]_

## Open contradictions
- e4 against h1
- e5 against h1

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 07:46:29 UTC, needs role `approver`

## Summary
The orders service is the root cause. Its database connection pool (size 20) is fully exhausted (20/20 in use) starting at 08:53:00, well before the gateway and orders latency alerts at 08:53:45. Logs show pool timeout errors. db_query_p95 and memory are normal, and inventory (which also uses postgres) is unaffected. The only recent change to orders is a code change in commit 9431a6beac (app/handlers/cart.py), which likely introduced a connection leak causing resource exhaustion.

_Cost: 41828 tokens, 17 model calls, 14 tool calls, ₹0.5436, 9.9s_