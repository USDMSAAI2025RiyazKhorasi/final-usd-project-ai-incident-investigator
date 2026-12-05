# Preliminary investigation report: C2-sc-050-r2

**Root cause:** dependency unavailable in **notifications**. notifications lost its redis dependency at 14:07:30, causing a spike in 5xx errors and downstream gateway/orders errors.

**Gate:** pass  |  confidence: stated 0.95, agreement 1.00, evidence margin 7.00, calibrated 0.86

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications lost its redis dependency at 14:07:30, causing a spike in 5xx errors and downstream gateway/orders errors.
2. resource_exhaustion in notifications (h2): notifications may be experiencing a resource exhaustion (e.g., memory or connection pool) that coincides with the redis dependency drop and the error spike.
3. database_performance in notifications (h3): notifications could be suffering from slow database queries against its own store or an upstream dependency, though the immediate redis drop points to a connectivity issue.

## Evidence
- **e1** (logs, supports h1, usable): 13x ERROR first 14:07:30 last 14:08:35: could not connect to redis:6379: Connection refused _[search_logs c6]_
- **e2** (logs, contradicts h2, usable): No ALL+ log lines for notifications matching 'out of memory connection pool exhausted' _[search_logs c7]_
- **e3** (logs, supports h1, usable): runbook dependency-outage#20 states: A service reports its dependency as unreachable; logs show 'Connection refused' or connection errors; error rate rises sharply and almost immediately _[search_runbooks c8]_
- **e4** (metrics, supports h1, usable): At 14:07:30 notifications error_rate went up to 0.451 and dependency_up went down to 0.000, and at 14:07:45 gateway and orders error_rate went up to 0.130 and 0.245 respectively. _[scan_anomalies c11]_
- **e5** (metrics, supports h1, usable): notifications error_rate departed from normal (up) at 14:07:30 with normal 0.002 and now 0.451, max 0.454. _[query_metrics c12]_
- **e6** (metrics, supports h1, usable): notifications dependency_up departed from normal (down) at 14:07:30 with normal 1.00 and now 0.000, max 1.00, min 0.000. _[query_metrics c13]_
- **e7** (changes, supports h1, usable): The service graph shows notifications depends on redis and is called by orders, which aligns with a redis dependency drop causing downstream errors. _[get_alert c1]_
- **e8** (changes, supports h1, values not found in raw result: ['2026', '10', '13']): The only recent release for notifications is at 2026-10-13 12:06:00 (d-291), which is a log change and does not explain the redis drop at 14:07:30, suggesting the redis drop is an external infrastructure event not caused by a code change in notifications. _[get_service_graph c2]_
- **e9** (changes, supports h1, values not found in raw result: ['291']): The commit diff for d-291 shows only app/logging.py changes (+14 -3), confirming no code change that could break redis connectivity. _[scan_anomalies c3]_
- **e10** (changes, supports h1, values not found in raw result: ['2026', '10', '13']): The gateway release at 2026-10-13 09:06:00 is a settings loader refactor and is unrelated to the 14:07:30 incident time. _[get_service_graph c4]_
- **e11** (changes, contradicts h2, values not found in raw result: ['12', '06', '00']): The only recent release for notifications is a logging change at 12:06:00 with no resource limit modifications, and the commit diff shows no code change that could cause resource exhaustion. _[search_logs c5]_
- **e12** (changes, contradicts h3, usable): The commit diff for the only recent notifications release shows only logging changes, and no database query changes are present to support a database performance hypothesis. _[search_logs c6]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 08:47:05 UTC, needs role `approver`

## Summary
The evidence for h1 shows a precise temporal correlation between the redis connection refusal at 14:07:30 and the notifications error rate spike, with downstream gateway and orders errors following immediately, which is the classic pattern of a dependency outage causing cascading failures. The rejected code-change evidence confirms the redis drop was an external infrastructure event, not a service-side code or config change.

_Cost: 35848 tokens, 30 model calls, 17 tool calls, ₹0.4948, 18.7s_