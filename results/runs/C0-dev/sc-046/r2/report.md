# Preliminary investigation report: C0-sc-046-r2

**Root cause:** code change in **payments**. The payments service's recent code change in app/handlers/cart.py (release d-68a at 05:41:00) introduced a performance regression causing CPU saturation and p95 latency to spike to 1.92s starting at 10:43:35.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 7.00, calibrated 0.83

## Hypotheses (ranked)
1. code_change in payments (h1): The payments service's recent code change in app/handlers/cart.py (release d-68a at 05:41:00) introduced a performance regression causing CPU saturation and p95 latency to spike to 1.92s starting at 10:43:35.
2. resource_exhaustion in payments (h2): High CPU (0.934) could indicate resource exhaustion, but memory and db_pool are normal and the only recent change is the code commit, making this less likely.
3. dependency_unavailable in orders (h3): Orders latency rose after payments, but this is a symptom of payments being slow; orders itself has no independent dependency failure.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments latency_p95 departed at 10:43:35, the earliest among all services, before orders and gateway. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): list_deploys showed the most recent payments release d-68a at 2026-10-12 05:41:00 by dev.patel with commit c31f9e0431 changing app/handlers/cart.py. _[list_deploys c3]_
- **e3** (single, supports h1, usable): query_metrics for payments latency_p95 showed normal 0.123 now 1.92, departed at 10:43:35. _[query_metrics c7]_
- **e4** (single, supports h1, usable): query_metrics for payments dependency_up showed normal 1.00 with no departure, ruling out dependency unavailability. _[query_metrics c12]_
- **e5** (single, supports h1, usable): query_metrics for payments db_query_p95 showed normal 0.017 with no sustained departure, ruling out database performance issues. _[query_metrics c11]_
- **e6** (single, supports h1, usable): search_logs for payments at WARN level found 4x 'worker heartbeat delayed 735ms (CPU starved)' from 10:44:35 to 10:45:50. _[search_logs c13]_
- **e7** (single, supports h1, usable): query_metrics for orders latency_p95 showed it departed at 10:43:55, after payments, confirming payments is upstream and the root cause. _[query_metrics c15]_

## Proposed action
rollback **payments** {'to_deploy': 'd-517'} - status awaiting_approval, expires 07:39:49 UTC, needs role `approver`

## Summary
The HighLatency alert on payments originated from a code change in the payments service (commit c31f9e0431, release d-68a at 05:41:00) that modified app/handlers/cart.py. This change caused CPU saturation (0.934 cores) and p95 latency to spike to 1.92s starting at 10:43:35, with no corresponding database or dependency issues. Orders and gateway later showed latency and error increases as downstream symptoms.

_Cost: 52167 tokens, 19 model calls, 17 tool calls, ₹0.6718, 12.6s_