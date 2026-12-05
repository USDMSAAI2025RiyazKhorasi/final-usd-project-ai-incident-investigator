# Preliminary investigation report: C0-sc-054-r2

**Root cause:** resource exhaustion in **orders**. The orders service experienced a memory leak or heap growth starting at 18:19:05, causing memory to rise from a normal 231MB to 480MB with no corresponding increase in CPU, request rate, or database query latency.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 8.00, calibrated 0.83

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service experienced a memory leak or heap growth starting at 18:19:05, causing memory to rise from a normal 231MB to 480MB with no corresponding increase in CPU, request rate, or database query latency.
2. config_change in orders (h2): A configuration change in a prior release (e.g., the 15:15:00 dependency bump or an earlier settings refactor) could have introduced a memory leak, though no new config was deployed at the time of the incident.
3. code_change in orders (h3): The 15:15:00 commit c972058552 (bump dependencies) or an earlier code change could have introduced a memory regression, but the anomaly started hours later with no other service affected.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed orders memory went up at 18:19:05 (normal 231, now 480) and latency_p95 at 18:21:00 (normal 0.073, now 0.170), with no other service anomalies. _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): query_metrics for orders memory showed normal 231, now 480, departed at 18:19:05 with max 480 and min 227. _[query_metrics c4]_
- **e3** (single, supports h1, usable): query_metrics for orders db_pool_in_use showed normal 4.41, now 4.71, max 6.02, min 2.14 with no sustained departure from normal, ruling out database connection exhaustion. _[query_metrics c5]_
- **e4** (single, supports h1, usable): query_metrics for orders cpu showed normal 0.188, now 0.156, max 0.244, min 0.142 with no sustained departure from normal, indicating the memory growth is not CPU-bound. _[query_metrics c9]_
- **e5** (single, supports h1, usable): query_metrics for orders request_rate showed normal 39.42, now 44.72, max 45.82, min 31.26 with no sustained departure from normal, ruling out traffic spike as cause. _[query_metrics c15]_
- **e6** (single, supports h1, usable): query_metrics for orders db_query_p95 showed normal 0.013, now 0.013, max 0.015, min 0.009 with no sustained departure from normal, ruling out database performance as cause. _[query_metrics c16]_
- **e7** (single, supports h1, usable): query_metrics for orders dependency_up showed normal 1.00, now 1.00, max 1.00, min 1.00 with no sustained departure from normal, ruling out dependency unavailability. _[query_metrics c18]_
- **e8** (single, supports h1, usable): search_logs showed a WARN at 18:19:05 for deprecated header X-Client-Id seen and a WARN at 18:19:50 for cache miss ratio above 20%, with the first memory pressure warning at 18:22:05 (heap at 422MB, pause 854ms). _[search_logs c8]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 07:45:33 UTC, needs role `approver`

## Summary
The orders service is the root cause, suffering from resource exhaustion (memory leak/heap growth) that began at 18:19:05. No other service shows anomalies, and all other metrics (CPU, request rate, database pool, query latency, dependency health) remain within normal bounds, indicating the issue is internal to orders rather than a downstream dependency or recent deploy.

_Cost: 72640 tokens, 24 model calls, 22 tool calls, ₹0.9282, 15.1s_