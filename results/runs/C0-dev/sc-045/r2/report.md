# Preliminary investigation report: C0-sc-045-r2

**Root cause:** resource exhaustion in **payments**. The payments service experienced a CPU spike to 0.990 cores starting at 03:54:35, causing worker heartbeat delays due to CPU starvation and resulting in p95 latency rising to 1.97s.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 2.00, calibrated 0.80

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): The payments service experienced a CPU spike to 0.990 cores starting at 03:54:35, causing worker heartbeat delays due to CPU starvation and resulting in p95 latency rising to 1.97s.
2. code_change in payments (h2): The recent release d-8cd (commit 7eb814a0da) fixing empty cart could have introduced a CPU-intensive bug, though no direct evidence links it to the spike.
3. dependency_unavailable in orders (h3): Orders could be slow because payments is slow, but the root cause is payments, not orders.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments latency_p95 departed at 03:54:15 and payments cpu departed at 03:54:35 (normal 0.295, now 0.990). _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics for payments cpu showed normal 0.295, now 0.990, max 0.990, min 0.236, departed at 03:54:35. _[query_metrics c5]_
- **e3** (single, supports h1, usable): search_logs for payments WARN level found 4x 'worker heartbeat delayed 785ms (CPU starved)' first 03:55:20 last 03:56:35. _[search_logs c9]_
- **e4** (single, supports h1, usable): get_alert reported HighLatency on payments at 03:56:09 UTC with p95 latency above 1s for 30s. _[get_alert c1]_
- **e5** (single, contradicts h1, usable): query_metrics for payments db_query_p95 showed normal 0.015, now 0.015, max 0.020, min 0.012, no sustained departure, ruling out database_performance. _[query_metrics c12]_
- **e6** (single, contradicts h1, usable): query_metrics for payments dependency_up showed normal 1.00, now 1.00, max 1.00, min 1.00, no sustained departure, ruling out dependency_unavailable. _[query_metrics c6]_
- **e7** (single, contradicts h2, usable): query_metrics for orders latency_p95 showed departure at 03:54:55, which is after payments at 03:54:15, confirming orders is a downstream symptom. _[query_metrics c13]_
- **e8** (single, contradicts h2, usable): query_metrics for gateway latency_p95 showed departure at 03:55:25, after payments at 03:54:15, confirming gateway is a downstream symptom. _[query_metrics c15]_

## Open contradictions
- e5 against h1
- e6 against h1

## Proposed action
restart **payments**  - status awaiting_approval, expires 07:39:12 UTC, needs role `approver`

## Summary
The payments service is the root cause: its latency_p95 and cpu both departed from normal starting at 03:54:15/03:54:35, and logs confirm CPU starvation. The orders and gateway latency spikes are downstream effects. Database and dependency metrics are normal, and the recent code change has no direct evidence linking it to the resource spike.

_Cost: 51050 tokens, 18 model calls, 16 tool calls, ₹0.6686, 10.6s_