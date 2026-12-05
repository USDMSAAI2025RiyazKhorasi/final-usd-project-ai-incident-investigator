# Preliminary investigation report: C0-sc-047-r1

**Root cause:** dependency unavailable in **notifications**. notifications could not reach its redis dependency starting at 17:53:20, causing its own 5xx error rate to spike to 0.272.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 4.00, calibrated 0.82

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications could not reach its redis dependency starting at 17:53:20, causing its own 5xx error rate to spike to 0.272.
2. code_change in orders (h2): the most recent orders release at 10:51:00 or an earlier code change could have introduced a bug that caused orders to fail and propagate errors to notifications.
3. code_change in gateway (h3): the gateway release at 16:51:00 with commit 3f87b8fb66 could have introduced a regression that increased upstream error rates before the notification failure.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed notifications dependency_up departed from normal (down) at 17:53:20 with value 0.000, and notifications error_rate departed (up) at 17:53:20 with value 0.272. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics for notifications dependency_up confirmed normal 1.00, now 0.000, departed at 17:53:20. _[query_metrics c4]_
- **e3** (single, supports h1, usable): query_metrics for notifications error_rate confirmed normal 0.002, now 0.272, departed at 17:53:20. _[query_metrics c5]_
- **e4** (single, contradicts h2, usable): get_alert showed the alert fired at 17:53:59 on notifications, which is after the 17:53:20 departure of notifications dependency_up and error_rate, indicating the alert is a symptom of the earlier dependency failure. _[get_alert c1]_
- **e5** (single, contradicts h2, usable): get_service_graph shows orders calls notifications, so orders error_rate increase at 17:53:10 could be a downstream effect of notifications failing rather than the root cause. _[get_service_graph c2]_
- **e6** (single, contradicts h3, usable): query_metrics for orders error_rate showed departure at 17:53:10, but orders depends on postgres and calls notifications; without evidence of an orders-specific resource or database issue, the earlier timing is likely propagation from the same incident. _[query_metrics c6]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 07:40:18 UTC, needs role `approver`

## Summary
The notifications service experienced a dependency_up failure to redis at 17:53:20, which directly caused its error_rate to jump to 0.272 and triggered the HighErrorRate alert. Gateway and orders error rates rose slightly earlier but are likely downstream symptoms of the same incident propagating through the call graph. The most recent deploy to gateway at 16:51:00 is too early and unrelated to the specific dependency failure.

_Cost: 52431 tokens, 19 model calls, 7 tool calls, ₹0.6898, 12.3s_