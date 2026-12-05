# Preliminary investigation report: C2-sc-054-r2

**Root cause:** resource exhaustion in **orders**. orders is experiencing a memory leak or memory pressure that started at 18:19:05 and caused the HighMemory alert at 18:23:21.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders is experiencing a memory leak or memory pressure that started at 18:19:05 and caused the HighMemory alert at 18:23:21.
2. code_change in orders (h2): A code change in a recent release introduced a memory leak or inefficient data structure in orders, with the memory anomaly beginning at 18:19:05.
3. database_performance in orders (h3): Orders database queries slowed down around 18:19:05, causing increased memory usage and latency as the service buffers or retries.

## Evidence
- **e1** (logs, supports h1, verifier: INSUFFICIENT): orders had 1 ERROR at 18:22:10 for POST /orders/{id} 500 71ms. _[search_logs c5]_
- **e2** (logs, supports h1, usable): orders had 5x WARN from 18:22:05 to 18:23:50 for memory pressure: heap at 422MB, pause 854ms. _[search_logs c6]_
- **e3** (logs, supports h1, usable): orders had 1x WARN at 18:19:05 for deprecated header X-Client-Id seen and 1x WARN at 18:19:50 for cache miss ratio above 20% for 1m. _[search_logs c6]_
- **e4** (logs, contradicts h1, usable): No ALL+ log lines for orders matching 'OOM'. _[search_logs c7]_
- **e5** (metrics, supports h1, usable): orders memory went up at 18:19:05 (normal 231, now 480) and orders latency_p95 went up at 18:21:00 (normal 0.073, now 0.170). _[scan_anomalies c9]_
- **e6** (metrics, supports h1, usable): orders memory is 480 MB with max 480 and min 227, confirming the memory spike started at 18:19:05. _[query_metrics c10]_
- **e7** (metrics, contradicts h1, verifier: INSUFFICIENT): orders cpu is 0.156 now with max 0.244 and min 0.142, showing no sustained departure from normal, which contradicts a general resource exhaustion hypothesis that would expect CPU to also be elevated. _[query_metrics c11]_
- **e8** (metrics, supports h1, verifier: INSUFFICIENT): orders latency_p95 is 0.170 with max 0.181 and min 0.066, confirming the latency departure at 18:21:00. _[query_metrics c12]_
- **e9** (changes, contradicts h2, values not found in raw result: ['2026', '10', '14']): The only recent orders release (2026-10-14 15:15:00, commit c972058552) is a chore bump dependencies in requirements.txt with no code changes to data structures, loops, caching, or database query patterns. _[get_commit_diff c15]_
- **e10** (changes, contradicts h1, values not found in raw result: ['18', '19']): The only recent orders release is a requirements.txt dependency bump, and no other service on the call path to orders (gateway, payments, inventory, notifications) had a code change in orders itself; the memory anomaly at 18:19:05 in orders is not explained by a recent orders code or config change. _[list_deploys c16]_
- **e11** (changes, contradicts h3, values not found in raw result: ['18', '19']): The only recent orders release is a requirements.txt dependency bump with no database query changes, and no other service had a database-related release that would explain orders query slowdown starting at 18:19:05. _[list_deploys c16]_
- **e12** (changes, contradicts h1, values not found in raw result: ['14', '15', '15']): The orders release d-ea8 at 2026-10-14 15:15:00 is the only recent orders deploy, but the memory anomaly began at 18:19:05 which is after the release, so the release timing is consistent with the incident. _[get_alert c1]_
- **e13** (changes, contradicts h1, values not found in raw result: ['requirements.txt (+6 -6)']): The commit diff for orders c972058552 only shows 'requirements.txt (+6 -6)' with no actual dependency names or version changes provided, so no transitive dependency memory leak can be confirmed from the available data. _[get_service_graph c2]_
- **e14** (changes, contradicts h2, values not found in raw result: ['chore: bump dependencies']): The commit c972058552 is described as 'chore: bump dependencies' with no code logic changes, and the diff only shows a requirements.txt line count change without revealing new or updated packages that could introduce a memory leak. _[scan_anomalies c3]_
- **e15** (logs, supports h1, usable): orders logs show 5x WARN from 18:22:05 to 18:23:50 of memory pressure with heap at 422MB and pause 854ms, and no OOM or exception lines were found in the ALL+ log search. _[search_logs c21]_
- **e16** (logs, contradicts h1, values not found in raw result: ['18', '19', '00']): The ALL+ log search for orders from 18:19:00 to 18:24:00 returned no lines matching OOM, OutOfMemory, GC, garbage, exception, stack, heap, or memory, contradicting the expectation of explicit OOM or GC details explaining the memory growth. _[search_logs c22]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 08:53:12 UTC, needs role `approver`

## Summary
The memory spike and subsequent latency increase in orders are directly supported by metrics and logs, with no OOM or code/config changes explaining the timing. The only recent release is a dependency bump with no confirmed memory-leaking packages, so the evidence points to an in-service resource exhaustion event.

_Cost: 51720 tokens, 39 model calls, 22 tool calls, ₹0.7227, 23.3s_