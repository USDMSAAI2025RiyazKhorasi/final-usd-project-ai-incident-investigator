# Preliminary investigation report: C2-sc-053-r3

**Root cause:** resource exhaustion in **orders**. The orders service is experiencing a memory leak or memory pressure that started at 11:28:50 UTC, causing its memory to rise from 175 to 502 and its p95 latency to spike, which then propagated to gateway.

**Gate:** pass  |  confidence: stated 0.82, agreement 1.00, evidence margin 2.00, calibrated 0.79

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service is experiencing a memory leak or memory pressure that started at 11:28:50 UTC, causing its memory to rise from 175 to 502 and its p95 latency to spike, which then propagated to gateway.
2. database_performance in orders (h2): Orders' postgres queries may have slowed down, causing increased memory usage and latency as the service buffers or retries, with the effect cascading to gateway.
3. code_change in orders (h3): A code change in a recent release introduced a memory-intensive or inefficient query path in orders, leading to the observed memory and latency degradation.

## Evidence
- **e1** (logs, supports h1, verifier: IRRELEVANT): The service graph shows gateway calls orders, and orders depends on postgres, so a resource exhaustion in orders could propagate to gateway as a symptom. _[get_service_graph c4]_
- **e2** (logs, supports h1, values not found in raw result: ['28']): Orders logs show 5x WARN first 11:30:20 last 11:31:25: memory pressure: heap at 409MB, pause 863ms, which coincides with the memory rise at 11:28:50. _[search_logs c5]_
- **e3** (logs, supports h1, verifier: INSUFFICIENT): No OOM kills were found in orders logs, which is consistent with memory pressure rather than a hard OOM event. _[search_logs c6]_
- **e4** (logs, contradicts h2, verifier: INSUFFICIENT): No slow query logs were found in orders during the incident window, which contradicts the database_performance hypothesis. _[search_logs c7]_
- **e5** (logs, supports h1, verifier: SUPPORTS): Orders logs show 1x ERROR first 11:31:00 last 11:31:00: POST /orders/{id} 500 202ms, indicating a new error pattern after the memory rise. _[search_logs c8]_
- **e6** (metrics, supports h1, usable): orders memory went up at 11:28:50 (normal 175, now 502) and orders latency_p95 went up at 11:29:55 (normal 0.088, now 0.247), with gateway latency_p95 going up at 11:31:25 (normal 0.124, now 0.240). _[scan_anomalies c9]_
- **e7** (metrics, supports h1, usable): orders memory (MB) departed from normal (up) at 11:28:50 with normal 175 and now 502, max 502, min 167. _[query_metrics c11]_
- **e8** (metrics, supports h1, verifier: SUPPORTS): orders latency_p95 (s) departed from normal (up) at 11:29:55 with normal 0.088 and now 0.247, max 0.247, min 0.072. _[query_metrics c12]_
- **e9** (metrics, contradicts h2, usable): orders db_query_p95 (s) showed no sustained departure from normal (normal 0.017, now 0.017, max 0.020, min 0.013), contradicting the database_performance hypothesis. _[query_metrics c13]_
- **e10** (changes, contradicts h1, values not found in raw result: ['11', '50']): The only orders release in the last 72 hours was d-85b at 2026-10-14 09:27:00 UTC, which is more than 2 hours before the incident start at 11:28:50 UTC. _[list_deploys c14]_
- **e11** (changes, contradicts h1, verifier: IRRELEVANT): Commit 51289c328c only modified app/logging.py to add request id to logs (+14 -3), a minor logging change unlikely to cause memory exhaustion or p95 latency spikes. _[get_commit_diff c15]_
- **e12** (changes, contradicts h1, verifier: IRRELEVANT): The service graph shows gateway calls orders, so orders is on the call path to the alerting service, but the only recent orders change is a logging addition with no resource or query impact. _[get_service_graph c16]_
- **e13** (changes, contradicts h1, verifier: IRRELEVANT): The orders release d-85b deployed at 2026-10-14 09:27:00 UTC is the only release in the last 72 hours, and its commit 51289c328c is by r.iyer with message 'feat: add request id to logs'. _[list_deploys c17]_
- **e14** (changes, contradicts h1, verifier: IRRELEVANT): The diff for commit 51289c328c only changes app/logging.py with +14 -3 lines, which is a minor logging enhancement and does not introduce a memory-intensive or inefficient query path. _[get_commit_diff c18]_
- **e15** (changes, contradicts h1, values not found in raw result: ['175', '502', '11']): The service graph shows orders calls payments, inventory, and notifications, and depends on postgres, but there is no indication of a resource exhaustion or code change in orders that would explain the memory rise from 175 to 502 at 11:28:50 UTC. _[get_service_graph c19]_
- **e16** (logs, supports h1, verifier: IRRELEVANT): The service graph shows orders is called by gateway and depends on postgres, so memory pressure in orders can propagate to gateway as described in h1. _[get_service_graph c20]_
- **e17** (logs, supports h1, verifier: SUPPORTS): Orders logs show 5x WARN from 11:30:20 to 11:31:25: memory pressure: heap at 409MB, pause 863ms. _[search_logs c21]_
- **e18** (logs, contradicts h1, values not found in raw result: ['11', '28', '50']): No ALL-level log lines in orders matched 'stack trace OR OOM OR garbage', so no explicit OOM or stack trace evidence was found in the orders logs between 11:28:50 and 11:31:25. _[search_logs c22]_
- **e19** (logs, contradicts h1, values not found in raw result: ['11', '28', '50']): The search for memory leak indicators, unclosed resources, or growing object counts in orders WARN logs between 11:28:50 and 11:31:25 UTC returned no matching log lines. _[get_service_graph c2]_
- **e20** (logs, contradicts h1, verifier: SUPPORTS): The service graph shows orders depends on postgres and is called by gateway, but no memory pressure stack traces or heap dump context were found in the available orders logs for the 11:30:20 memory pressure warning. _[scan_anomalies c3]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 08:52:14 UTC, needs role `approver`

## Summary
The metrics show a clear memory and latency departure in orders at 11:28:50 UTC that directly precedes the gateway symptom, while the database performance hypothesis is contradicted by flat db_query_p95 values and no slow query logs. No code change is supported by the release timeline.

_Cost: 61976 tokens, 51 model calls, 24 tool calls, ₹0.8632, 32.2s_