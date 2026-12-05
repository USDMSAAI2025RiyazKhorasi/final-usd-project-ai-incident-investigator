# Preliminary investigation report: C0-sc-046-r1

**Root cause:** resource exhaustion in **payments**. payments CPU spiked to 0.934 causing worker heartbeat delays and high latency.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 4.00, calibrated 0.84

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments CPU spiked to 0.934 causing worker heartbeat delays and high latency.
2. dependency_unavailable in orders (h2): orders could be seen as failing because it calls payments, but the root cause is payments being slow.
3. code_change in payments (h3): the recent commit c31f9e0431 changed cart handling, but there is no direct evidence it caused the CPU spike.

## Evidence
- **e1** (single, supports h1, usable): At 10:43:35 payments latency_p95 departed from normal (0.123 to 1.92), the earliest payment-specific anomaly. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): At 10:44:00 payments cpu departed from normal (0.191 to 0.934), max 0.934. _[query_metrics c5]_
- **e3** (single, supports h1, usable): payments logs show 4x WARN 'worker heartbeat delayed 735ms (CPU starved)' from 10:44:35 to 10:45:50. _[search_logs c12]_
- **e4** (single, contradicts h2, usable): orders logs show 'gave up on payments after upstream timeout', confirming orders is a downstream symptom, not the root cause. _[search_logs c13]_
- **e5** (single, supports h1, usable): Alert HighLatency on payments fired at 10:45:34 UTC for payments p95 latency above 1s for 30s. _[get_alert c1]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 07:39:36 UTC, needs role `approver`

## Summary
The root cause is resource exhaustion in the payments service, where CPU spiked to 0.934 starting at 10:44:00, causing worker heartbeat delays and p95 latency to rise to 1.92s by 10:43:35. Other services like orders and inventory show errors and timeouts only because they call payments, making them symptoms rather than root causes. The recent code change in payments is not directly linked to the CPU spike by the available evidence.

_Cost: 33006 tokens, 16 model calls, 14 tool calls, ₹0.4213, 8.2s_