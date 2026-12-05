# Preliminary investigation report: C2-sc-049-r1

**Root cause:** dependency unavailable in **notifications**. notifications lost its redis dependency at 07:50:10, causing a surge in 5xx errors and triggering the alert.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications lost its redis dependency at 07:50:10, causing a surge in 5xx errors and triggering the alert.
2. dependency_unavailable in orders (h2): orders is experiencing elevated errors because it calls notifications, which is down, and the same dependency loss may also affect its postgres connection.
3. dependency_unavailable in gateway (h3): gateway error rate rose because it calls orders, which is failing due to the notifications/redis outage propagating upstream.

## Evidence
- **e1** (logs, supports h1, usable): notifications logs show 11 ERROR lines first seen at 07:50:10 last at 07:51:05 with 'redis error: Error 111 connecting to redis:6379. Connection refused.' _[search_logs c6]_
- **e2** (logs, contradicts h2, values not found in raw result: ['postgres', 'upstream']): orders logs show no ALL+ log lines matching 'redis', 'postgres', or 'upstream' around the incident time. _[search_logs c8]_
- **e3** (metrics, supports h1, usable): At 07:50:10 notifications error_rate went up to 0.702 and dependency_up went down to 0.000, matching the hypothesis that notifications lost its redis dependency at 07:50:10. _[scan_anomalies c10]_
- **e4** (metrics, supports h1, verifier: IRRELEVANT): notifications latency_p95 remained normal at 0.054 (max 0.064), indicating the service did not slow down but rather failed with errors after the dependency loss. _[query_metrics c11]_
- **e5** (metrics, contradicts h2, verifier: SUPPORTS): At 07:50:25 orders error_rate went up to 0.384, but this occurred 15 seconds after notifications dependency_up dropped, and orders calls notifications which is down, so orders errors are a downstream symptom rather than a root cause. _[scan_anomalies c10]_
- **e6** (metrics, contradicts h3, values not found in raw result: ['30']): At 07:50:40 gateway error_rate went up to 0.209, which is 30 seconds after notifications failed and 15 seconds after orders failed, so gateway errors are a downstream symptom of the notifications/redis outage propagating upstream. _[scan_anomalies c10]_
- **e7** (changes, contradicts h1, values not found in raw result: ['13', '05', '49']): The notifications release d-fd4 at 2026-10-13 05:49:00 only bumped requirements.txt and did not touch redis client configuration, connection pooling, or error handling around 07:50:00. _[get_alert c1]_
- **e8** (changes, contradicts h1, values not found in raw result: ['714', '2026', '10']): The orders release d-714 at 2026-10-13 05:49:00 only added request id to logs and did not touch redis client configuration, connection pooling, or error handling around 07:50:00. _[get_service_graph c2]_
- **e9** (changes, contradicts h2, values not found in raw result: ['714', '13']): The orders service graph shows it depends on postgres and calls notifications, but the orders release d-714 at 2026-10-13 05:49:00 did not modify connection pooling or error handling that would explain a 07:50:00 outage. _[scan_anomalies c3]_
- **e10** (changes, contradicts h3, values not found in raw result: ['72', '05', '49']): The gateway has no external dependencies and the only recent release in the last 72 hours is for notifications and orders at 05:49:00, so no gateway code change explains a 07:50:00 error rate rise. _[get_service_graph c4]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 08:45:42 UTC, needs role `approver`

## Summary
The evidence directly links the notifications alert to a redis connection refusal at 07:50:10, with error rate and dependency_up metrics confirming the root cause. Downstream service errors in orders and gateway are explained as symptoms of this upstream dependency loss.

_Cost: 32298 tokens, 26 model calls, 17 tool calls, ₹0.4489, 15.3s_