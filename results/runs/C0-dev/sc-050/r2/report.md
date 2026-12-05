# Preliminary investigation report: C0-sc-050-r2

**Root cause:** dependency unavailable in **notifications**. notifications could not connect to its redis dependency at redis:6379 starting at 14:07:30, causing dependency_up to drop to 0.000 and error_rate to spike to 0.451.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications could not connect to its redis dependency at redis:6379 starting at 14:07:30, causing dependency_up to drop to 0.000 and error_rate to spike to 0.451.
2. code_change in orders (h2): orders was deployed at 11:06:00 with a dependency bump, but this is well before the incident and there is no direct evidence linking it to the redis connection failure.
3. dependency_unavailable in gateway (h3): gateway error_rate rose at 14:07:45, but this is after notifications failed and is a downstream symptom of notifications being unavailable.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed notifications dependency_up went down (normal 1.00, now 0.000) at 14:07:30 and error_rate went up (normal 0.002, now 0.451) at 14:07:30. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics confirmed notifications dependency_up departed from normal (down) at 14:07:30 with normal 1.00 and now 0.000. _[query_metrics c4]_
- **e3** (single, supports h1, usable): search_logs found 13x ERROR first 14:07:30 last 14:08:35: could not connect to redis:6379: Connection refused. _[search_logs c6]_
- **e4** (single, supports h1, usable): search_logs repeated the same 13x ERROR pattern for connection refused to redis:6379 from 14:07:30 to 14:08:35. _[search_logs c11]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 07:42:08 UTC, needs role `approver`

## Summary
The notifications service began failing at 14:07:30 because it could not connect to its redis dependency (redis:6379), as shown by dependency_up dropping to 0.000 and repeated connection refused errors. This caused the HighErrorRate alert. Gateway and orders error rates rose later as downstream symptoms. No recent code or config changes correlate with the incident time.

_Cost: 31618 tokens, 14 model calls, 12 tool calls, ₹0.4190, 9.1s_