# Preliminary investigation report: C2-sc-057-r3

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool around 16:01:35, causing latency to spike and errors to rise, which then propagated to gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool around 16:01:35, causing latency to spike and errors to rise, which then propagated to gateway.
2. database_performance in orders (h2): A slow database query on the orders postgres instance caused the connection pool to saturate and orders latency to increase.
3. code_change in orders (h3): A recent code or config change in the orders service introduced a query or connection-handling bug that led to pool exhaustion and the observed latency and error spikes.

## Evidence
- **e1** (logs, supports h1, usable): The orders logs show 3x ERROR 'db pool timeout: all 20 connections busy, waited 30s' first at 16:03:40 last at 16:03:55, which directly indicates database connection pool exhaustion. _[search_logs c5]_
- **e2** (logs, contradicts h2, values not found in raw result: ['slow']): No slow query logs were found in orders (search for 'slow' returned no results), contradicting the claim that a slow database query caused the connection pool to saturate. _[search_logs c5]_
- **e3** (logs, supports h3, usable): The logs show a 'cache miss ratio above 20%' warning at 16:00:55 and a 'config reload skipped: no changes' warning at 16:02:00, but no direct evidence of a code or config change causing the pool exhaustion. _[search_logs c5]_
- **e4** (metrics, supports h1, usable): At 16:01:35 orders db_pool_in_use went up to 20.00 (normal 4.88), and at 16:03:40 orders error_rate went up to 0.051 (normal 0.002) and latency_p95 went up to 2.48 (normal 0.092), which then propagated to gateway at 16:03:45. _[scan_anomalies c9]_
- **e5** (metrics, supports h1, usable): orders db_pool_in_use departed from normal (up) at 16:01:35 with max 20.00 and min 3.09. _[query_metrics c11]_
- **e6** (metrics, contradicts h2, values not found in raw result: ['125']): orders latency_p95 departed from normal (up) at 16:03:40, which is 125 seconds after db_pool_in_use already spiked at 16:01:35, so the pool exhaustion preceded the latency spike and cannot be caused by a slow query that only started at 16:03:40. _[query_metrics c12]_
- **e7** (metrics, contradicts h2, values not found in raw result: ['125']): orders error_rate departed from normal (up) at 16:03:40, also 125 seconds after the pool spike, further indicating the pool exhaustion was not caused by a slow query that started at the same time as latency and errors. _[query_metrics c13]_
- **e8** (changes, contradicts h3, values not found in raw result: ['2026', '10', '15']): The only recent orders release d-69f (commit 69ebb728cb) at 2026-10-15 07:57:00 only modified app/logging.py to add request id to logs and did not touch database connection handling, query logic, or pool configuration. _[get_commit_diff c16]_
- **e9** (changes, contradicts h1, values not found in raw result: ['16', '01', '35']): list_deploys for orders in the last 24 hours returned no releases, so there is no recent deploy to explain a connection pool exhaustion at 16:01:35. _[list_deploys c18]_
- **e10** (changes, contradicts h1, values not found in raw result: ['24', '16', '01']): The only orders release in the last 72 hours is d-69f at 2026-10-15 07:57:00, which is more than 24 hours before the incident at 16:01:35. _[list_deploys c19]_
- **e11** (changes, contradicts h1, verifier: IRRELEVANT): The diff for commit 69ebb728cb only changes app/logging.py with +14 -3 lines adding request id to logs, with no changes to connection pool settings or connection handling code. _[get_commit_diff c20]_
- **e12** (metrics, supports h1, usable): At 16:01:35 orders db_pool_in_use went up from normal 4.88 to 20.00, and at 16:03:40 orders error_rate went up from normal 0.002 to 0.051 and latency_p95 went up from normal 0.092 to 2.48, then at 16:03:45 gateway error_rate went up from normal 0.002 to 0.171 and latency_p95 went up from normal 0.106 to 2.24. _[scan_anomalies c22]_
- **e13** (metrics, supports h1, verifier: IRRELEVANT): The service graph shows orders depends on postgres and is called by gateway, so pool exhaustion in orders would propagate to gateway as a symptom. _[get_service_graph c21]_

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 08:57:37 UTC, needs role `approver`

## Summary
The orders service directly exhausted its database connection pool at 16:01:35, as shown by db_pool_in_use reaching 20.00 and subsequent error and latency spikes, with gateway impact at 16:03:45 being a clear propagation symptom. The alternative hypotheses are contradicted by the timeline and lack of slow query or code change evidence.

_Cost: 49013 tokens, 37 model calls, 23 tool calls, ₹0.6856, 23.0s_