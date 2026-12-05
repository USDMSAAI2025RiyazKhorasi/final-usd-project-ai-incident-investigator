# Preliminary investigation report: C0-sc-045-r1

**Root cause:** resource exhaustion in **payments**. payments experienced a CPU spike to 0.99 cores starting at 03:54:35, with worker heartbeat delays of 785ms due to CPU starvation, causing p95 latency to rise to 1.97s and downstream orders to time out after 5000ms.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 3.00, calibrated 0.83

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments experienced a CPU spike to 0.99 cores starting at 03:54:35, with worker heartbeat delays of 785ms due to CPU starvation, causing p95 latency to rise to 1.97s and downstream orders to time out after 5000ms.
2. dependency_unavailable in orders (h2): orders error rate rose to 0.108 and it logged upstream timeout calling payments after 5000ms, but this is a downstream symptom of payments CPU exhaustion.
3. database_performance in inventory (h3): inventory showed slow postgres responses of 596ms starting at 03:53:50, but this is unrelated noise as it is off the call path to the alerting service and started before the incident.

## Evidence
- **e1** (single, supports h1, usable): At 03:54:15 payments latency_p95 went up to 1.97 (normal 0.162), and at 03:54:35 payments cpu went up to 0.990 (normal 0.295). _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): payments logs show 4x WARN 'worker heartbeat delayed 785ms (CPU starved)' from 03:55:20 to 03:56:35. _[search_logs c21]_
- **e3** (single, contradicts h2, usable): orders latency_p95 went up to 2.02 at 03:54:55, but this is downstream of payments and not the root cause. _[query_metrics c10]_
- **e4** (single, contradicts h2, usable): orders logs show 4x ERROR 'upstream timeout calling payments after 5000ms' from 03:56:00, confirming payments is the upstream failure. _[search_logs c22]_
- **e5** (single, contradicts h3, usable): inventory showed slow postgres responses of 596ms starting at 03:53:50, but this is off the call path and started before the incident. _[search_logs c24]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 07:39:01 UTC, needs role `approver`

## Summary
The root cause is resource exhaustion in the payments service, which saw its CPU spike to 0.99 cores at 03:54:35 and worker heartbeats delayed by 785ms due to CPU starvation, driving p95 latency to 1.97s. This caused orders to time out after 5000ms and gateway to error out, but those are downstream symptoms. No recent code or config changes explain the CPU spike, and inventory's slow postgres is unrelated noise.

_Cost: 70906 tokens, 27 model calls, 24 tool calls, ₹0.8746, 15.0s_