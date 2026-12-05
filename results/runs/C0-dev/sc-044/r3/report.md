# Preliminary investigation report: C0-sc-044-r3

**Root cause:** resource exhaustion in **inventory**. Inventory's background job compaction caused CPU exhaustion, cascading to orders and payments latency.

**Gate:** pass  |  confidence: stated 0.82, agreement n/a, evidence margin 3.00, calibrated 0.80

## Hypotheses (ranked)
1. resource_exhaustion in inventory (h1): Inventory's background job compaction caused CPU exhaustion, cascading to orders and payments latency.
2. resource_exhaustion in payments (h2): Payments worker became CPU starved causing delayed heartbeats and high latency.
3. code_change in orders (h3): Orders dependency bump release at 19:08:00 introduced a regression causing slowness and 500 errors.

## Evidence
- **e1** (single, supports h1, usable): inventory cpu went up at 20:10:55 (normal 0.335, now 0.811). _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): inventory logs show background job compaction running with CPU above 80% from 20:11:00 to 20:14:10. _[search_logs c14]_
- **e3** (single, supports h1, usable): orders latency_p95 went up at 20:11:10 (normal 0.074, now 1.43). _[query_metrics c5]_
- **e4** (single, supports h1, usable): payments latency_p95 went up at 20:11:05 (normal 0.162, now 1.72). _[query_metrics c4]_
- **e5** (single, supports h2, usable): payments logs show worker heartbeat delayed 745ms (CPU starved) from 20:12:45 to 20:14:25. _[search_logs c12]_
- **e6** (single, contradicts h3, usable): orders release d-457 at 2026-10-11 19:08:00 is just a dependency bump with no functional change. _[list_deploys c10]_

## Proposed action
restart **inventory**  - status awaiting_approval, expires 07:38:46 UTC, needs role `approver`

## Summary
The earliest anomaly is inventory CPU rising at 20:10:55 due to a background job compaction, with logs confirming CPU above 80%. This cascaded to orders latency at 20:11:10 and payments latency at 20:11:05. Payments later showed CPU starvation (20:12:45), but that is a downstream symptom. The orders release was only a dependency bump and is unlikely to be the root cause.

_Cost: 44799 tokens, 18 model calls, 15 tool calls, ₹0.5979, 15.2s_