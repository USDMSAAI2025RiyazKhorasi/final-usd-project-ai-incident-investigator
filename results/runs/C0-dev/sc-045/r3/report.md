# Preliminary investigation report: C0-sc-045-r3

**Root cause:** resource exhaustion in **payments**. payments CPU saturated to 0.990 cores with normal request rate, causing worker heartbeat delays and p95 latency spike to 1.97s.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 3.00, calibrated 0.83

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments CPU saturated to 0.990 cores with normal request rate, causing worker heartbeat delays and p95 latency spike to 1.97s.
2. dependency_unavailable in orders (h2): orders experienced upstream timeout calling payments after 5000ms, but this is a symptom of the payments latency, not the root cause.
3. code_change in payments (h3): the recent payments release d-8cd (fix: handle empty cart) could have introduced inefficient code, but the diff is only 7 lines and no other metrics support a code bug.

## Evidence
- **e1** (single, supports h1, usable): 03:54:15 payments latency_p95 went up to 1.97 (normal 0.162), then 03:54:35 payments cpu went up to 0.990 (normal 0.295). _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): payments logs show 4x WARN 'worker heartbeat delayed 785ms (CPU starved)' from 03:55:20 to 03:56:35. _[search_logs c12]_
- **e3** (single, supports h1, usable): payments request_rate is normal at 23.40 (normal 20.63), indicating the CPU spike is not traffic-driven. _[query_metrics c17]_
- **e4** (single, contradicts h1, usable): payments db_query_p95 is normal at 0.015s (normal 0.015), ruling out database performance as the cause. _[query_metrics c15]_
- **e5** (single, supports h1, usable): Alert HighLatency fired on payments at 03:56:09 UTC for p95 latency above 1s for 30s. _[get_alert c1]_

## Open contradictions
- e4 against h1

## Proposed action
restart **payments**  - status awaiting_approval, expires 07:39:28 UTC, needs role `approver`

## Summary
The payments service experienced a CPU saturation event starting at 03:54:15 UTC, with p95 latency rising to 1.97s and CPU reaching 0.990 cores while request rate remained normal. Log evidence confirms 'worker heartbeat delayed 785ms (CPU starved)'. This is a resource_exhaustion issue in payments, not a code or config change, as the recent commit is a minor 7-line fix and database metrics are normal. Downstream services (orders, gateway) show only symptoms (timeouts, latency) from calling the slow payments service.

_Cost: 67070 tokens, 25 model calls, 18 tool calls, ₹0.8425, 16.4s_