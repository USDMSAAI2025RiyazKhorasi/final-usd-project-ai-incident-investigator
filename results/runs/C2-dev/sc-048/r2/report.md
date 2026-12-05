# Preliminary investigation report: C2-sc-048-r2

**Root cause:** dependency unavailable in **notifications**. notifications failed because its Redis dependency became unavailable, causing the 5xx spike and the observed dependency_up drop to 0.000.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications failed because its Redis dependency became unavailable, causing the 5xx spike and the observed dependency_up drop to 0.000.
2. dependency_unavailable in orders (h2): orders error_rate rose at the same time as notifications dependency_up dropped, suggesting orders may also be failing because it calls the now-down notifications service, but the root cause is the notifications/Redis failure.
3. dependency_unavailable in gateway (h3): gateway error_rate increased at 00:57:55 because it calls orders, which in turn calls the failing notifications service, so gateway is a downstream symptom of the same root cause.

## Evidence
- **e1** (logs, supports h1, usable): notifications logs show 13 ERROR lines with 'could not connect to redis:6379: Connection refused' from first 00:57:40 to last 00:58:45. _[search_logs c6]_
- **e2** (logs, supports h1, verifier: IRRELEVANT): No WARN+ log lines for notifications matching 'redis connection error timeout circuit breaker', but the ALL-level search in c6 found the Redis connection refused errors. _[search_logs c5]_
- **e3** (logs, contradicts h2, verifier: IRRELEVANT): No WARN+ log lines for orders matching 'notification timeout', so there is no direct log evidence in orders of errors caused by the failing notifications service. _[search_logs c8]_
- **e4** (metrics, supports h1, usable): At 00:57:40 notifications dependency_up dropped to 0.000 (normal 1.00), and at the same time notifications error_rate rose to 0.273 (normal 0.002), supporting the hypothesis that notifications failed because its Redis dependency became unavailable. _[scan_anomalies c10]_
- **e5** (metrics, contradicts h2, verifier: SUPPORTS): At 00:57:40 orders error_rate rose to 0.146 (normal 0.002), but the same timestamp as notifications dependency_up drop suggests orders may be failing because it calls the now-down notifications service, which is consistent with h2 being a downstream symptom rather than the root cause. _[scan_anomalies c10]_
- **e6** (metrics, contradicts h3, verifier: SUPPORTS): At 00:57:55 gateway error_rate rose to 0.075 (normal 0.002), which is 15 seconds after the notifications/orders failures, indicating gateway is a downstream symptom of the same root cause and not the root cause itself. _[scan_anomalies c10]_
- **e7** (changes, supports h1, usable): The service graph shows notifications depends on redis and is called by orders, which is consistent with a dependency_unavailable root cause in notifications. _[get_service_graph c14]_
- **e8** (changes, contradicts h1, values not found in raw result: ['11', '57']): The only notifications release in the last 72 hours was at 2026-10-12 22:56:00 (d-075), which is more than 11 hours before the incident at 00:57:00, and the commit only added request id to logs in app/logging.py with no Redis-related changes. _[list_deploys c15]_
- **e9** (changes, contradicts h1, values not found in raw result: ['57']): The only orders release in the last 72 hours was at 2026-10-12 19:56:00 (d-373), which is more than 5 hours before the incident at 00:57:00, and the commit only fixed empty cart handling with no changes to the notifications call path or Redis dependency. _[list_deploys c16]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The diff for commit 34df2052c0 only modified app/logging.py to add request id to logs (+14 -3), with no changes to Redis connection logic or how notifications is called. _[get_commit_diff c17]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 08:45:04 UTC, needs role `approver`

## Summary
The notifications service logs and metrics directly show a Redis connection refusal at the incident start, and the service graph confirms the dependency, making h1 the only root cause supported by direct evidence while h2 and h3 are downstream symptoms.

_Cost: 33972 tokens, 29 model calls, 17 tool calls, ₹0.4701, 17.9s_