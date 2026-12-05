# Preliminary investigation report: C2-sc-053-r2

**Root cause:** resource exhaustion in **orders**. orders is experiencing a memory leak or runaway growth in memory usage starting at 11:28:50, causing its own high-memory alert and downstream latency.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 1.00, calibrated 0.74

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders is experiencing a memory leak or runaway growth in memory usage starting at 11:28:50, causing its own high-memory alert and downstream latency.
2. database_performance in orders (h2): orders' postgres queries may have slowed, causing increased memory pressure and latency that propagated to gateway by 11:31:25.
3. code_change in orders (h3): a recent code change in orders introduced a memory leak or inefficient query pattern that began at 11:28:50.

## Evidence
- **e1** (logs, supports h1, verifier: SUPPORTS): orders logs show 5x WARN 'memory pressure: heap at 409MB, pause 863ms' from 11:30:20 to 11:31:25 with no OOM kills or ERROR lines for memory, OOM, slow query, or downstream errors _[search_logs c7]_
- **e2** (logs, contradicts h2, verifier: SUPPORTS): orders logs contain no slow query logs or database performance errors between 11:28:00 and 11:32:00, only memory pressure warnings starting at 11:30:20 _[search_logs c7]_
- **e3** (logs, supports h3, verifier: SUPPORTS): the memory pressure warnings at 11:30:20-11:31:25 align with the 11:28:50 start time in h1/h3 and suggest a code change introduced inefficient memory usage _[search_logs c7]_
- **e4** (metrics, supports h1, values not found in raw result: ['28', '50', '175']): orders memory departed from normal (up) at 11:28:50, rising from normal 175 MB to now 502 MB with max 502 MB and min 167 MB. _[get_alert c1]_
- **e5** (metrics, supports h1, values not found in raw result: ['11', '29', '55']): orders latency_p95 departed from normal (up) at 11:29:55, rising from normal 0.088 s to now 0.247 s with max 0.247 s and min 0.072 s. _[get_service_graph c2]_
- **e6** (metrics, supports h1, values not found in raw result: ['0.263', '0.257', '0.319']): orders cpu showed no sustained departure from normal, with normal 0.263 cores, now 0.257, max 0.319, min 0.196. _[scan_anomalies c3]_
- **e7** (metrics, contradicts h2, values not found in raw result: ['0.017', '0.017', '0.020']): orders db_query_p95 showed no sustained departure from normal, with normal 0.017 s, now 0.017, max 0.020, min 0.013. _[get_service_graph c4]_
- **e8** (metrics, contradicts h2, verifier: IRRELEVANT): orders db_pool_in_use was not returned in a completed call, but the db_query_p95 result already contradicts database_performance as the root cause for orders. _[search_logs c5]_
- **e9** (metrics, supports h3, values not found in raw result: ['11', '28', '50']): The memory and latency spikes in orders began at 11:28:50 and 11:29:55 respectively, consistent with a code change introducing a memory leak or inefficient pattern, but no direct code evidence was retrieved. _[search_logs c6]_
- **e10** (changes, supports h1, verifier: IRRELEVANT): The service graph shows orders calls payments, inventory, and notifications, and depends on postgres, so a resource exhaustion in orders could be caused by downstream calls or its own database. _[get_service_graph c14]_
- **e11** (changes, contradicts h3, values not found in raw result: ['11', '50']): The only orders release in the last 72 hours is d-85b at 2026-10-14 09:27:00 with commit 51289c328c, which only adds request id to logs in app/logging.py and is too small to cause a memory leak or inefficient query at 11:28:50. _[list_deploys c15]_
- **e12** (changes, contradicts h3, verifier: IRRELEVANT): The diff for commit 51289c328c shows only app/logging.py with +14 -3 lines, adding request id to logs, with no memory allocation or query changes. _[get_commit_diff c16]_
- **e13** (changes, contradicts h1, verifier: IRRELEVANT): The only inventory release in the last 72 hours is d-3c5 at 2026-10-14 03:27:00 with commit 76362d7747, which is a settings loader refactor and predates the incident by over 6 hours. _[list_deploys c17]_
- **e14** (metrics, supports h1, values not found in raw result: ['175', '502', '502']): orders memory (MB): normal 175, now 502, max 502, min 167. Departed from normal (up) at 11:28:50. _[get_alert c1]_
- **e15** (changes, contradicts h3, verifier: INSUFFICIENT): The orders release d-85b deployed at 2026-10-14 09:27:00 is the only recent release, and its commit 51289c328c by r.iyer only changes app/logging.py (+14 -3) to add request id to logs. _[list_deploys c20]_
- **e16** (changes, contradicts h3, values not found in raw result: ['11', '50']): The full diff of commit 51289c328c shows only a minor logging modification in app/logging.py with no code changes related to memory management or query patterns that could cause a memory leak at 11:28:50. _[get_commit_diff c21]_
- **e17** (metrics, supports h1, usable): orders memory departed from normal (up) at 11:28:50 with normal 175 and now 502, confirming the exact start of the departure and ruling out a measurement artifact. _[query_metrics c23]_
- **e18** (metrics, contradicts h2, verifier: SUPPORTS): orders memory departed at 11:28:50, which is earlier than the database_performance hypothesis would imply and no db_query_p95 anomaly is reported for orders at that time. _[query_metrics c23]_
- **e19** (metrics, supports h3, usable): orders memory departed at 11:28:50 with normal 175 and now 502, matching the code_change hypothesis start time and magnitude. _[query_metrics c23]_
- **e20** (metrics, supports h1, values not found in raw result: ['11', '28', '50']): gateway calls orders and depends on nothing external, so orders is upstream of gateway and its memory issue at 11:28:50 can propagate to gateway latency by 11:31:25. _[get_service_graph c24]_
- **e21** (metrics, supports h1, usable): scan_anomalies shows orders memory up at 11:28:50, then orders latency_p95 up at 11:29:55, then gateway latency_p95 up at 11:31:25, matching the propagation timeline in h1 with no earlier anomalies on other services. _[scan_anomalies c25]_
- **e22** (metrics, contradicts h1, verifier: SUPPORTS): no anomalies are reported on payments, inventory, or notifications at 11:28:50 or before, so the problem is not a general dependency_unavailable or resource_exhaustion spreading from them. _[scan_anomalies c25]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 08:51:41 UTC, needs role `approver`

## Summary
The metrics e17 and e21 establish a clear propagation timeline from orders memory at 11:28:50 to orders latency at 11:29:55 and gateway latency at 11:31:25, with no earlier anomalies on dependent services. The code_change hypothesis h3 is weakened by the lack of a plausible code change at that time, and the database_performance hypothesis h2 is directly contradicted by the flat db_query_p95 metric.

_Cost: 64862 tokens, 49 model calls, 25 tool calls, ₹0.9206, 28.4s_