# Preliminary investigation report: C2-sc-048-r1

**Root cause:** dependency unavailable in **notifications**. notifications lost its redis dependency at 00:57:40, causing its own 5xx rate to spike and then propagate to orders and gateway.

**Gate:** pass  |  confidence: stated 0.95, agreement 1.00, evidence margin 2.00, calibrated 0.82

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications lost its redis dependency at 00:57:40, causing its own 5xx rate to spike and then propagate to orders and gateway.
2. dependency_unavailable in orders (h2): orders may be experiencing a secondary dependency issue (e.g., postgres or a downstream call failure) that started at 00:57:40 and contributed to its error rate increase.
3. dependency_unavailable in gateway (h3): gateway's error rate increase at 00:57:55 is a downstream symptom of orders and notifications failing, not an independent root cause.

## Evidence
- **e1** (logs, supports h1, usable): notifications had 13x ERROR 'could not connect to redis:6379: Connection refused' first at 00:57:40 and last at 00:58:45 _[search_logs c6]_
- **e2** (logs, supports h1, usable): orders had 5x WARN 'call to notifications failed with 503, retrying (attempt 2/3)' first at 00:57:55 and last at 00:58:35, showing downstream propagation from notifications _[search_logs c7]_
- **e3** (logs, supports h3, usable): orders had no primary errors and its 200 response logs continued through 00:58:50, while the notifications failure at 00:57:40 preceded the orders call failures at 00:57:55 _[search_logs c7]_
- **e4** (metrics, supports h1, usable): At 00:57:40, notifications dependency_up dropped to 0.000 (normal 1.00), and notifications error_rate rose to 0.273 (normal 0.002); at 00:57:40, orders error_rate rose to 0.146 (normal 0.002); at 00:57:55, gateway error_rate rose to 0.075 (normal 0.002). _[scan_anomalies c9]_
- **e5** (metrics, supports h1, verifier: IRRELEVANT): notifications cpu max was 0.313 with no sustained departure from normal (normal 0.261, now 0.264). _[query_metrics c10]_
- **e6** (metrics, supports h1, verifier: IRRELEVANT): notifications memory max was 211 with no sustained departure from normal (normal 203, now 201). _[query_metrics c11]_
- **e7** (metrics, supports h1, values not found in raw result: ['00', '57', '40']): notifications has no db_pool_in_use metric, so no connection pool spike occurred in notifications at 00:57:40. _[query_metrics c12]_
- **e8** (changes, contradicts h1, values not found in raw result: ['57', '40']): The only notifications release in the last 72 hours is d-075 at 2026-10-12 22:56:00, which is more than 5 hours before the incident at 00:57:40 and only changes app/logging.py to add request id to logs. _[list_deploys c14]_
- **e9** (changes, contradicts h2, values not found in raw result: ['57', '40']): The only orders release in the last 72 hours is d-373 at 2026-10-12 19:56:00, which is more than 5 hours before the incident at 00:57:40 and only changes app/handlers/cart.py to handle empty cart. _[list_deploys c14]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): Commit 34df2052c0 for notifications only modifies app/logging.py (+14 -3) and does not touch redis client configuration or connection handling. _[get_commit_diff c15]_
- **e11** (changes, contradicts h2, verifier: IRRELEVANT): Commit 22ab018a47 for orders only modifies app/handlers/cart.py (+9 -2) and does not touch database or query logic. _[get_commit_diff c16]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 08:44:46 UTC, needs role `approver`

## Summary
The evidence clearly shows notifications lost its redis dependency at 00:57:40, which directly caused its own 5xx spike and subsequently propagated errors to orders and gateway. No other hypothesis is supported by usable evidence, and the rejected items do not contradict this root cause.

_Cost: 38743 tokens, 29 model calls, 16 tool calls, ₹0.5390, 17.6s_