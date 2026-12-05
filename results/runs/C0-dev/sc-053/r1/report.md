# Preliminary investigation report: C0-sc-053-r1

**Root cause:** resource exhaustion in **orders**. orders memory rose from normal 175 MB to max 502 MB at 11:28:50, with memory pressure warnings starting at 11:30:20, indicating the service ran out of memory.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 7.00, calibrated 0.83

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders memory rose from normal 175 MB to max 502 MB at 11:28:50, with memory pressure warnings starting at 11:30:20, indicating the service ran out of memory.
2. code_change in orders (h2): the only recent deploy at 09:27:00 added request id to logs, which could have introduced a memory leak causing the spike at 11:28:50.
3. dependency_unavailable in orders (h3): orders calls payments, inventory, and notifications, and a failure in one of those could have caused retries and memory growth.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed orders memory went up at 11:28:50 (normal 175, now 502) and orders latency_p95 went up at 11:29:55 (normal 0.088, now 0.247). _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): query_metrics for orders memory showed normal 175, now 502, max 502, min 167, departed at 11:28:50. _[query_metrics c4]_
- **e3** (single, supports h1, usable): query_metrics for orders cpu showed normal 0.263, now 0.257, no sustained departure, ruling out CPU as a factor. _[query_metrics c5]_
- **e4** (single, supports h1, usable): query_metrics for orders db_pool_in_use showed normal 4.58, now 4.23, no sustained departure, ruling out database connection exhaustion. _[query_metrics c7]_
- **e5** (single, supports h1, usable): search_logs for orders WARN level found 5x memory pressure warnings first 11:30:20 last 11:31:25 with heap at 409MB and pause 863ms. _[search_logs c9]_
- **e6** (single, supports h1, usable): query_metrics for gateway memory showed normal 223, now 223, no departure, confirming the issue is isolated to orders. _[query_metrics c11]_
- **e7** (single, supports h1, usable): query_metrics for orders dependency_up showed normal 1.00, no departure, ruling out dependency unavailability. _[query_metrics c12]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 07:44:31 UTC, needs role `approver`

## Summary
The orders service experienced a memory spike from 175 MB to 502 MB starting at 11:28:50, with memory pressure warnings at 11:30:20. CPU, database pool, and dependencies remain normal, and no other service is affected, indicating an isolated resource exhaustion event in orders.

_Cost: 32789 tokens, 15 model calls, 13 tool calls, ₹0.4413, 14.5s_