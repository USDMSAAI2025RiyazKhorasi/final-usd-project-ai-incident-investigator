# Preliminary investigation report: C2-sc-049-r3

**Root cause:** dependency unavailable in **notifications**. notifications lost its redis dependency at 07:50:10, causing the 5xx surge and triggering downstream errors in orders and gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications lost its redis dependency at 07:50:10, causing the 5xx surge and triggering downstream errors in orders and gateway.
2. dependency_unavailable in orders (h2): orders may be experiencing a secondary issue (e.g., postgres or downstream call failures) that began at 07:50:25 and contributed to its own error rate increase.
3. dependency_unavailable in gateway (h3): gateway's error rate rise at 07:50:40 is likely a downstream symptom of orders and notifications failing, not an independent root cause.

## Evidence
- **e1** (logs, supports h1, usable): notifications logs show 11x ERROR first 07:50:10 last 07:51:05: redis error: Error 111 connecting to redis:6379. Connection refused. _[search_logs c5]_
- **e2** (logs, contradicts h2, verifier: IRRELEVANT): No ERROR+ log lines for orders matching 'notifications', so orders does not show downstream call errors to notifications. _[search_logs c6]_
- **e3** (logs, contradicts h3, verifier: IRRELEVANT): No ERROR+ log lines for gateway matching 'orders', so gateway does not show downstream call errors to orders. _[search_logs c7]_
- **e4** (logs, supports h2, verifier: INSUFFICIENT): orders logs show 3x ERROR first 07:50:45 last 07:51:10: POST /orders 500 76ms and 2x ERROR first 07:50:40 last 07:50:50: POST /orders/{id} 500 67ms, indicating orders had its own 500 errors starting at 07:50:40. _[search_logs c8]_
- **e5** (metrics, supports h1, usable): At 07:50:10 notifications error_rate went up to 0.702 and dependency_up went down to 0.000, which directly supports h1 that notifications lost its redis dependency. _[scan_anomalies c10]_
- **e6** (metrics, contradicts h2, verifier: IRRELEVANT): At 07:50:25 orders error_rate went up to 0.384, but c10 shows no resource or dependency departure for orders at that time, suggesting it is a downstream symptom rather than a secondary root cause. _[scan_anomalies c10]_
- **e7** (metrics, supports h1, verifier: IRRELEVANT): notifications cpu was 0.142 now versus normal 0.154 with max 0.191, showing no resource exhaustion, which is consistent with a dependency_unavailable rather than resource_exhaustion. _[query_metrics c11]_
- **e8** (metrics, supports h1, verifier: IRRELEVANT): notifications memory was 185 now versus normal 184 with max 194, showing no resource exhaustion, which is consistent with a dependency_unavailable rather than resource_exhaustion. _[query_metrics c12]_
- **e9** (changes, supports h1, usable): The service graph shows notifications depends on redis and is called by orders, confirming that a redis dependency loss in notifications would cause downstream errors in orders and gateway. _[get_service_graph c14]_
- **e10** (changes, contradicts h1, values not found in raw result: ['07', '50']): The only notifications release in the last 72 hours was at 2026-10-13 05:49:00 (commit 21c0cb885e), which is a dependency bump in requirements.txt and occurred well before the 07:50:10 incident window. _[list_deploys c15]_
- **e11** (changes, contradicts h2, values not found in raw result: ['07', '50', '25']): The only orders release in the last 72 hours was at 2026-10-13 05:49:00 (commit fb985a6312), which is a log feature and occurred well before the 07:50:25 incident window. _[list_deploys c16]_
- **e12** (changes, contradicts h1, verifier: IRRELEVANT): The commit diff for 21c0cb885e only changes requirements.txt with a dependency bump and contains no code or config changes related to redis connectivity or error handling. _[get_commit_diff c17]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 08:46:20 UTC, needs role `approver`

## Summary
The notifications service lost its redis dependency at 07:50:10, directly causing its 5xx surge and the observed high error rate on the alert. All other service errors are downstream symptoms, and no unaddressed contradictions overturn this root cause.

_Cost: 35443 tokens, 31 model calls, 17 tool calls, ₹0.4867, 18.8s_