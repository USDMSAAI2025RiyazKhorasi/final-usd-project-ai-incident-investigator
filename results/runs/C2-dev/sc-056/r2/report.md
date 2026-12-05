# Preliminary investigation report: C2-sc-056-r2

**Root cause:** resource exhaustion in **orders**. orders exhausted its database connection pool, causing its own latency and error rate to spike and subsequently propagating to gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders exhausted its database connection pool, causing its own latency and error rate to spike and subsequently propagating to gateway.
2. database_performance in orders (h2): orders' postgres queries slowed down, which filled the db_pool and led to the observed latency and error rate increases.
3. code_change in orders (h3): a recent code or release change in orders introduced a query or connection leak that caused the db_pool to exhaust.

## Evidence
- **e1** (logs, supports h1, verifier: SUPPORTS): orders logs show 6x ERROR 'could not acquire connection: pool timeout after 30000ms (size=20)' first 08:53:45 last 08:54:15, directly indicating database connection pool exhaustion at the incident time. _[search_logs c6]_
- **e2** (logs, supports h2, verifier: SUPPORTS): The same pool timeout errors in c6 are consistent with database_performance causing the pool to fill, though no slow query logs were found in c8 to confirm this. _[search_logs c6]_
- **e3** (logs, contradicts h3, values not found in raw result: ['leak', 'release']): No log lines matching 'leak' or 'release' were found in c8, providing no evidence of a code or configuration change causing a connection leak. _[search_logs c6]_
- **e4** (metrics, supports h1, usable): At 08:53:00 orders db_pool_in_use went up to 20.00 (normal 4.39), and at 08:53:45 gateway error_rate went up to 0.310 (normal 0.002) and latency_p95 to 3.59 (normal 0.112), with orders error_rate rising to 0.131 (normal 0.002) and latency_p95 to 3.98 (normal 0.081). _[scan_anomalies c9]_
- **e5** (metrics, contradicts h2, usable): orders db_query_p95 never departed from normal (max 0.028 vs normal 0.024), so slow queries in orders did not cause the pool exhaustion. _[query_metrics c11]_
- **e6** (metrics, contradicts h2, verifier: IRRELEVANT): payments error_rate never departed from normal (max 0.004 vs normal 0.002), so downstream slowness in payments did not cause the pool exhaustion. _[query_metrics c13]_
- **e7** (changes, supports h1, verifier: IRRELEVANT): orders had 1 release in the last 72 hours: d-f30 at 2026-10-15 01:51:00 (commit 9431a6beac, by s.okafor): fix: handle empty cart _[list_deploys c15]_
- **e8** (changes, supports h2, verifier: IRRELEVANT): orders had 1 release in the last 72 hours: d-f30 at 2026-10-15 01:51:00 (commit 9431a6beac, by s.okafor): fix: handle empty cart _[list_deploys c15]_
- **e9** (changes, supports h3, usable): orders had 1 release in the last 72 hours: d-f30 at 2026-10-15 01:51:00 (commit 9431a6beac, by s.okafor): fix: handle empty cart _[list_deploys c15]_
- **e10** (changes, supports h1, verifier: IRRELEVANT): gateway had 1 release in the last 72 hours: d-9b6 at 2026-10-15 06:51:00 (commit 7bab4adc8f, by m.chen): chore: bump dependencies _[list_deploys c17]_
- **e11** (changes, supports h2, verifier: IRRELEVANT): gateway had 1 release in the last 72 hours: d-9b6 at 2026-10-15 06:51:00 (commit 7bab4adc8f, by m.chen): chore: bump dependencies _[list_deploys c17]_
- **e12** (changes, supports h3, verifier: IRRELEVANT): gateway had 1 release in the last 72 hours: d-9b6 at 2026-10-15 06:51:00 (commit 7bab4adc8f, by m.chen): chore: bump dependencies _[list_deploys c17]_
- **e13** (metrics, supports h1, usable): At 08:53:00 orders db_pool_in_use went up to 20.00 (normal 4.39), and at 08:53:45 gateway error_rate went up to 0.310 (normal 0.002) and latency_p95 to 3.59 (normal 0.112), while orders error_rate went up to 0.131 (normal 0.002) and latency_p95 to 3.98 (normal 0.081). _[scan_anomalies c19]_
- **e14** (metrics, supports h1, usable): orders db_pool_in_use reached max 20.00 with min 2.95, confirming the pool was fully saturated (20 connections in use) at 08:53:00 before the 08:53:45 timeout. _[query_metrics c20]_
- **e15** (metrics, supports h2, usable): The db_pool_in_use spike to 20.00 at 08:53:00 is consistent with slow queries filling the pool, as described in h2. _[scan_anomalies c19]_
- **e16** (metrics, contradicts h3, verifier: SUPPORTS): No evidence of a code or release change is present in the anomaly data; the db_pool_in_use spike is a resource saturation event, not a direct code change signal. _[scan_anomalies c19]_

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 08:55:49 UTC, needs role `approver`

## Summary
The metrics show the db_pool_in_use hit its hard limit of 20 at 08:53:00 before the gateway and orders latency spikes at 08:53:45, and the verified contradiction e5 rules out slow queries as the cause of the pool fill. This directly supports h1 as a resource exhaustion event in orders, while h2 and h3 lack sufficient evidence to explain the observed saturation.

_Cost: 54620 tokens, 41 model calls, 20 tool calls, ₹0.7786, 26.3s_