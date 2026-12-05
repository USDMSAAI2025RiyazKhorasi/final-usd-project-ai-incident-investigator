# Preliminary investigation report: C0-sc-050-r1

**Root cause:** dependency unavailable in **notifications**. notifications could not connect to its redis dependency starting at 14:07:30 UTC because redis:6379 returned Connection refused, causing its error rate to spike to 0.451 and triggering downstream errors in gateway and orders.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications could not connect to its redis dependency starting at 14:07:30 UTC because redis:6379 returned Connection refused, causing its error rate to spike to 0.451 and triggering downstream errors in gateway and orders.
2. code_change in orders (h2): orders might be failing because a recent code change in notifications broke the call path, but the deploy timestamp (12:06) predates the incident and logs point to redis connection failure instead.
3. resource_exhaustion in redis (h3): redis itself may be out of memory or CPU, but redis is not in the monitored service list and no metrics were queried for it; the direct evidence is the connection refused error in notifications.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed notifications dependency_up went down to 0.000 at 14:07:30 and error_rate went up to 0.451 at 14:07:30. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics for notifications dependency_up showed normal 1.00, now 0.000, departed at 14:07:30. _[query_metrics c4]_
- **e3** (single, supports h1, usable): search_logs for notifications with query 'redis' found 13x ERROR first 14:07:30 last 14:08:35: could not connect to redis:6379: Connection refused. _[search_logs c7]_
- **e4** (single, supports h1, usable): get_alert showed the HighErrorRate alert on notifications fired at 14:08:07 UTC for notifications 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e5** (single, contradicts h2, usable): list_deploys for notifications showed the only recent release was at 2026-10-13 12:06:00, which is well before the 14:07:30 incident time. _[list_deploys c6]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 07:41:58 UTC, needs role `approver`

## Summary
The notifications service depends on redis, and at 14:07:30 UTC its dependency_up dropped to 0.000 with logs showing 'could not connect to redis:6379: Connection refused'. This caused notifications error_rate to spike to 0.451, which then propagated to gateway and orders as downstream symptoms. The only recent deploy to notifications was at 12:06, ruling out a code or config change in notifications as the trigger.

_Cost: 19052 tokens, 11 model calls, 9 tool calls, ₹0.2600, 9.0s_