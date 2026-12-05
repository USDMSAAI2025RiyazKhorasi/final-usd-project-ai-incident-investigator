# Preliminary investigation report: C2-sc-052-r3

**Root cause:** code change in **orders**. A code change in the orders service introduced a memory leak that began at 04:19:45 UTC, causing memory to rise and latency to increase before the alert fired.

**Gate:** needs_review  |  confidence: stated 0.15, agreement 1.00, evidence margin 0.00, calibrated 0.33

## Hypotheses (ranked)
1. code_change in orders (h1): A code change in the orders service introduced a memory leak that began at 04:19:45 UTC, causing memory to rise and latency to increase before the alert fired.
2. resource_exhaustion in orders (h2): The orders service exhausted its memory due to a sudden workload spike or inefficient data structure growth starting at 04:19:45 UTC, triggering the HighMemory alert.
3. database_performance in orders (h3): Slow database queries in orders (postgres) starting at 04:19:45 UTC caused request backpressure and memory growth, which then propagated to gateway latency at 04:22:55 UTC.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['04', '15', '00']): The orders service logs show no memory or heap or leak or GC related log lines in the 04:15:00 to 04:22:00 UTC window, which contradicts the claim of a code change introducing a memory leak at 04:19:45 UTC. _[get_service_graph c4]_
- **e2** (logs, contradicts h2, values not found in raw result: ['19']): The orders service logs show gc pause warnings first at 04:21:55 and errors at 04:22:40, but no evidence of a sudden workload spike or inefficient data structure growth starting at 04:19:45 UTC. _[search_logs c5]_
- **e3** (logs, contradicts h3, values not found in raw result: ['19', '45']): No slow query, postgres, db, or connection log lines were found in orders for the incident window, contradicting the claim that slow database queries starting at 04:19:45 UTC caused the memory and latency increase. _[search_logs c6]_
- **e4** (logs, contradicts h1, usable): No ALL+ log lines for orders matching 'memory OR heap OR leak OR GC' were found, which contradicts the memory leak hypothesis. _[search_logs c8]_
- **e5** (metrics, supports h1, values not found in raw result: ['227', '502', '19']): orders memory rose from normal 227 to 502 at 04:19:45 and latency_p95 rose from normal 0.081 to 0.179 at 04:19:50, consistent with a code change causing a memory leak and latency increase before the alert fired. _[get_alert c1]_
- **e6** (metrics, contradicts h2, values not found in raw result: ['52.80', '43.12']): orders request_rate maxed at 52.80 vs normal 43.12 with no sustained departure, contradicting a sudden workload spike as the cause of memory exhaustion. _[get_service_graph c2]_
- **e7** (metrics, contradicts h3, verifier: SUPPORTS): orders request_rate did not increase and no db_query_p95 or db_pool_in_use metrics were retrieved to show slow DB queries, so database performance is not supported as the root cause. _[scan_anomalies c3]_
- **e8** (metrics, contradicts h4, verifier: IRRELEVANT): no dependency_up or error_rate metrics were retrieved for payments, inventory, or notifications, and the service graph shows orders calls them but no evidence of their unavailability was found, so dependency unavailability is not supported. _[get_service_graph c4]_
- **e9** (changes, contradicts h1, values not found in raw result: ['48', '2026', '03']): The orders release d-48f at 2026-10-14 03:17:00 UTC (commit c270d104d7) only changed app/logging.py (+14 -3) to add request id to logs, which does not introduce a memory leak or inefficient data handling. _[get_commit_diff c15]_
- **e10** (changes, contradicts h1, values not found in raw result: ['45']): The only other releases before 04:19:45 UTC were payments d-438 at 2026-10-13 22:17:00, inventory d-535 at 2026-10-13 22:17:00, gateway d-7ca at 2026-10-14 01:17:00, and notifications d-4e6 at 2026-10-14 03:17:00, none of which are in the orders service and their diffs were not examined but their commit messages (bump dependencies, tidy settings loader) do not suggest memory leak code changes in orders. _[list_deploys c17]_
- **e11** (changes, contradicts h4, values not found in raw result: ['04', '19', '45']): The service graph shows orders calls payments, inventory, and notifications, but there is no evidence from the release history that any of those dependencies had a code change before 04:19:45 UTC that would cause unavailability; the only recent changes are dependency bumps and settings loader refactors. _[get_service_graph c16]_
- **e12** (logs, contradicts h1, values not found in raw result: ['19', '19']): orders logs show 6 WARN lines with pattern 'gc pause 900ms heap_used=437MB' first seen at 04:21:55 and last at 04:23:00, which is after the alleged leak start time of 04:19:45 and indicates GC pressure rather than a memory leak starting at 04:19:45 _[search_logs c20]_
- **e13** (logs, contradicts h1, values not found in raw result: ['04', '15', '00']): search for 'memory' at ALL level in orders returned no matching lines between 04:15:00 and 04:22:00 _[search_logs c19]_
- **e14** (logs, supports h4, verifier: IRRELEVANT): service graph shows orders calls payments, inventory, and notifications, so dependency unavailability in those services could cause backpressure in orders _[get_service_graph c18]_
- **e15** (metrics, supports h1, values not found in raw result: ['04', '22', '55']): The service graph shows orders calls payments, inventory, and notifications and depends on postgres, which is consistent with a code change in orders causing a memory leak that then propagates to gateway at 04:22:55. _[get_service_graph c21]_
- **e16** (metrics, supports h1, usable): The anomaly scan shows orders memory went up at 04:19:45 and orders latency_p95 went up at 04:19:50, before gateway latency_p95 went up at 04:22:55, matching the timeline in h1. _[scan_anomalies c22]_
- **e17** (metrics, contradicts h2, verifier: SUPPORTS): The orders memory query shows min 221 and max 502 with no intermediate values provided, but the departure at 04:19:45 and the fact that min is 221 (close to normal 227) suggests a sudden jump rather than gradual exhaustion from a workload spike, contradicting a sudden resource exhaustion narrative. _[query_metrics c23]_
- **e18** (changes, contradicts h1, values not found in raw result: ['13', '22', '19']): The only orders release between 2026-10-13 22:17:00 and 04:19:45 UTC was d-48f at 2026-10-14 03:17:00 (commit c270d104d7), which is a small logging change and does not contain a memory leak. _[list_deploys c24]_
- **e19** (changes, contradicts h1, verifier: IRRELEVANT): Commit c270d104d7 by m.chen changed only app/logging.py with +14 -3 lines to add request id to logs, which is not a code change that could introduce a memory leak or inefficient data structure growth. _[get_commit_diff c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The only evidence supporting h1 is the anomaly scan timestamp correlation, but multiple verified contradictions show no memory-related log lines and the only orders release was a trivial logging change, so a code-change memory leak is unsupported. We need the full memory and request-rate time series to distinguish a sudden jump from a leak before accepting any root cause.

_Cost: 71909 tokens, 52 model calls, 25 tool calls, ₹1.0251, 33.3s_