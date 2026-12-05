# Preliminary investigation report: C0-sc-041-r1

**Root cause:** resource exhaustion in **payments**. The payments service experienced CPU saturation and request queue depth pressure starting at 23:01:20 UTC, causing high latency and downstream timeouts that propagated to gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 4.00, calibrated 0.84

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): The payments service experienced CPU saturation and request queue depth pressure starting at 23:01:20 UTC, causing high latency and downstream timeouts that propagated to gateway.
2. dependency_unavailable in orders (h2): Orders showed high error_rate and latency after payments slowed, but this is a symptom of the payments issue, not the root cause.
3. code_change in gateway (h3): Gateway had a recent dependency bump deploy at 22:00:00, but the anomaly started in payments at 23:01:20, before any gateway-specific impact.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments latency_p95 went up at 23:01:20 and payments cpu went up at 23:02:05, before orders and gateway anomalies. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics for payments error_rate showed no sustained departure (normal 0.001, now 0.003), ruling out a general failure and pointing to performance degradation. _[query_metrics c6]_
- **e3** (single, supports h1, usable): query_metrics for payments dependency_up showed 1.00 with no departure, ruling out the bank external API being unavailable. _[query_metrics c7]_
- **e4** (single, supports h1, usable): search_logs for payments showed 12x WARN 'request queue depth 171 exceeds limit 200' from 23:01:45 to 23:04:35 and 1x WARN 'GC pause 476ms' at 23:03:10. _[search_logs c12]_
- **e5** (single, supports h1, usable): search_logs for orders showed 10x ERROR 'gave up on payments after upstream timeout' from 23:02:25 to 23:04:40, confirming payments is the upstream cause of the gateway alert. _[search_logs c15]_
- **e6** (single, contradicts h1, usable): get_commit_diff for gateway release d-792 showed only a chore dependency bump with no code change that would explain the payments-specific resource spike. _[get_commit_diff c11]_

## Open contradictions
- e6 against h1

## Proposed action
restart **payments**  - status awaiting_approval, expires 07:35:50 UTC, needs role `approver`

## Summary
The payments service was the first to show anomalies, with latency_p95 and CPU rising at 23:01:20 and 23:02:05 UTC. Its logs reveal queue depth pressure and a GC pause, while orders logs confirm upstream timeouts from payments. The gateway alert is a downstream symptom. No recent code or config change in payments explains the spike, so resource exhaustion is the most likely root cause.

_Cost: 68499 tokens, 24 model calls, 17 tool calls, ₹0.8575, 17.1s_