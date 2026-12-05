# Preliminary investigation report: C2-sc-049-r2

**Root cause:** dependency unavailable in **notifications**. notifications became unable to reach its redis dependency at 07:50:10, causing a spike in 5xx errors and cascading to orders and gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications became unable to reach its redis dependency at 07:50:10, causing a spike in 5xx errors and cascading to orders and gateway.
2. resource_exhaustion in notifications (h2): notifications may have exhausted a local resource (e.g., memory or connections) at the same time as the redis drop, but the dependency_up signal points to redis as the primary failure.
3. dependency_unavailable in orders (h3): orders error_rate rose at 07:50:25 because it could no longer reach notifications (or its own postgres), but the earlier notifications anomaly suggests notifications is the root cause.

## Evidence
- **e1** (logs, supports h1, values not found in raw result: ['11', '07', '50']): notifications logs show 11x ERROR first 07:50:10 last 07:51:05: redis error: Error 111 connecting to redis:6379. Connection refused, and 5x POST /sms 500 39ms and 2x POST /email 500 36ms starting at 07:50:10 and 07:50:15 respectively. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, usable): No ERROR+ log lines for notifications matching 'redis connection timeout 5xx OOM file descriptor', but the broader WARN search (c6) revealed the actual redis connection refused errors. _[search_logs c5]_
- **e3** (logs, supports h1, usable): 19 matching lines in 4 patterns for notifications: 11x ERROR first 07:50:10 last 07:51:05: redis error: Error 111 connecting to redis:6379. Connection refused, 5x POST /sms 500 39ms, 2x POST /email 500 36ms, and 1x WARN first 07:49:25 last 07:49:25: connection reset by peer while reading response (recovered). _[search_logs c6]_
- **e4** (logs, contradicts h1, values not found in raw result: ['07', '50', '40']): No ERROR+ log lines for orders matching 'timeout 5xx', but the broader ERROR search (c8) revealed orders errors starting at 07:50:40 and 07:50:45. _[search_logs c7]_
- **e5** (logs, supports h1, verifier: SUPPORTS): 5 matching lines in 2 patterns for orders: 3x ERROR first 07:50:45 last 07:51:10: POST /orders 500 76ms and 2x ERROR first 07:50:40 last 07:50:50: POST /orders/{id} 500 67ms. _[search_logs c8]_
- **e6** (metrics, supports h1, usable): At 07:50:10, notifications error_rate rose to 0.702 and dependency_up fell to 0.000, and at 07:50:25 orders error_rate rose to 0.384. _[scan_anomalies c10]_
- **e7** (metrics, supports h1, verifier: IRRELEVANT): notifications latency_p95 remained at 0.054 with no sustained departure, consistent with a dependency failure rather than local resource exhaustion. _[query_metrics c11]_
- **e8** (metrics, supports h1, verifier: IRRELEVANT): orders latency_p95 remained at 0.083 with no sustained departure, indicating the orders anomaly is due to downstream errors rather than local slowness. _[query_metrics c12]_
- **e9** (metrics, contradicts h2, usable): The earlier notifications anomaly at 07:50:10 with dependency_up at 0.000 points to redis as the primary failure, not a local resource exhaustion in notifications. _[scan_anomalies c10]_
- **e10** (metrics, contradicts h3, usable): The earlier notifications anomaly at 07:50:10 with dependency_up at 0.000 suggests notifications is the root cause, not orders being unable to reach its own postgres. _[scan_anomalies c10]_
- **e11** (changes, supports h1, verifier: INSUFFICIENT): The service graph shows notifications depends on redis and is called by orders, which aligns with a dependency_unavailable in notifications causing cascading errors to orders and gateway. _[get_alert c1]_
- **e12** (changes, supports h1, usable): The service graph shows orders calls notifications and depends on postgres, so a failure in notifications would propagate to orders and then to gateway. _[get_service_graph c14]_
- **e13** (changes, supports h1, verifier: IRRELEVANT): The only notifications release in the last 72 hours is d-fd4 at 2026-10-13 05:49:00, which is a dependency bump and could have affected redis client behavior. _[list_deploys c15]_
- **e14** (changes, supports h1, values not found in raw result: ['72', '714', '2026']): The only orders release in the last 72 hours is d-714 at 2026-10-13 05:49:00, which is a log change and is unlikely to be the root cause, reinforcing that notifications is the more likely source of the incident. _[get_commit_diff c17]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 08:46:02 UTC, needs role `approver`

## Summary
The notifications service logs and metrics show a precise dependency failure to redis at 07:50:10, which directly explains the 5xx spike and the subsequent cascading errors in orders and gateway. The open contradiction in e2 is resolved by the broader log search that found the actual redis connection refused errors, leaving no need for further evidence.

_Cost: 38696 tokens, 32 model calls, 17 tool calls, ₹0.5334, 20.1s_