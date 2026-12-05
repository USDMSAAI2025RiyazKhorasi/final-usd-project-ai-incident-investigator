# Preliminary investigation report: C2-sc-048-r3

**Root cause:** dependency unavailable in **notifications**. notifications itself is failing because its redis dependency is down (dependency_up dropped to 0), which also explains the notifications error_rate spike and the orders error_rate increase.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h2): notifications itself is failing because its redis dependency is down (dependency_up dropped to 0), which also explains the notifications error_rate spike and the orders error_rate increase.
2. dependency_unavailable in orders (h1): orders is failing because its downstream dependency notifications (or redis) became unavailable, causing orders to error and propagate errors to gateway and notifications.
3. resource_exhaustion in orders (h3): orders is experiencing resource exhaustion (e.g., database connection pool or memory) due to a load spike or leak, leading to elevated error rates and downstream impact on gateway and notifications.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['call to notifications failed with 503, retrying (attempt 2/3)', 'POST /orders 500 80ms', '5']): orders logs show 5x WARN of 'call to notifications failed with 503, retrying (attempt 2/3)' from 00:57:55 to 00:58:35 and 2x ERROR of 'POST /orders 500 80ms' from 00:57:45 to 00:58:00, but no connection pool exhaustion or redis/postgres connectivity failures were found in orders. _[search_logs c5]_
- **e2** (logs, supports h2, values not found in raw result: ['could not connect to redis:6379: Connection refused', '40']): notifications logs show 13x ERROR of 'could not connect to redis:6379: Connection refused' from 00:57:40 to 00:58:45, which started before the orders errors and explains the notifications error_rate spike and the orders error_rate increase. _[search_logs c6]_
- **e3** (logs, contradicts h3, verifier: IRRELEVANT): orders logs show no resource exhaustion patterns such as connection pool or memory errors; the only resource-related log is a config reload skipped at 00:57:20 with no changes. _[search_logs c7]_
- **e4** (logs, supports h1, usable): gateway logs show 4x WARN of 'call to orders failed with 503, retrying (attempt 2/3)' from 00:57:55 to 00:58:35, which is a downstream symptom of orders failing due to notifications being down. _[search_logs c8]_
- **e5** (metrics, contradicts h1, verifier: SUPPORTS): At 00:57:40 orders error_rate went up to 0.146 and notifications error_rate went up to 0.273 simultaneously, but notifications dependency_up dropped to 0.000 at the same time, which is inconsistent with orders failing first due to a downstream notifications dependency. _[scan_anomalies c10]_
- **e6** (metrics, supports h2, usable): At 00:57:40 notifications error_rate went up to 0.273 and notifications dependency_up went down to 0.000, and at 00:57:55 gateway error_rate went up to 0.075, matching the pattern where notifications failure propagates to gateway via orders. _[scan_anomalies c10]_
- **e7** (metrics, contradicts h3, values not found in raw result: ['264']): orders cpu was normal with max 0.259 and min 0.174, and orders memory was normal with max 264 and min 241, showing no resource exhaustion during the incident window. _[query_metrics c11]_
- **e8** (metrics, contradicts h3, values not found in raw result: ['5.20', '2.66']): orders db_pool_in_use was normal with max 5.20 and min 2.66, and from c13 orders latency_p95 was not reported as anomalous, so there is no evidence of resource exhaustion or query slowness in orders. _[query_metrics c12]_
- **e9** (metrics, supports h2, values not found in raw result: ['00', '57', '40']): The service graph shows notifications depends on redis, and at 00:57:40 notifications dependency_up dropped to 0.000, which aligns with a redis dependency failure being the root cause. _[get_service_graph c9]_
- **e10** (changes, supports h1, verifier: IRRELEVANT): The service graph shows orders calls notifications and depends on postgres, so if notifications (or redis) became unavailable, orders would error and propagate to gateway and notifications. _[get_alert c1]_
- **e11** (changes, supports h1, values not found in raw result: ['373', '2026', '10']): orders release d-373 at 2026-10-12 19:56:00 is the only recent deploy for orders, and notifications release d-075 at 2026-10-12 22:56:00 is the only recent deploy for notifications. _[get_service_graph c2]_
- **e12** (changes, supports h1, values not found in raw result: ['12', '18']): gateway release d-c3a at 2026-10-12 18:56:00 is the only recent deploy for gateway, which is before the incident window. _[scan_anomalies c3]_
- **e13** (changes, supports h2, usable): The service graph shows notifications depends on redis and is called by orders, so if notifications' redis is down, notifications would fail and cause orders to error. _[get_service_graph c4]_
- **e14** (changes, supports h2, values not found in raw result: ['feat: add request id to logs', '075', '2026']): notifications release d-075 at 2026-10-12 22:56:00 is the only recent deploy for notifications, and the commit message is 'feat: add request id to logs' which could affect redis client usage or error handling. _[search_logs c5]_
- **e15** (changes, contradicts h3, values not found in raw result: ['fix: handle empty cart', '373', '19']): No recent deploy for orders shows a resource exhaustion change; the only orders release d-373 at 2026-10-12 19:56:00 is a 'fix: handle empty cart' which is unlikely to cause resource exhaustion. _[search_logs c6]_
- **e16** (metrics, supports h2, usable): notifications dependency_up dropped to 0.000 at 00:57:40, departing from normal (down). _[query_metrics c18]_
- **e17** (metrics, supports h2, usable): notifications error_rate departed from normal (up) at 00:57:40, with now 0.273 and max 0.274. _[query_metrics c19]_
- **e18** (metrics, contradicts h1, verifier: SUPPORTS): orders error_rate departed from normal (up) at 00:57:40, the same time as notifications, not before it. _[query_metrics c20]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 08:45:26 UTC, needs role `approver`

## Summary
The notifications service's own dependency_up to redis dropped to 0.000 at 00:57:40, and its error_rate spiked to 0.273 simultaneously, which is the earliest anomaly and directly explains the alert on notifications 5xx ratio. The orders errors and gateway errors are downstream symptoms of notifications failing, not the root cause.

_Cost: 46093 tokens, 35 model calls, 20 tool calls, ₹0.6436, 21.9s_