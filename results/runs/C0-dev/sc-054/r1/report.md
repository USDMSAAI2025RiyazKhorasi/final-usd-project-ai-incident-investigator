# Preliminary investigation report: C0-sc-054-r1

**Root cause:** resource exhaustion in **orders**. orders memory rose from normal 231MB to 480MB starting at 18:19:05 UTC, with logs showing heap at 422MB and pause 854ms, indicating the service ran out of memory.

**Gate:** pass  |  confidence: stated 0.75, agreement n/a, evidence margin 2.00, calibrated 0.74

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders memory rose from normal 231MB to 480MB starting at 18:19:05 UTC, with logs showing heap at 422MB and pause 854ms, indicating the service ran out of memory.
2. config_change in orders (h2): The only recent deploy to orders was a dependency bump (commit c972058552) at 15:15:00 UTC, which could have introduced a memory regression.
3. code_change in orders (h3): The dependency bump commit c972058552 could have changed code behavior leading to higher memory usage.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed orders memory departed from normal at 18:19:05 (normal 231, now 480) and latency_p95 at 18:21:00 (normal 0.073, now 0.170). _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): query_metrics confirmed orders memory is now 480MB with max 480 and min 227, departed at 18:19:05. _[query_metrics c3]_
- **e3** (single, supports h1, usable): search_logs found 5x WARN memory pressure: heap at 422MB, pause 854ms from 18:22:05 to 18:23:50. _[search_logs c7]_
- **e4** (single, supports h2, usable): list_deploys showed one orders release d-ea8 at 2026-10-14 15:15:00 (commit c972058552) which was a dependency bump. _[list_deploys c5]_
- **e5** (single, contradicts h3, usable): payments memory is normal at 217MB (normal 207, now 217), ruling out payments as the source of memory pressure. _[query_metrics c10]_
- **e6** (single, contradicts h3, usable): inventory memory is normal at 168MB (normal 175, now 168), ruling out inventory as the source of memory pressure. _[query_metrics c11]_
- **e7** (single, contradicts h3, usable): notifications memory is normal at 192MB (normal 193, now 192), ruling out notifications as the source of memory pressure. _[query_metrics c12]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 07:45:18 UTC, needs role `approver`

## Summary
The HighMemory alert on orders fired at 18:23:21 UTC because orders memory climbed to 480MB (normal 231MB) starting at 18:19:05. No other service shows memory or resource anomalies, and downstream services (payments, inventory, notifications) are all within normal memory ranges. The only recent change was a dependency bump at 15:15:00 UTC. The root cause is resource exhaustion within orders itself, likely triggered by the dependency update or an in-memory leak, with no evidence of external dependency failure or database performance issues.

_Cost: 54920 tokens, 23 model calls, 21 tool calls, ₹0.6925, 12.5s_