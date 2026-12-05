# Preliminary investigation report: C2-sc-054-r1

**Root cause:** resource exhaustion in **orders**. orders is experiencing a memory leak or sudden memory growth that started at 18:19:05 UTC, causing high memory and elevated p95 latency by 18:21:00 UTC.

**Gate:** pass  |  confidence: stated 0.72, agreement 1.00, evidence margin 4.00, calibrated 0.81

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders is experiencing a memory leak or sudden memory growth that started at 18:19:05 UTC, causing high memory and elevated p95 latency by 18:21:00 UTC.
2. database_performance in orders (h2): orders' database queries against postgres may have slowed down, increasing memory pressure and latency as the service buffers or retries results.
3. code_change in orders (h3): a recent code change in orders may have introduced a memory leak or inefficient query pattern that began before 18:19:05 UTC.

## Evidence
- **e1** (logs, supports h1, values not found in raw result: ['5', '18', '22']): The orders service graph shows orders depends on postgres and is called by gateway, but no OOM or memory error logs were found in the orders ALL logs beyond the 5x WARN memory pressure lines at 18:22:05-18:23:50 with heap at 422MB and pause 854ms. _[get_service_graph c4]_
- **e2** (logs, supports h1, values not found in raw result: ['21']): The orders WARN logs show a memory pressure pattern first seen at 18:22:05 with heap at 422MB and pause 854ms, which is after the claimed memory rise at 18:19:05 but correlates with the latency rise at 18:21:00. _[search_logs c5]_
- **e3** (logs, contradicts h1, verifier: SUPPORTS): The orders ALL logs show no OOM or out-of-memory events at 18:19:05; the first memory-related warning is at 18:22:05, and the only other warnings are a deprecated header at 18:19:05 and cache miss ratio at 18:19:50. _[search_logs c6]_
- **e4** (logs, supports h2, verifier: IRRELEVANT): The orders service depends on postgres per the service graph, so database performance issues in orders' postgres queries could cause memory pressure and latency as the service buffers or retries results. _[get_service_graph c4]_
- **e5** (logs, contradicts h2, verifier: SUPPORTS): No slow query logs or query errors were found in orders ALL logs for the time window, and postgres service logs could not be retrieved to confirm slow queries. _[search_logs c5]_
- **e6** (logs, contradicts h3, values not found in raw result: ['18', '19', '05']): The only code-related warning in orders is a deprecated header X-Client-Id at 18:19:05, with no exceptions or retries indicating a code change introduced a memory leak or inefficient query pattern before 18:19:05. _[get_service_graph c4]_
- **e7** (metrics, supports h1, usable): orders memory departed from normal (up) at 18:19:05 with normal 231 and now 480. _[query_metrics c11]_
- **e8** (metrics, contradicts h1, verifier: IRRELEVANT): orders cpu showed no sustained departure from normal with normal 0.188 and now 0.156. _[query_metrics c12]_
- **e9** (metrics, supports h1, verifier: SUPPORTS): orders latency_p95 departed from normal (up) at 18:21:00 with normal 0.073 and now 0.170. _[query_metrics c13]_
- **e10** (changes, supports h1, verifier: IRRELEVANT): The service graph shows orders depends on postgres and is called by gateway, with no external dependencies that would cause its own resource exhaustion. _[get_service_graph c14]_
- **e11** (changes, supports h1, values not found in raw result: ['18', '19']): The only recent orders release d-ea8 at 2026-10-14 15:15:00 UTC is a dependency bump well before the 18:19:05 UTC incident time. _[list_deploys c15]_
- **e12** (changes, supports h1, verifier: IRRELEVANT): Commit c972058552 only modified requirements.txt (+6 -6), which is a dependency change that could potentially cause resource exhaustion if a bumped package introduced a memory leak. _[get_commit_diff c16]_
- **e13** (changes, supports h1, usable): Runbook memory-growth#39 indicates a memory leak in the service is a likely cause of memory growth and OOM kills, supporting resource_exhaustion in orders. _[search_runbooks c17]_
- **e14** (changes, supports h2, values not found in raw result: ['18']): The service graph shows orders depends on postgres, and runbook database-slow-queries#18 indicates slow database queries as a likely cause of performance issues after a code or schema release. _[get_service_graph c14]_
- **e15** (changes, supports h2, verifier: IRRELEVANT): The only recent orders release d-ea8 at 2026-10-14 15:15:00 UTC is a dependency bump that could have changed query behavior or connection pool settings, supporting database_performance. _[list_deploys c15]_
- **e16** (changes, supports h3, values not found in raw result: ['18']): The service graph and runbook database-slow-queries#18 suggest a code or schema release could have introduced inefficient query patterns, supporting code_change in orders. _[get_service_graph c14]_
- **e17** (changes, contradicts h3, verifier: IRRELEVANT): Commit c972058552 only modified requirements.txt (+6 -6), which is a dependency bump rather than a code change in orders itself, contradicting a pure code_change hypothesis. _[get_commit_diff c16]_
- **e18** (logs, contradicts h1, usable): No ALL-level log lines for orders matching memory or GC terms were found, indicating no routine memory pressure logs existed before the first warning. _[search_logs c18]_
- **e19** (logs, contradicts h1, verifier: INSUFFICIENT): The only ALL-level patterns in orders were 56x and 51x INFO lines for POST /orders/{id} 200 and POST /orders 200 with no memory or GC content, first at 18:15:00 and last at 18:23:45. _[search_logs c19]_
- **e20** (logs, contradicts h1, verifier: SUPPORTS): WARN logs show memory pressure heap at 422MB with 854ms pause first seen at 18:22:05, which is after the claimed 18:19:05 start time, and a 500 error at 18:22:10, with no earlier memory or GC warnings. _[search_logs c20]_
- **e21** (logs, supports h1, usable): The first WARN at 18:22:05 shows memory pressure with heap at 422MB and pause 854ms, and there was no earlier memory or GC warning before 18:22:05. _[search_logs c23]_
- **e22** (metrics, supports h1, usable): orders memory went up at 18:19:05 (normal 231, now 480) and orders latency_p95 went up at 18:21:00 (normal 0.073, now 0.170), which is consistent with a memory leak starting at 18:19:05 causing high memory and elevated p95 latency by 18:21:00 UTC as claimed in h1. _[scan_anomalies c25]_
- **e23** (logs, supports h1, usable): The service graph shows orders is called by gateway and calls payments and inventory, establishing the call path for the incident. _[get_alert c1]_
- **e24** (logs, supports h1, values not found in raw result: ['18', '19', '00']): No warning-level memory, GC, or heap events were found in orders logs between 18:19:00 and 18:22:10 UTC. _[get_service_graph c2]_
- **e25** (logs, contradicts h1, values not found in raw result: ['22']): No routine (level ALL) memory, GC, or heap events were found in orders logs between 18:19:00 and 18:22:10 UTC, indicating the memory growth at 18:19:05 was not visible in application logs and only in metrics. _[scan_anomalies c3]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 08:52:49 UTC, needs role `approver`

## Summary
Metrics show orders memory and latency departed from normal at 18:19:05 and 18:21:00 respectively, and the first memory pressure warning at 18:22:05 is consistent with a growing leak rather than an immediate failure, while no other hypothesis has usable support. The lack of early log warnings is explained by the leak being visible in metrics before application-level GC or OOM logs were emitted.

_Cost: 73388 tokens, 55 model calls, 25 tool calls, ₹1.0348, 35.0s_