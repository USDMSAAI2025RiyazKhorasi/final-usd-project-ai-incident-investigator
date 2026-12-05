# Preliminary investigation report: C2-sc-051-r2

**Root cause:** resource exhaustion in **orders**. The orders service is experiencing a memory leak or memory pressure that began at 21:35:05 UTC, causing its memory to rise from 173 to 502 and its p95 latency to double by 21:37:45.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service is experiencing a memory leak or memory pressure that began at 21:35:05 UTC, causing its memory to rise from 173 to 502 and its p95 latency to double by 21:37:45.
2. code_change in orders (h2): A code change in a recent release introduced a memory leak or inefficient data structure in the orders service, which started at 21:35:05 UTC.
3. database_performance in orders (h3): Orders' database queries to postgres became slow starting at 21:35:05 UTC, causing request backpressure that increased memory and latency in the orders service.

## Evidence
- **e1** (logs, supports h1, values not found in raw result: ['gc pause 847ms heap_used=402MB', '7', '21']): The orders service log shows 7x WARN with 'gc pause 847ms heap_used=402MB' from 21:37:30 to 21:38:50, which aligns with the reported memory rise from 173 to 502 and p95 latency doubling by 21:37:45. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: INSUFFICIENT): search_logs for 'memory OR OOM OR out of memory OR allocation' returned no ALL+ log lines for orders, so there are no explicit memory allocation errors or OOM events recorded. _[search_logs c5]_
- **e3** (logs, contradicts h3, values not found in raw result: ['21', '35', '05']): search_logs for 'slow query OR query slow OR database slow OR postgres slow' returned no WARN+ log lines for orders, so there is no log evidence of slow database queries starting at 21:35:05. _[search_logs c6]_
- **e4** (logs, contradicts h2, verifier: IRRELEVANT): search_logs for 'deploy OR release OR code OR version OR restart' returned no ALL+ log lines for orders, so there is no log evidence of a recent deployment or code change in the service at the incident time. _[search_logs c7]_
- **e5** (logs, supports h1, verifier: SUPPORTS): The general orders log search returned 80 lines including 7x WARN for 'gc pause 847ms heap_used=402MB' between 21:37:30 and 21:38:50, consistent with memory pressure and latency increase. _[search_logs c8]_
- **e6** (metrics, supports h1, usable): orders memory departed from normal (up) at 21:35:05 with normal 173 and now 502 _[scan_anomalies c9]_
- **e7** (metrics, supports h1, usable): orders memory is 502 MB with max 502 and min 167, confirming the rise from 173 at 21:35:05 _[query_metrics c10]_
- **e8** (metrics, contradicts h1, verifier: IRRELEVANT): orders cpu is 0.232 with no sustained departure from normal, max 0.360 and min 0.206, so CPU is not exhausted _[query_metrics c11]_
- **e9** (metrics, supports h1, verifier: SUPPORTS): orders latency_p95 departed from normal (up) at 21:37:45 with normal 0.086 and now 0.182, max 0.219 and min 0.073 _[query_metrics c12]_
- **e10** (metrics, contradicts h3, usable): orders db_query_p95 is 0.018 with no sustained departure from normal, max 0.024 and min 0.015, so database query latency did not become slow at 21:35:05 _[query_metrics c13]_
- **e11** (changes, contradicts h1, values not found in raw result: ['5', '21', '35']): The only orders release in the last 72 hours was at 2026-10-13 16:33:00 UTC (d-b18), which is 5 hours and 2 minutes before the incident at 21:35:05 UTC and only added request id to logs. _[list_deploys c14]_
- **e12** (changes, contradicts h2, values not found in raw result: ['21', '35', '05']): The diff for commit 186c8fd14b in orders only changed app/logging.py with +14 -3 lines, a minor logging change that cannot explain a memory leak or increased memory starting at 21:35:05 UTC. _[get_commit_diff c15]_
- **e13** (changes, contradicts h1, verifier: IRRELEVANT): The service graph shows orders depends on postgres and calls payments, inventory, and notifications, but no external dependency or call path issue is indicated by the releases data. _[get_service_graph c16]_
- **e14** (changes, contradicts h1, values not found in raw result: ['21', '35', '05']): Other services had releases between 14:33:00 and 19:33:00 UTC, all before 21:35:05 UTC, and none are on the call path to explain a sudden memory rise in orders at 21:35:05 UTC. _[list_deploys c17]_
- **e15** (metrics, supports h1, usable): scan_anomalies shows orders memory went up at 21:35:05 from normal 173 to 502, and orders latency_p95 went up at 21:37:45 from normal 0.086 to 0.182. _[scan_anomalies c19]_
- **e16** (metrics, supports h1, usable): query_metrics for orders memory shows normal 173, now 502, max 502, min 167, departed at 21:35:05. _[query_metrics c20]_
- **e17** (logs, contradicts h1, values not found in raw result: ['21', '30', '21']): No ALL+ log lines for orders matching 'heap dump OR allocation rate OR out of memory OR OOM OR memory leak' were found between 21:30 and 21:40 UTC. _[search_logs c22]_
- **e18** (logs, contradicts h1, verifier: IRRELEVANT): No WARN+ log lines for orders matching 'memory OR heap OR oom OR slow query OR query timeout OR connection' were found. _[search_logs c23]_
- **e19** (logs, supports h3, verifier: IRRELEVANT): The service graph shows orders depends on postgres, so database_performance in orders is a plausible root cause that could cause backpressure and memory increase. _[get_service_graph c21]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 08:48:22 UTC, needs role `approver`

## Summary
The metrics show a clear memory departure at 21:35:05 and subsequent GC warnings and latency increase, directly supporting resource exhaustion in orders. No other hypothesis has usable evidence, and the database performance hypothesis is contradicted by flat db_query_p95 metrics.

_Cost: 51892 tokens, 43 model calls, 23 tool calls, ₹0.7211, 27.0s_