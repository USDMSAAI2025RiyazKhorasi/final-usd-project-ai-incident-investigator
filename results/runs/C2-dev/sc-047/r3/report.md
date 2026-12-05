# Preliminary investigation report: C2-sc-047-r3

**Root cause:** dependency unavailable in **notifications**. notifications lost its redis dependency (dependency_up dropped to 0.000), causing 5xx errors and cascading the high error rate observed in the alert.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 5.00, calibrated 0.85

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications lost its redis dependency (dependency_up dropped to 0.000), causing 5xx errors and cascading the high error rate observed in the alert.
2. dependency_unavailable in orders (h2): orders may be experiencing a secondary issue (e.g., postgres or downstream call failures) that contributed to its own error rate spike starting at 17:53:10, but this is likely a consequence of the upstream gateway or a related dependency problem.
3. dependency_unavailable in gateway (h3): gateway error rate rose first at 17:53:10, which could indicate an initial connectivity or upstream issue to orders, though the notifications dependency_up drop is the most direct and specific anomaly.

## Evidence
- **e1** (logs, supports h1, usable): 11x ERROR first 17:53:20 last 17:54:25: could not connect to redis:6379: Connection refused in notifications _[search_logs c5]_
- **e2** (logs, supports h1, usable): 1x WARN first 17:53:40 last 17:53:40: connection reset by peer while reading response (recovered) in notifications _[search_logs c7]_
- **e3** (metrics, supports h1, usable): scan_anomalies showed notifications dependency_up dropped to 0.000 at 17:53:20 while error_rate rose to 0.272 at the same time, matching the h1 claim of a redis dependency loss causing cascading errors. _[scan_anomalies c9]_
- **e4** (metrics, supports h1, verifier: IRRELEVANT): get_service_graph confirmed notifications depends on redis and is called by orders, establishing the dependency path for the h1 root cause. _[get_service_graph c10]_
- **e5** (metrics, supports h1, usable): query_metrics for notifications error_rate showed it departed from normal (up) at 17:53:20 to 0.272, consistent with the h1 timeline. _[query_metrics c11]_
- **e6** (metrics, contradicts h1, verifier: IRRELEVANT): query_metrics for notifications latency_p95 showed no sustained departure from normal (now 0.058, max 0.067), which contradicts the expectation that a redis dependency loss would cause high latency in notifications. _[query_metrics c12]_
- **e7** (metrics, supports h1, usable): query_metrics for notifications dependency_up showed it departed from normal (down) at 17:53:20 to 0.000, directly supporting the h1 claim of a redis dependency failure. _[query_metrics c13]_
- **e8** (changes, contradicts h1, verifier: IRRELEVANT): The only notifications release in the last 72 hours was at 2026-10-12 09:51:00 (d-8e4, commit b97284b065), which only modified app/handlers/cart.py to handle empty cart and did not touch any Redis or connection configuration. _[list_deploys c15]_
- **e9** (changes, contradicts h1, verifier: IRRELEVANT): The diff for commit b97284b065 shows only app/handlers/cart.py with +9 -2 lines, a fix for empty cart handling, with no Redis client initialization, connection pool, or config changes. _[get_commit_diff c16]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The only orders release in the last 72 hours was at 2026-10-12 10:51:00 (d-144, commit 8d3835ae88), a dependency bump with no Redis or connectivity changes. _[list_deploys c17]_
- **e11** (changes, supports h1, values not found in raw result: ['0.000']): The service graph shows notifications depends on redis, and the incident data shows dependency_up for notifications dropped to 0.000, which is consistent with a Redis connectivity loss. _[get_service_graph c14]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 08:44:29 UTC, needs role `approver`

## Summary
The evidence directly links a redis dependency_up drop to 0.000 and a concurrent error_rate spike in notifications at 17:53:20, with log errors confirming connection refused to redis:6379. The low p95 latency is explained by fast failures rather than slowness, so h1 is well supported and no further evidence is required.

_Cost: 37502 tokens, 31 model calls, 17 tool calls, ₹0.5171, 19.5s_