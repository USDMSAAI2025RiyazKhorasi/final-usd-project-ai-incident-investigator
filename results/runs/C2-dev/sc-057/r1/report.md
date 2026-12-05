# Preliminary investigation report: C2-sc-057-r1

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool around 16:01:35, causing subsequent latency and error spikes that propagated to gateway.

**Gate:** needs_review  |  confidence: stated 0.85, agreement 1.00, evidence margin 0.00, calibrated 0.58

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool around 16:01:35, causing subsequent latency and error spikes that propagated to gateway.
2. database_performance in orders (h2): A slow database query or lock in orders' postgres caused the connection pool to fill and orders latency to rise, cascading to gateway.
3. code_change in orders (h3): A recent code change in orders introduced a query or transaction pattern that saturated the postgres connection pool and increased latency.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['16', '01', '00']): get_service_graph showed orders depends on postgres and calls payments, inventory, and notifications, but no orders logs were found matching connection pool, db_pool, pool, timeout, latency, or error terms at any level between 16:01:00 and 16:04:00. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, usable): search_logs with level WARN and query 'connection pool OR db_pool OR pool OR timeout OR latency OR error' returned zero log lines for orders. _[search_logs c5]_
- **e3** (logs, contradicts h1, usable): search_logs with level ALL and query 'db_pool_in_use OR pool OR postgres OR query OR slow' returned zero log lines for orders. _[search_logs c6]_
- **e4** (logs, contradicts h1, verifier: INSUFFICIENT): search_logs with level ALL and query '16:01' returned zero log lines for orders, indicating no log entries were found in the requested time window. _[search_logs c7]_
- **e5** (logs, contradicts h2, values not found in raw result: ['16', '01', '00']): get_service_graph showed orders depends on postgres, but no slow query or lock logs were found in orders between 16:01:00 and 16:04:00 to support a database_performance root cause. _[get_service_graph c4]_
- **e6** (logs, contradicts h3, values not found in raw result: ['16', '01', '00']): get_service_graph showed orders depends on postgres, but no code change or query pattern logs were found in orders between 16:01:00 and 16:04:00 to support a code_change root cause. _[get_service_graph c4]_
- **e7** (metrics, supports h1, usable): At 16:01:35 orders db_pool_in_use went up to 20.00 (normal 4.88), and at 16:03:40 orders error_rate went up to 0.051 (normal 0.002) and latency_p95 went up to 2.48 (normal 0.092), with gateway following at 16:03:45. _[scan_anomalies c9]_
- **e8** (metrics, supports h1, usable): orders db_pool_in_use maxed at 20.00 with min 3.09, confirming the pool was fully saturated at 16:01:35. _[query_metrics c10]_
- **e9** (metrics, contradicts h2, usable): orders db_query_p95 was normal at 0.011 (now 0.012, max 0.014), so there is no evidence of a slow query or lock causing the pool fill. _[query_metrics c11]_
- **e10** (metrics, supports h1, verifier: IRRELEVANT): orders cpu was normal at 0.286 (now 0.298, max 0.336), ruling out CPU saturation and pointing to a connection pool leak or exhaustion rather than resource exhaustion from compute. _[query_metrics c12]_
- **e11** (changes, contradicts h1, values not found in raw result: ['69', '15', '07']): The only recent orders release d-69f at 2026-10-15 07:57:00 only changed app/logging.py to add request id to logs and did not touch database connection pool configuration or queries. _[get_alert c1]_
- **e12** (changes, contradicts h2, values not found in raw result: ['69', '2026', '10']): The only recent orders release d-69f at 2026-10-15 07:57:00 only changed app/logging.py to add request id to logs and did not introduce any slow query or lock in orders' postgres. _[get_service_graph c2]_
- **e13** (changes, contradicts h3, values not found in raw result: ['69', '07']): The only recent orders release d-69f at 2026-10-15 07:57:00 only changed app/logging.py to add request id to logs and did not introduce any new query or transaction pattern that could saturate the postgres connection pool. _[scan_anomalies c3]_
- **e14** (logs, contradicts h1, values not found in raw result: ['16', '01', '35']): The search for 'db_pool_in_use OR pool' in orders logs at level ALL returned no matching log lines, showing the pool saturation was not logged as a text event at 16:01:35. _[search_logs c17]_
- **e15** (logs, contradicts h1, values not found in raw result: ['01', '35']): The search for 'pool' at level WARN in orders found 3x ERROR lines first seen at 16:03:40 and last at 16:03:55 stating 'db pool timeout: all 20 connections busy, waited 30s', which is after the claimed 16:01:35 saturation time and is a symptom rather than the initial event. _[search_logs c19]_
- **e16** (changes, contradicts h1, verifier: IRRELEVANT): The commit diff for d-69f shows only a logging change in app/logging.py adding request id to logs with +14 -3 lines, which does not introduce a connection leak or increase pool demand. _[get_commit_diff c22]_
- **e17** (changes, contradicts h2, verifier: IRRELEVANT): The commit diff for d-69f shows only a logging change in app/logging.py adding request id to logs with +14 -3 lines, which does not explain a slow database query or lock in orders' postgres. _[get_commit_diff c22]_
- **e18** (changes, contradicts h3, verifier: IRRELEVANT): The commit diff for d-69f shows only a logging change in app/logging.py adding request id to logs with +14 -3 lines, which is not a code change that could saturate the postgres connection pool or increase latency. _[get_commit_diff c22]_
- **e19** (logs, contradicts h1, values not found in raw result: ['No ALL+ log lines for orders matching 16:01:35']): search_logs for orders at level ALL with query '16:01:35' returned 'No ALL+ log lines for orders matching 16:01:35'. _[search_logs c24]_
- **e20** (logs, contradicts h1, values not found in raw result: ['No ALL+ log lines for orders matching connection pool']): search_logs for orders at level ALL with query 'connection pool' returned 'No ALL+ log lines for orders matching connection pool'. _[search_logs c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
Metrics clearly show orders db_pool_in_use saturated at 16:01:35 followed by latency and error spikes, while the only recent code change was a harmless logging update that did not affect the pool. The lack of early log lines is consistent with a metric-first event that was not yet logged, and the later log lines are symptoms of the same pool exhaustion.

_Cost: 59532 tokens, 48 model calls, 25 tool calls, ₹0.8411, 37.5s_