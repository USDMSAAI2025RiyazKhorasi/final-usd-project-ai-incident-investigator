# Preliminary investigation report: C0-sc-053-r2

**Root cause:** resource exhaustion in **orders**. orders experienced a memory spike to 502MB (from normal 175MB) starting at 11:28:50, with no corresponding increase in traffic, CPU, database pool usage, or dependency issues, indicating an internal memory leak or resource exhaustion within the service.

**Gate:** pass  |  confidence: stated 0.75, agreement n/a, evidence margin 6.00, calibrated 0.80

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders experienced a memory spike to 502MB (from normal 175MB) starting at 11:28:50, with no corresponding increase in traffic, CPU, database pool usage, or dependency issues, indicating an internal memory leak or resource exhaustion within the service.
2. code_change in orders (h2): The only recent release (d-85b at 09:27:00 adding request id to logs) could have introduced a memory leak, though the commit diff only touched logging.py and the memory climb started more than two hours after deployment.
3. dependency_unavailable in orders (h3): A transient issue with a downstream dependency (payments, inventory, notifications, or postgres) could have caused orders to hold resources, but all dependency_up and latency metrics remain normal.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed orders memory went up at 11:28:50 (normal 175, now 502), then orders latency_p95 at 11:29:55, then gateway latency_p95 at 11:31:25. _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): query_metrics for orders memory showed normal 175, now 502, max 502, min 167, departed at 11:28:50. _[query_metrics c2]_
- **e3** (single, supports h1, usable): query_metrics for orders cpu showed normal 0.263, now 0.257, max 0.319, min 0.196, no sustained departure. _[query_metrics c3]_
- **e4** (single, supports h1, usable): query_metrics for orders db_pool_in_use showed normal 4.58, now 4.23, max 6.42, min 3.10, no sustained departure. _[query_metrics c4]_
- **e5** (single, supports h2, usable): list_deploys showed one orders release d-85b at 2026-10-14 09:27:00 (commit 51289c328c by r.iyer): feat: add request id to logs. _[list_deploys c6]_
- **e6** (single, supports h2, usable): get_commit_diff for 51289c328c showed only app/logging.py (+14 -3), adding request id to logs. _[get_commit_diff c7]_
- **e7** (single, supports h1, usable): search_logs for orders WARN level showed 5x memory pressure warnings first 11:30:20 last 11:31:25: heap at 409MB, pause 863ms. _[search_logs c8]_
- **e8** (single, supports h1, usable): query_metrics for orders latency_p95 showed normal 0.088, now 0.247, max 0.247, min 0.072, departed at 11:29:55. _[query_metrics c10]_
- **e9** (single, contradicts h3, usable): query_metrics for payments dependency_up showed normal 1.00, now 1.00, max 1.00, min 1.00, no sustained departure. _[query_metrics c12]_
- **e10** (single, contradicts h3, usable): query_metrics for inventory dependency_up showed normal 1.00, now 1.00, max 1.00, min 1.00, no sustained departure. _[query_metrics c13]_
- **e11** (single, contradicts h3, usable): query_metrics for orders db_query_p95 showed normal 0.017, now 0.017, max 0.020, min 0.013, no sustained departure. _[query_metrics c15]_
- **e12** (single, supports h1, usable): search_logs for orders ALL level showed 32x INFO POST /orders/{id} 200 59ms and 24x INFO POST /orders 200 39ms with no errors before 11:31, confirming normal traffic. _[search_logs c16]_
- **e13** (single, supports h1, usable): query_metrics for orders request_rate showed normal 36.85, now 32.86, max 45.94, min 32.37, no sustained departure. _[query_metrics c18]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 07:44:50 UTC, needs role `approver`

## Summary
The orders service memory spiked to 502MB at 11:28:50 with no corresponding increase in CPU, database pool usage, request rate, or errors, and all downstream dependencies (payments, inventory, notifications) and the database (db_query_p95) remain normal. The only recent change is a logging commit that added request IDs, which is unlikely to cause a memory leak, so the root cause is an internal resource exhaustion (memory leak) within orders itself. A code change from the logging release is a secondary alternative, but the commit diff is minimal and the memory climb started well after deployment.

_Cost: 83625 tokens, 27 model calls, 23 tool calls, ₹1.0742, 18.9s_