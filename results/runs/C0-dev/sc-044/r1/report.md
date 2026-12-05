# Preliminary investigation report: C0-sc-044-r1

**Root cause:** resource exhaustion in **inventory**. Inventory's background job compaction ran and consumed CPU above 80%, causing resource exhaustion.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 4.00, calibrated 0.84

## Hypotheses (ranked)
1. resource_exhaustion in inventory (h1): Inventory's background job compaction ran and consumed CPU above 80%, causing resource exhaustion.
2. code_change in orders (h2): Orders release d-457 at 19:08 bumped dependencies and could have altered call patterns to inventory and payments.
3. dependency_unavailable in payments (h3): Payments depends on bank and its latency_p95 rose at 20:11:05, but dependency_up is normal so this is unlikely.

## Evidence
- **e1** (single, supports h1, usable): inventory cpu departed from normal (up) at 20:10:55 with normal 0.335 now 0.811 max 0.879 min 0.264. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): inventory logs show 7x WARN 'background job compaction running; CPU above 80%' from first 20:11:00 to last 20:14:10. _[search_logs c21]_
- **e3** (single, supports h1, usable): inventory latency_p95 normal 0.068 now 0.067 max 0.079 min 0.052 with no sustained departure, consistent with runbook note that background jobs can raise CPU without user-facing slowness in the same service. _[query_metrics c15]_
- **e4** (single, contradicts h2, usable): orders latency_p95 departed at 20:11:10 which is after inventory cpu at 20:10:55, and orders calls inventory so the slowness propagates downstream. _[get_service_graph c3]_
- **e5** (single, contradicts h3, usable): payments latency_p95 departed at 20:11:05 but payments has no service calls and its dependency_up is normal 1.00, so it is a symptom not the root cause. _[get_alert c1]_

## Proposed action
restart **inventory**  - status awaiting_approval, expires 07:38:18 UTC, needs role `approver`

## Summary
The earliest anomaly is inventory CPU rising at 20:10:55, and log warnings confirm a background job compaction is running with CPU above 80%. This is a resource_exhaustion issue in inventory. The payments HighLatency alert is a downstream symptom because orders calls payments and is itself slowed by the inventory CPU pressure. Inventory latency remains normal, which aligns with the runbook guidance that background jobs can spike CPU without immediate user-facing slowness in the same service.

_Cost: 87296 tokens, 25 model calls, 23 tool calls, ₹1.1208, 15.8s_