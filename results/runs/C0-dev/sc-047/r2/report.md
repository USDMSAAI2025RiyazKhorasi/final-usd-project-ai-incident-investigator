# Preliminary investigation report: C0-sc-047-r2

**Root cause:** dependency unavailable in **notifications**. The notifications service cannot reach its redis dependency because redis:6379 is refusing connections, causing dependency_up to drop to 0.000 and error_rate to spike to 0.272 at 17:53:20.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): The notifications service cannot reach its redis dependency because redis:6379 is refusing connections, causing dependency_up to drop to 0.000 and error_rate to spike to 0.272 at 17:53:20.
2. code_change in orders (h2): Orders had a deploy at 10:51:00 and its error_rate rose at 17:53:10, but no specific error pattern in logs links it to the notifications failure.
3. dependency_unavailable in gateway (h3): Gateway error_rate rose at 17:53:10, but it is upstream of orders and the alert is on notifications; gateway issues are likely a downstream symptom of orders/notifications problems.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed notifications dependency_up went down to 0.000 at 17:53:20 and notifications error_rate went up to 0.272 at 17:53:20. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): query_metrics for notifications dependency_up returned 0.000 with departure at 17:53:20. _[query_metrics c3]_
- **e3** (single, supports h1, usable): search_logs for notifications showed 11x ERROR 'could not connect to redis:6379: Connection refused' first seen at 17:53:20 last at 17:54:25. _[search_logs c8]_
- **e4** (single, supports h1, usable): query_metrics for notifications error_rate showed departure up at 17:53:20 to 0.272 from normal 0.002. _[query_metrics c10]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 07:40:27 UTC, needs role `approver`

## Summary
The notifications service started failing at 17:53:20 because it could not connect to redis:6379 (Connection refused), as shown by dependency_up dropping to 0.000 and logs showing repeated connection errors. This is a dependency_unavailable issue. The earlier error_rate spikes in gateway and orders at 17:53:10 are likely downstream symptoms or noise, since the specific failure pattern in notifications directly points to redis being unreachable.

_Cost: 27968 tokens, 13 model calls, 10 tool calls, ₹0.3743, 8.7s_