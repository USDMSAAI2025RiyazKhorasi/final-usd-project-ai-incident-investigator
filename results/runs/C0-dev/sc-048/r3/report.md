# Preliminary investigation report: C0-sc-048-r3

**Root cause:** dependency unavailable in **notifications**. notifications could not connect to its redis dependency (connection refused), causing a spike in 5xx errors starting at 00:57:40 UTC.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications could not connect to its redis dependency (connection refused), causing a spike in 5xx errors starting at 00:57:40 UTC.
2. code_change in orders (h2): orders error_rate spiked at 00:57:40, but this is a downstream effect of notifications failing, not the root cause.
3. resource_exhaustion in notifications (h3): notifications could have run out of a resource, but CPU, memory, and disk all remained normal.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed notifications dependency_up dropped to 0.000 at 00:57:40, while error_rate went up to 0.273. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics confirmed notifications dependency_up is 0.000, departed at 00:57:40. _[query_metrics c4]_
- **e3** (single, supports h1, usable): search_logs found 13x ERROR 'could not connect to redis:6379: Connection refused' from 00:57:40 to 00:58:45. _[search_logs c7]_
- **e4** (single, contradicts h2, usable): orders logs show it is retrying notifications with 503 errors, indicating orders is a victim of notifications failure, not the root cause. _[search_logs c10]_
- **e5** (single, contradicts h3, usable): query_metrics showed notifications cpu at 0.264 with no sustained departure, ruling out resource exhaustion. _[query_metrics c11]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 07:41:09 UTC, needs role `approver`

## Summary
The HighErrorRate alert on notifications at 00:58:20 UTC was caused by notifications being unable to connect to redis, as shown by dependency_up dropping to 0.000 and 13 connection-refused errors starting at 00:57:40. Orders subsequently saw 503 errors from notifications, but it is a downstream victim. No code or config changes in the recent release could explain the redis connection failure.

_Cost: 29968 tokens, 16 model calls, 14 tool calls, ₹0.3855, 6.3s_