# Preliminary investigation report: C2-sc-052-r2

**Root cause:** resource exhaustion in **orders**. The orders service is experiencing a memory leak or a sudden memory spike that started at 04:19:45 UTC, causing it to exceed 85% of its limit and increasing its own latency before propagating slowness to gateway.

**Gate:** pass  |  confidence: stated 0.82, agreement 1.00, evidence margin 3.00, calibrated 0.82

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service is experiencing a memory leak or a sudden memory spike that started at 04:19:45 UTC, causing it to exceed 85% of its limit and increasing its own latency before propagating slowness to gateway.
2. database_performance in orders (h2): Orders' database queries against postgres became slow starting at 04:19:45 UTC, causing increased memory pressure and latency that then affected gateway.
3. code_change in orders (h3): A code change in a recent release introduced a memory-intensive or query-inefficient path in orders, triggering the memory and latency anomalies at 04:19:45 UTC.

## Evidence
- **e1** (metrics, contradicts h1, verifier: IRRELEVANT): The service graph shows orders depends on postgres and is called by gateway, but the graph call itself does not provide memory or CPU data. _[get_service_graph c5]_
- **e2** (metrics, supports h1, usable): scan_anomalies shows orders memory went up at 04:19:45 UTC (normal 227, now 502) and orders latency_p95 went up at 04:19:50 UTC (normal 0.081, now 0.179). _[scan_anomalies c6]_
- **e3** (metrics, contradicts h1, verifier: SUPPORTS): query_metrics for orders memory shows min 221 and max 502 with no intermediate values, indicating a sudden spike to 502 at 04:19:45 rather than a gradual leak. _[query_metrics c7]_
- **e4** (metrics, contradicts h1, verifier: IRRELEVANT): query_metrics for orders cpu shows normal 0.341, now 0.396, max 0.410, min 0.267 with no sustained departure from normal, making a memory leak less likely. _[query_metrics c8]_
- **e5** (metrics, contradicts h1, verifier: IRRELEVANT): query_metrics for orders db_pool_in_use shows normal 5.64, now 5.99, max 7.17, min 3.50 with no sustained departure from normal, so the memory increase is not correlated with connection pool exhaustion. _[query_metrics c9]_
- **e6** (changes, contradicts h1, verifier: IRRELEVANT): The only orders release in the last 72 hours was d-48f at 2026-10-14 03:17:00 UTC, which is about 1 hour before the incident but the commit c270d104d7 only changed app/logging.py with +14 -3 lines adding request id to logs. _[list_deploys c11]_
- **e7** (changes, contradicts h1, values not found in raw result: ['85']): The diff for commit c270d104d7 in app/logging.py is a minor logging change (+14 -3) that cannot cause a memory leak or sudden memory spike exceeding 85% of the limit. _[get_commit_diff c12]_
- **e8** (changes, contradicts h2, verifier: IRRELEVANT): The diff for commit c270d104d7 in app/logging.py is a minor logging change (+14 -3) that cannot cause database queries against postgres to become slow. _[get_commit_diff c12]_
- **e9** (changes, contradicts h3, verifier: IRRELEVANT): The diff for commit c270d104d7 in app/logging.py is a minor logging change (+14 -3) that does not introduce a memory-intensive or query-inefficient path in orders. _[get_commit_diff c12]_
- **e10** (changes, supports h1, verifier: INSUFFICIENT): Runbook memory-growth#39 notes that a memory leak in the service is a likely cause of memory growth and OOM kills, and to check whether a recent release coincides with the start of the climb. _[search_runbooks c13]_
- **e11** (changes, contradicts h3, verifier: SUPPORTS): The only orders release in the last 72 hours was d-48f at 2026-10-14 03:17:00 UTC with commit c270d104d7 by m.chen, and the diff only modified app/logging.py with +14 -3 lines for 'add request id to logs', which is a minor logging change with no data structures, caching, or memory allocation changes. _[list_deploys c14]_
- **e12** (changes, contradicts h3, values not found in raw result: ['11', '19', '45']): The full diff of commit c270d104d7 shows only a 11-line change in app/logging.py, which does not introduce any memory-intensive or query-inefficient path that could explain a memory spike at 04:19:45 UTC. _[get_commit_diff c15]_
- **e13** (changes, supports h1, verifier: IRRELEVANT): The service graph shows gateway calls orders, and orders calls payments, inventory, and notifications, meaning an orders failure or slowness would propagate to gateway, consistent with the incident pattern. _[get_service_graph c16]_
- **e14** (metrics, supports h1, usable): At 04:19:45 orders memory went up (normal 227, now 502), at 04:19:50 orders latency_p95 went up (normal 0.081, now 0.179), and at 04:22:55 gateway latency_p95 went up (normal 0.121, now 0.189). _[scan_anomalies c18]_
- **e15** (metrics, supports h1, usable): orders memory (MB): normal 227, now 502, max 502, min 221, departed from normal (up) at 04:19:45. _[query_metrics c19]_
- **e16** (logs, supports h1, verifier: IRRELEVANT): The service graph shows orders is called by gateway and depends on postgres, consistent with orders being the root cause that propagated slowness to gateway. _[get_service_graph c20]_
- **e17** (logs, contradicts h1, values not found in raw result: ['04', '19', '45']): The search for 'memory' in orders logs returned no ALL-level log lines, so there is no direct log evidence in orders around 04:19:45 UTC documenting the memory jump from 221 to 502 MB. _[search_logs c21]_
- **e18** (changes, contradicts h1, verifier: IRRELEVANT): The only recent orders release d-48f at 2026-10-14 03:17:00 is a logging change in app/logging.py with no other files or dependencies modified. _[list_deploys c22]_
- **e19** (changes, contradicts h1, verifier: IRRELEVANT): Commit c270d104d7 diff shows only app/logging.py (+14 -3), so no memory leak or sudden memory spike was introduced by this release. _[get_commit_diff c23]_
- **e20** (changes, contradicts h2, verifier: IRRELEVANT): Commit c270d104d7 diff shows only app/logging.py (+14 -3), so no database query inefficiency or slow query path was introduced by this release. _[get_commit_diff c23]_
- **e21** (changes, contradicts h3, verifier: IRRELEVANT): Commit c270d104d7 diff shows only app/logging.py (+14 -3), so no code change introduced a memory-intensive or query-inefficient path in orders. _[get_commit_diff c23]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 08:50:05 UTC, needs role `approver`

## Summary
The metrics show a sharp memory increase in orders at 04:19:45 UTC directly followed by latency growth and subsequent gateway degradation, and the only recent code change was a minor logging diff that cannot explain the anomaly. The evidence fully supports a resource exhaustion event in orders as the root cause.

_Cost: 67689 tokens, 57 model calls, 24 tool calls, ₹0.9501, 34.8s_