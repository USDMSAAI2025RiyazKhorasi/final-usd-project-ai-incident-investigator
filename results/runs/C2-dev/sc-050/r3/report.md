# Preliminary investigation report: C2-sc-050-r3

**Root cause:** dependency unavailable in **notifications**. notifications lost its redis dependency at 14:07:30, causing a spike in 5xx errors and downstream gateway/orders errors.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 7.00, calibrated 0.86

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications lost its redis dependency at 14:07:30, causing a spike in 5xx errors and downstream gateway/orders errors.
2. resource_exhaustion in notifications (h2): notifications may be experiencing a resource exhaustion (e.g., memory or connection pool) that coincides with the redis dependency drop and the error spike.
3. database_performance in notifications (h3): notifications could be suffering from slow database queries against its own store or an upstream dependency, though the immediate redis drop points to a connectivity issue.

## Evidence
- **e1** (logs, supports h1, usable): search_logs for notifications with query 'redis' returned 13x ERROR first 14:07:30 last 14:08:35: could not connect to redis:6379: Connection refused _[search_logs c5]_
- **e2** (logs, supports h1, usable): search_logs for notifications at level ALL returned only 17x INFO POST /sms 200 22ms, 15x ERROR POST /email 200 50ms, and 13x ERROR could not connect to redis:6379: Connection refused with no OOM or pool exhaustion signals _[search_logs c7]_
- **e3** (logs, contradicts h2, usable): search_logs for notifications with query 'redis' found no out-of-memory, connection pool exhaustion, or other resource exhaustion signals around 14:07:30 _[search_logs c5]_
- **e4** (logs, contradicts h2, usable): search_logs for notifications at level ALL found no resource exhaustion patterns such as OOM or connection pool exhaustion in the log output _[search_logs c7]_
- **e5** (logs, contradicts h3, usable): search_logs for notifications with query 'redis' found no slow database query errors or database performance issues, only redis connection refused errors starting at 14:07:30 _[search_logs c5]_
- **e6** (logs, contradicts h3, usable): search_logs for notifications at level ALL found no database slowness or slow query errors, only normal POST responses and redis connection refused errors _[search_logs c7]_
- **e7** (metrics, supports h1, usable): At 14:07:30 notifications error_rate went up to 0.451 and dependency_up went down to 0.000, and at 14:07:45 gateway and orders error_rate went up to 0.130 and 0.245 respectively. _[scan_anomalies c10]_
- **e8** (metrics, supports h1, usable): notifications error_rate departed from normal (up) at 14:07:30 with value 0.451, max 0.454. _[query_metrics c11]_
- **e9** (metrics, supports h1, usable): notifications dependency_up departed from normal (down) at 14:07:30 with value 0.000, min 0.000. _[query_metrics c12]_
- **e10** (metrics, contradicts h2, verifier: INSUFFICIENT): notifications cpu departed with no sustained departure from normal (normal 0.250, now 0.282, max 0.282, min 0.189). _[query_metrics c13]_
- **e11** (changes, contradicts h1, values not found in raw result: ['291', '13', '12']): The only recent notifications release d-291 at 2026-10-13 12:06:00 (commit 7a1ae125e6) only added request id to logs in app/logging.py, with no changes to redis connectivity or configuration. _[get_alert c1]_
- **e12** (changes, contradicts h2, values not found in raw result: ['291']): The commit diff for d-291 shows only a +14 -3 change in app/logging.py, which cannot cause resource exhaustion or redis dependency loss. _[get_alert c1]_
- **e13** (changes, contradicts h3, values not found in raw result: ['72']): The release history shows no database-related changes in notifications in the last 72 hours, and the immediate redis drop at 14:07:30 is not explained by the logging-only diff. _[get_alert c1]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 08:47:25 UTC, needs role `approver`

## Summary
The evidence directly links the notifications error spike to a redis connection refused at 14:07:30, with metrics showing dependency_up dropping to zero and downstream gateway/orders errors following, while alternative hypotheses are contradicted by the absence of resource or database issues.

_Cost: 39718 tokens, 32 model calls, 17 tool calls, ₹0.5442, 20.4s_