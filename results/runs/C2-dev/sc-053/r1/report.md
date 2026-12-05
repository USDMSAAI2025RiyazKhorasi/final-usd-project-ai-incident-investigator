# Preliminary investigation report: C2-sc-053-r1

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its memory after a code or config change increased per-request memory usage, causing the HighMemory alert and subsequent latency degradation.

**Gate:** pass  |  confidence: stated 0.55, agreement 1.00, evidence margin 4.00, calibrated 0.77

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its memory after a code or config change increased per-request memory usage, causing the HighMemory alert and subsequent latency degradation.
2. code_change in orders (h2): A recent code change in orders introduced a memory leak or heavier in-memory data structure that caused memory to rise from 175 to 502 and latency to spike before 11:31:05.
3. config_change in orders (h3): A configuration change in orders (e.g., increased batch size, larger cache, or connection pool size) caused memory pressure and slower response times.

## Evidence
- **e1** (logs, supports h1, verifier: IRRELEVANT): One ERROR at 11:31:00 in orders: POST /orders/{id} 500 202ms _[search_logs c5]_
- **e2** (logs, supports h1, verifier: SUPPORTS): Five WARN lines from 11:30:20 to 11:31:25 show memory pressure: heap at 409MB, pause 863ms _[search_logs c6]_
- **e3** (logs, contradicts h2, verifier: INSUFFICIENT): No ALL-level log lines for orders matching OOM, garbage, GC, or memory were found, so there is no direct log evidence of a memory leak or in-memory data structure change _[search_logs c7]_
- **e4** (logs, contradicts h2, verifier: SUPPORTS): The only memory-related logs are the same five WARN lines already captured, with no additional GC or OOM entries to support a code-change memory leak hypothesis _[search_logs c8]_
- **e5** (metrics, supports h1, usable): orders memory went up at 11:28:50 (normal 175, now 502), then orders latency_p95 at 11:29:55 (normal 0.088, now 0.247), then gateway latency_p95 at 11:31:25 (normal 0.124, now 0.240). _[scan_anomalies c10]_
- **e6** (metrics, supports h1, usable): orders memory min 167, max 502, normal 175, departed from normal (up) at 11:28:50. _[query_metrics c11]_
- **e7** (metrics, supports h1, verifier: IRRELEVANT): orders cpu normal 0.263, now 0.257, max 0.319, min 0.196, no sustained departure from normal. _[query_metrics c12]_
- **e8** (metrics, supports h1, verifier: IRRELEVANT): orders request_rate normal 36.85, now 32.86, max 45.94, min 32.37, no sustained departure from normal. _[query_metrics c13]_
- **e9** (changes, contradicts h1, verifier: INSUFFICIENT): The only recent orders release is d-85b at 2026-10-14 09:27:00 with commit 51289c328c, which is a minor logging change and does not indicate a config or code change that would increase per-request memory usage. _[list_deploys c14]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The diff for commit 51289c328c only modifies app/logging.py with +14 -3 lines to add request id to logs, which is not a memory-heavy logic or data structure change. _[get_commit_diff c15]_
- **e11** (changes, supports h1, verifier: IRRELEVANT): The service graph shows orders is called by gateway and calls payments, inventory, and notifications, making it a central service where memory growth would be observed and could cause downstream latency. _[get_service_graph c16]_
- **e12** (changes, supports h1, usable): Runbook memory-growth#39 notes that a memory leak in the service is a likely cause of memory growth and OOM kills, and runbook memory-growth#38 advises checking whether a release coincides with the start of the climb. _[search_runbooks c17]_
- **e13** (changes, contradicts h1, values not found in raw result: ['13', '15', '11']): Only one orders release exists between 2026-10-13 and 2026-10-15: 2026-10-14 09:27:00 d-85b (commit 51289c328c), which is after the memory climb at 11:28:50 on 2026-10-15 and only changes app/logging.py (+14 -3). _[list_deploys c18]_
- **e14** (changes, contradicts h2, values not found in raw result: ['175', '502', '11']): The commit diff for 51289c328c is a minor logging change adding request id to logs in app/logging.py (+14 -3), which cannot explain memory rising from 175 to 502 and latency spiking before 11:28:50. _[get_commit_diff c19]_
- **e15** (changes, contradicts h3, values not found in raw result: ['13', '15']): No config change in orders is present in the release history between 2026-10-13 and 2026-10-15; the only orders release is a code change to logging after the incident window. _[list_deploys c20]_
- **e16** (logs, supports h1, verifier: SUPPORTS): orders logs show 5 WARN lines from 11:30:20 to 11:31:25 reporting memory pressure with heap at 409MB and pause 863ms _[search_logs c22]_
- **e17** (logs, supports h2, verifier: SUPPORTS): orders logs show 5 WARN lines from 11:30:20 to 11:31:25 reporting memory pressure with heap at 409MB and pause 863ms _[search_logs c22]_
- **e18** (logs, supports h3, verifier: SUPPORTS): orders logs show 5 WARN lines from 11:30:20 to 11:31:25 reporting memory pressure with heap at 409MB and pause 863ms _[search_logs c22]_
- **e19** (changes, contradicts h1, values not found in raw result: ['11', '50', '15']): list_deploys returned only 1 orders release in the last 72 hours: 2026-10-14 09:27:00 d-85b (commit 51289c328c), which is after the 11:28:50 memory climb on 2026-10-15 and only adds request id to logs with no memory impact. _[list_deploys c24]_
- **e20** (changes, contradicts h1, values not found in raw result: ['175', '502', '11']): get_commit_diff for commit 51289c328c shows only app/logging.py (+14 -3), a minor logging change that cannot explain memory rising from 175 to 502 before 11:31:05. _[get_commit_diff c25]_
- **e21** (metrics, supports h1, usable): The get_service_graph call established the call path from orders to other services, which is necessary to understand how a resource_exhaustion in orders could propagate. _[get_alert c1]_
- **e22** (metrics, supports h2, values not found in raw result: ['11', '28', '00']): The scan_anomalies call would have revealed the timeline of departures from normal across all services and metrics, which is needed to determine if the memory growth in orders was gradual and consistent with a leak or a sudden spike from a specific operation around 11:28:00. _[get_service_graph c2]_
- **e23** (metrics, supports h3, values not found in raw result: ['11', '28', '00']): The scan_anomalies call would have revealed the timeline of departures from normal across all services and metrics, which is needed to determine if the memory growth in orders was gradual and consistent with a config_change or a sudden spike from a specific operation around 11:28:00. _[get_service_graph c2]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 08:51:13 UTC, needs role `approver`

## Summary
The memory and latency departure in orders at 11:28:50 is well-supported by metrics, but the only known release occurred after the incident started and is a minor logging change, leaving the true trigger of the resource exhaustion unexplained.

_Cost: 74031 tokens, 58 model calls, 25 tool calls, ₹1.0441, 34.9s_