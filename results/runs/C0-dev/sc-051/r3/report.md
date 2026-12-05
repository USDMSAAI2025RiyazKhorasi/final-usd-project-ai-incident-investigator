# Preliminary investigation report: C0-sc-051-r3

**Root cause:** resource exhaustion in **orders**. orders memory climbed from 173 MB to 502 MB at 21:35:05 with no corresponding deploy, dependency failure, or other metric anomaly, consistent with a memory leak or heap growth inside the service.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 12.00, calibrated 0.85

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders memory climbed from 173 MB to 502 MB at 21:35:05 with no corresponding deploy, dependency failure, or other metric anomaly, consistent with a memory leak or heap growth inside the service.
2. code_change in orders (h2): The only recent deploy (16:33:00) added request id to logs, but this is well before the spike and unlikely to cause a memory jump from 173 to 502 MB.
3. database_performance in orders (h3): db_query_p95 and db_pool_in_use remained normal, so slow queries are not the cause of the memory increase.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed orders memory went up at 21:35:05 (normal 173, now 502) and latency_p95 at 21:37:45 (normal 0.086, now 0.182). _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): list_deploys showed the only orders release was at 2026-10-13 16:33:00 (d-b18), well before the 21:35:05 memory spike. _[list_deploys c3]_
- **e3** (single, supports h1, usable): get_commit_diff for 186c8fd14b only changed app/logging.py to add request id to logs, a minor change unlikely to cause a memory jump from 173 to 502 MB. _[get_commit_diff c4]_
- **e4** (single, supports h1, usable): query_metrics for orders memory showed normal 173, now 502, max 502, min 167, departed at 21:35:05. _[query_metrics c6]_
- **e5** (single, supports h1, usable): query_metrics for orders db_pool_in_use showed normal 3.05, now 2.65, no sustained departure. _[query_metrics c7]_
- **e6** (single, supports h1, usable): query_metrics for orders dependency_up showed normal 1.00, no departure. _[query_metrics c8]_
- **e7** (single, supports h1, usable): query_metrics for payments memory showed normal 216, now 209, no sustained departure. _[query_metrics c9]_
- **e8** (single, supports h1, usable): query_metrics for inventory memory showed normal 168, now 166, no sustained departure. _[query_metrics c10]_
- **e9** (single, supports h1, usable): query_metrics for notifications memory showed normal 163, now 166, no sustained departure. _[query_metrics c11]_
- **e10** (single, supports h1, usable): query_metrics for orders cpu showed normal 0.267, now 0.232, no sustained departure. _[query_metrics c12]_
- **e11** (single, supports h1, usable): search_logs for orders WARN level showed gc pause 847ms heap_used=402MB at 21:37:30, after the memory spike, indicating heap growth. _[search_logs c15]_
- **e12** (single, supports h1, usable): search_runbooks returned memory-growth#39 and memory-growth#37 runbooks pointing to memory leak in the service as the likely cause of resource exhaustion. _[search_runbooks c19]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 07:43:10 UTC, needs role `approver`

## Summary
The HighMemory alert on orders is caused by an isolated memory increase from 173 MB to 502 MB at 21:35:05. No recent code or config changes correlate with the timing, all dependencies and other metrics remain normal, and the runbook points to a memory leak. This is a resource exhaustion issue within the orders service itself.

_Cost: 68768 tokens, 25 model calls, 20 tool calls, ₹0.8708, 22.5s_