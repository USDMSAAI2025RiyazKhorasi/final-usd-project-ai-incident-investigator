# Preliminary investigation report: C0-sc-043-r2

**Root cause:** resource exhaustion in **payments**. payments p95 latency spiked to 1.94s and CPU rose to 0.914 cores at 13:31:15 due to resource exhaustion, while its dependencies remained healthy.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 5.00, calibrated 0.83

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments p95 latency spiked to 1.94s and CPU rose to 0.914 cores at 13:31:15 due to resource exhaustion, while its dependencies remained healthy.
2. dependency_unavailable in orders (h2): orders could be slow because payments (a dependency it calls) became slow, but payments itself is the root cause since its dependency_up is 1.00 and the latency started in payments before orders.
3. dependency_unavailable in gateway (h3): gateway latency and error rate rose after orders, but gateway depends on nothing external and is only a symptom of orders/payments issues.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments latency_p95 departed at 13:30:55 (normal 0.150, now 1.94), before orders at 13:31:05 and gateway at 13:30:55. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics for payments latency_p95 confirmed max 1.96, min 0.136, departed at 13:30:55. _[query_metrics c4]_
- **e3** (single, supports h1, usable): query_metrics for payments cpu showed normal 0.167, now 0.914, max 0.914, min 0.141, departed at 13:31:15. _[query_metrics c23]_
- **e4** (single, supports h1, usable): query_metrics for payments dependency_up showed normal 1.00, now 1.00, max 1.00, min 1.00, no sustained departure, ruling out dependency_unavailable. _[query_metrics c6]_
- **e5** (single, contradicts h2, usable): orders latency_p95 departed at 13:31:05 (normal 0.071, now 1.65), which is after payments at 13:30:55, so orders is a downstream symptom. _[query_metrics c7]_
- **e6** (single, contradicts h3, usable): gateway latency_p95 departed at 13:30:55 (normal 0.111, now 1.50), but gateway depends on nothing external and is called by users directly; its error_rate only rose at 13:32:25 after orders, making it a symptom. _[query_metrics c16]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 07:37:46 UTC, needs role `approver`

## Summary
The payments service experienced a p95 latency spike to 1.94s starting at 13:30:55 and CPU exhaustion to 0.914 cores at 13:31:15, while its bank dependency remained up and its own error rate stayed low. This indicates an internal resource exhaustion issue in payments. Downstream services (orders, gateway) showed latency and error rate increases only after payments was already affected, confirming they are symptoms rather than root causes.

_Cost: 67851 tokens, 27 model calls, 25 tool calls, ₹0.8388, 8.3s_