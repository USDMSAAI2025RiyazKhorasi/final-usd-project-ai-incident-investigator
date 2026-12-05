# Preliminary investigation report: C2-sc-042-r3

**Root cause:** dependency unavailable in **orders**. orders cannot reach one of its dependencies (postgres, or a downstream service like payments/inventory/notifications) due to a network or availability issue, causing cascading timeouts and 5xx errors up to gateway.

**Gate:** needs_review  |  confidence: stated 0.35, agreement 0.33, evidence margin 1.00, calibrated 0.46

## Hypotheses (ranked)
1. dependency_unavailable in orders (h3): orders cannot reach one of its dependencies (postgres, or a downstream service like payments/inventory/notifications) due to a network or availability issue, causing cascading timeouts and 5xx errors up to gateway.
2. code_change in payments (h4): payments experienced a latency and CPU spike at 06:15:15 before orders, suggesting a code or config change in payments (or its bank dependency) is the root cause, with orders and gateway anomalies being downstream effects.
3. resource_exhaustion in orders (h1): orders is experiencing resource exhaustion (likely database connection or CPU pressure from postgres) that is causing its downstream calls to payments, inventory, and notifications to slow and fail, which in turn causes gateway to return 5xx errors.

## Evidence
- **e1** (logs, supports h1, verifier: INSUFFICIENT): orders logs show 12x ERROR for 'payments: upstream timeout (5s)' between 06:16:55 and 06:18:35, and 27x ERROR for POST /orders/{id} 200 90ms between 06:13:00 and 06:18:25, indicating downstream payment timeouts and elevated latency in orders during the incident window. _[search_logs c6]_
- **e2** (logs, contradicts h2, values not found in raw result: ['slow query', 'connection pool', 'postgres']): No WARN+ log lines for orders mention 'slow query', 'connection pool', 'postgres', or 'query took', and the all-level search found only 1 WARN (deprecated header) and no slow-query warnings, contradicting a database_performance root cause in orders. _[search_logs c6]_
- **e3** (logs, supports h3, usable): The 12x ERROR 'payments: upstream timeout (5s)' in orders between 06:16:55 and 06:18:35 shows orders cannot reach its downstream dependency payments, supporting a dependency_unavailable issue in orders. _[search_logs c6]_
- **e4** (metrics, contradicts h1, values not found in raw result: ['0.336', '206']): The earliest anomaly at 06:15:15 was gateway latency_p95 and payments latency_p95, with orders latency_p95 not until 06:15:20, and c10/c11 show orders cpu and memory never departed from normal (cpu max 0.336, memory max 206). _[scan_anomalies c9]_
- **e5** (metrics, contradicts h1, verifier: SUPPORTS): orders db_pool_in_use never exceeded normal (max 5.12 vs normal 3.85, but no sustained departure), contradicting the claim of database connection exhaustion in orders. _[query_metrics c12]_
- **e6** (changes, contradicts h1, verifier: INSUFFICIENT): The service graph shows orders depends on postgres and calls payments, inventory, and notifications, but no resource exhaustion symptoms (memory, CPU, disk) were found in the graph or diffs. _[get_alert c1]_
- **e7** (changes, contradicts h2, verifier: IRRELEVANT): The only recent orders release is a dependency bump (commit e0dc797d04) with no query pattern or connection handling changes, and no evidence of slow postgres queries in the diff. _[get_alert c1]_
- **e8** (changes, contradicts h3, verifier: INSUFFICIENT): The only recent orders release is a dependency bump (commit e0dc797d04) with no network or availability changes, and the service graph shows orders depends on postgres and calls downstream services normally. _[get_alert c1]_
- **e9** (changes, contradicts h1, verifier: IRRELEVANT): The orders release d-74e at 2026-10-10 23:13:00 is only a requirements.txt dependency bump with no code or config changes affecting resource usage. _[list_deploys c14]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): Commit e0dc797d04 by dev.patel on orders changed only requirements.txt (+6 -6) with no connection handling or resource exhaustion code changes. _[get_commit_diff c15]_
- **e11** (changes, contradicts h1, verifier: IRRELEVANT): The payments release d-44c at 2026-10-10 22:13:00 is also only a dependency bump with no code or config changes that could cause cascading failures. _[list_deploys c16]_
- **e12** (changes, contradicts h2, verifier: IRRELEVANT): The payments release d-44c at 2026-10-10 22:13:00 is only a dependency bump with no database query changes. _[list_deploys c16]_
- **e13** (changes, contradicts h3, verifier: IRRELEVANT): The payments release d-44c at 2026-10-10 22:13:00 is only a dependency bump with no network or availability changes. _[list_deploys c16]_
- **e14** (metrics, contradicts h1, verifier: SUPPORTS): At 06:15:15, both gateway latency_p95 and payments latency_p95 went up before orders latency_p95 at 06:15:20, indicating payments slowed before orders and thus orders is not the root cause of the initial cascade. _[scan_anomalies c18]_
- **e15** (metrics, contradicts h2, verifier: INSUFFICIENT): At 06:15:15, payments latency_p95 went up before orders latency_p95 at 06:15:20, so orders database performance cannot explain the initial payments latency spike. _[scan_anomalies c18]_
- **e16** (metrics, contradicts h3, values not found in raw result: ['1.00']): At 06:15:15, payments latency_p95 went up before orders error_rate at 06:16:20, and orders dependency_up remained 1.00 (c19), so orders did not lose network reachability to its dependencies at the start of the incident. _[scan_anomalies c18]_
- **e17** (metrics, contradicts h1, verifier: IRRELEVANT): orders dependency_up stayed at 1.00 with no sustained departure from normal, contradicting the claim that orders experienced a network partition or dependency unavailability causing cascading timeouts. _[query_metrics c19]_
- **e18** (logs, supports h1, values not found in raw result: ['payments: upstream timeout (5s)', '12', '06']): 12x ERROR in orders from 06:16:55 to 06:18:35 for 'payments: upstream timeout (5s)' matches the pattern of resource exhaustion causing downstream timeouts. _[get_service_graph c2]_
- **e19** (logs, supports h2, values not found in raw result: ['payments: upstream timeout (5s)', '12', '06']): The same 12x 'payments: upstream timeout (5s)' errors in orders from 06:16:55 to 06:18:35 are consistent with slow database queries in orders causing downstream call delays. _[get_service_graph c2]_
- **e20** (logs, supports h3, values not found in raw result: ['payments: upstream timeout (5s)', '12', '06']): The 12x 'payments: upstream timeout (5s)' errors in orders from 06:16:55 to 06:18:35 suggest orders could not reach payments due to a network or availability issue. _[get_service_graph c2]_
- **e21** (logs, contradicts h4, values not found in raw result: ['payments: upstream timeout (5s)', '12', '06']): The 12x 'payments: upstream timeout (5s)' errors in orders from 06:16:55 to 06:18:35 occurred after 06:15:15 when payments had a latency and CPU spike, but no evidence was found that payments was unavailable during the orders timeout window. _[get_service_graph c2]_
- **e22** (metrics, supports h4, usable): At 06:15:15, payments latency_p95 went up to 4.66 (normal 0.136), and at 06:16:00 payments cpu went up to 0.824 (normal 0.227), which is the earliest latency spike before orders at 06:15:20. _[scan_anomalies c23]_
- **e23** (metrics, supports h4, verifier: CONTRADICTS): payments cpu departed from normal (up) at 06:16:00 with max 0.824 and min 0.183, indicating a resource exhaustion event in payments after the initial latency spike. _[query_metrics c24]_
- **e24** (logs, contradicts h4, values not found in raw result: ['ALL', '06', '15']): The search_logs call for payments with level='ALL' and no query filter returned no results, showing no errors, timeouts, or dependency failures in payments from 06:15:15 to 06:18:35 to support a code_change or dependency_unavailable root cause in payments. _[get_service_graph c2]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The earliest anomaly is payments latency at 06:15:15 before orders, so orders cannot be the root cause, and the 12x payment timeout errors in orders are a downstream symptom. We need to determine whether payments' initial spike was caused by a code or config change, or by its own resource exhaustion, before accepting any hypothesis.

_Cost: 77137 tokens, 59 model calls, 25 tool calls, ₹1.0699, 35.2s_