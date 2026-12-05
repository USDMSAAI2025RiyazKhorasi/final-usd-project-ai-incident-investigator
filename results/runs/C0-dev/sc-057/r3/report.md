# Preliminary investigation report: C0-sc-057-r3

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool of 20, causing p95 latency to spike and downstream gateway errors.

**Gate:** pass  |  confidence: stated 0.75, agreement n/a, evidence margin 3.00, calibrated 0.78

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool of 20, causing p95 latency to spike and downstream gateway errors.
2. dependency_unavailable in orders (h2): Connection reset by peer warnings on the database just before the pool exhaustion could indicate a transient database or network issue that led to connection mishandling.
3. code_change in orders (h3): The only recent orders release added request IDs to logs, which could have introduced a connection leak if the logging change opened database connections without proper cleanup.

## Evidence
- **e1** (single, supports h1, usable): orders db_pool_in_use departed from normal (up to 20.00 from 4.88) at 16:01:35, well before the alert at 16:03:28. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): orders db_query_p95 remained normal (0.012 from 0.011), indicating queries were fast and the pool was full due to held or leaked connections rather than slow queries. _[query_metrics c10]_
- **e3** (single, supports h1, usable): orders request_rate remained normal (38.90 from 36.86), ruling out a traffic surge as the cause of pool exhaustion. _[query_metrics c16]_
- **e4** (single, supports h1, usable): orders logs show 3x ERROR 'db pool timeout: all 20 connections busy, waited 30s' first seen at 16:03:40. _[search_logs c14]_
- **e5** (single, supports h2, usable): orders logs show 2x WARN 'connection reset by peer while reading response (recovered)' from 15:57:30 to 16:00:05, just before the pool began climbing. _[search_logs c19]_
- **e6** (single, contradicts h3, usable): The only recent orders release d-69f (commit 69ebb728cb) only changed app/logging.py to add request IDs, which is unlikely to cause a connection pool leak. _[list_deploys c5]_

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 07:47:31 UTC, needs role `approver`

## Summary
The orders service experienced a database connection pool exhaustion, with db_pool_in_use climbing to the maximum of 20 at 16:01:35 and causing p95 latency to exceed 1s by 16:03:28. Query latency and request rate remained normal, pointing to held or leaked connections rather than a traffic surge or slow queries. A transient 'connection reset by peer' warning just before the incident may have contributed to connection mishandling, but the primary root cause is resource exhaustion of the connection pool.

_Cost: 113909 tokens, 27 model calls, 24 tool calls, ₹1.4516, 23.7s_