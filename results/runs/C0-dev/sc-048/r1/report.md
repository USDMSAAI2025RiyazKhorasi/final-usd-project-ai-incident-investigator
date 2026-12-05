# Preliminary investigation report: C0-sc-048-r1

**Root cause:** dependency unavailable in **notifications**. The notifications service cannot reach its redis dependency (connection refused on redis:6379), causing it to fail and propagate errors to orders.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): The notifications service cannot reach its redis dependency (connection refused on redis:6379), causing it to fail and propagate errors to orders.
2. code_change in orders (h2): The orders service error_rate spiked at the same time, but this is likely due to calling the failing notifications service rather than a direct code change.
3. dependency_unavailable in gateway (h3): Gateway error_rate also rose later, but this is a downstream symptom of the orders/notifications failure path.

## Evidence
- **e1** (single, supports h1, usable): At 00:57:40, notifications dependency_up departed from normal (1.00) down to 0.000, while notifications error_rate went up to 0.273. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): notifications dependency_up is 0.000 with max 1.00 and min 0.000, departed at 00:57:40. _[query_metrics c5]_
- **e3** (single, supports h1, usable): 13x ERROR log lines from 00:57:40 to 00:58:45 show 'could not connect to redis:6379: Connection refused'. _[search_logs c11]_
- **e4** (single, supports h1, usable): Alert HighErrorRate on notifications fired at 00:58:20 UTC for notifications 5xx ratio above 5% for 30s. _[get_alert c1]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 07:40:57 UTC, needs role `approver`

## Summary
The root cause is that the notifications service lost connectivity to its redis dependency at 00:57:40 UTC, as shown by dependency_up dropping to 0.000 and error logs showing 'Connection refused'. This caused notifications to fail, which in turn raised the error rate on orders (which calls notifications) and eventually triggered the alert on notifications. No recent code or config change in notifications is responsible; the commit only added request IDs to logs.

_Cost: 29736 tokens, 14 model calls, 12 tool calls, ₹0.3940, 8.1s_