# Preliminary investigation report: C0-sc-054-r3

**Root cause:** resource exhaustion in **orders**. orders experienced a memory leak starting at 18:19:05 UTC, causing heap to climb to 480MB and triggering memory pressure warnings with 854ms GC pauses.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 4.00, calibrated 0.84

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders experienced a memory leak starting at 18:19:05 UTC, causing heap to climb to 480MB and triggering memory pressure warnings with 854ms GC pauses.
2. code_change in orders (h2): The Oct 14 dependency bump (commit c972058552) could have introduced a memory leak, though it is well before the anomaly and only changed requirements.txt.
3. dependency_unavailable in orders (h3): A slow or failing downstream call to payments, inventory, or notifications could cause orders to buffer responses and grow memory, but all downstream services show normal error rates and latency.

## Evidence
- **e1** (single, supports h1, usable): orders memory went up at 18:19:05 (normal 231, now 480), the earliest departure from normal. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): orders logs show 5x WARN memory pressure: heap at 422MB, pause 854ms from 18:22:05 to 18:23:50. _[search_logs c6]_
- **e3** (single, supports h1, usable): runbook memory-growth#39 states likely cause is a memory leak in the service (resource exhaustion). _[search_runbooks c17]_
- **e4** (single, contradicts h2, usable): list_deploys shows only one orders release in 72h at 2026-10-14 15:15:00, which is well before the 18:19:05 anomaly. _[list_deploys c4]_
- **e5** (single, contradicts h3, usable): payments error_rate is normal at 0.032 with no sustained departure from normal. _[query_metrics c11]_
- **e6** (single, contradicts h3, usable): inventory error_rate is normal at 0.002 with no sustained departure from normal. _[query_metrics c12]_
- **e7** (single, contradicts h3, usable): notifications error_rate is normal at 0.002 with no sustained departure from normal. _[query_metrics c13]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 07:45:47 UTC, needs role `approver`

## Summary
The earliest anomaly is orders memory at 18:19:05 UTC, climbing from 231MB to 480MB. Logs confirm memory pressure with 854ms GC pauses. All downstream services and database metrics are normal, and the only recent deploy was a dependency bump on Oct 14, which is too early to explain the sudden spike. The root cause is a memory leak in orders (resource exhaustion).

_Cost: 55861 tokens, 21 model calls, 19 tool calls, ₹0.7155, 13.8s_