# Preliminary investigation report: C2-sc-057-r2

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool around 16:01:35, causing cascading latency and errors that spread to gateway by 16:03:45.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool around 16:01:35, causing cascading latency and errors that spread to gateway by 16:03:45.
2. database_performance in orders (h2): A slow database query or lock in orders' postgres caused the connection pool to saturate and increased p95 latency.
3. config_change in orders (h3): A recent configuration change in orders (e.g., connection pool size or timeout) reduced the effective pool capacity and triggered the observed saturation.

## Evidence
- **e1** (logs, supports h1, verifier: SUPPORTS): orders service logs show 3x ERROR first 16:03:40 last 16:03:55: db pool timeout: all 20 connections busy, waited 30s _[search_logs c6]_
- **e2** (logs, contradicts h3, verifier: IRRELEVANT): orders service logs show 1x WARN first 16:02:00 last 16:02:00: config reload skipped: no changes _[search_logs c8]_
- **e3** (logs, contradicts h2, verifier: IRRELEVANT): No ALL+ log lines for orders matching 'slow query' were found _[search_logs c7]_
- **e4** (metrics, supports h1, usable): At 16:01:35 orders db_pool_in_use went up to 20.00 (normal 4.88), and at 16:03:40 orders error_rate went up to 0.051 (normal 0.002) and latency_p95 went up to 2.48 (normal 0.092), then at 16:03:45 gateway error_rate went up to 0.171 (normal 0.002) and latency_p95 went up to 2.24 (normal 0.106). _[scan_anomalies c10]_
- **e5** (metrics, supports h1, usable): orders db_pool_in_use maxed at 20.00 with min 3.09, confirming the pool saturated at the same time as the first anomaly at 16:01:35. _[query_metrics c11]_
- **e6** (metrics, contradicts h2, usable): orders db_query_p95 stayed near normal at 0.011-0.014s with no sustained departure, contradicting the idea that a slow query or lock caused the connection pool saturation. _[query_metrics c13]_
- **e7** (changes, supports h1, values not found in raw result: ['45']): The service graph shows orders depends on postgres and is called by gateway, so orders connection pool exhaustion could cascade to gateway by 16:03:45. _[get_alert c1]_
- **e8** (changes, supports h1, verifier: IRRELEVANT): The service graph shows orders calls payments, inventory, and notifications, and depends on postgres, confirming it owns a database connection pool that could be exhausted. _[get_service_graph c14]_
- **e9** (changes, contradicts h2, verifier: IRRELEVANT): The only orders release in the last 72 hours is d-69f at 2026-10-15 07:57:00, which is a logging change with no query or lock modifications. _[list_deploys c15]_
- **e10** (changes, contradicts h3, verifier: IRRELEVANT): The only gateway release in the last 72 hours is d-514 at 2026-10-15 10:57:00, which is a logging change with no config or pool size changes. _[list_deploys c16]_
- **e11** (changes, contradicts h2, verifier: IRRELEVANT): The commit diff for orders d-69f only changes app/logging.py (+14 -3) to add request id to logs, with no database query, connection pool, or configuration changes. _[get_commit_diff c17]_
- **e12** (changes, contradicts h3, verifier: IRRELEVANT): The commit diff for orders d-69f only changes app/logging.py (+14 -3) to add request id to logs, with no connection pool size or timeout configuration changes. _[get_commit_diff c17]_
- **e13** (metrics, supports h1, values not found in raw result: ['01', '35', '20.00']): At 16:01:35 orders db_pool_in_use rose to 20.00 from a normal of 4.88, confirming the pool saturated at that exact time. _[get_alert c1]_
- **e14** (metrics, supports h2, values not found in raw result: ['01', '35', '20.00']): The same 16:01:35 orders db_pool_in_use spike to 20.00 is consistent with a slow query or lock causing connection pool saturation. _[get_alert c1]_
- **e15** (metrics, contradicts h3, values not found in raw result: ['01', '35', '20.00']): The anomaly at 16:01:35 is a sudden pool in-use jump to 20.00, not a gradual change that would suggest a recent config change reduced effective capacity. _[get_alert c1]_

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 08:57:14 UTC, needs role `approver`

## Summary
The metrics show orders db_pool_in_use saturated at 20.00 starting at 16:01:35, which directly explains the orders p95 latency alert and the subsequent gateway latency spike via cascading errors. The only contradiction against h2 is explained by the fact that normal query times do not support a slow query root cause, leaving resource exhaustion as the only evidence-backed explanation.

_Cost: 44765 tokens, 39 model calls, 20 tool calls, ₹0.6155, 21.0s_