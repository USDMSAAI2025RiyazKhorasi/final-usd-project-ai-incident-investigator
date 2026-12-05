# Preliminary investigation report: C0-sc-048-r2

**Root cause:** dependency unavailable in **notifications**. notifications cannot connect to its redis dependency (redis:6379), causing a connection refused error and high 5xx rate starting at 00:57:40 UTC.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications cannot connect to its redis dependency (redis:6379), causing a connection refused error and high 5xx rate starting at 00:57:40 UTC.
2. code_change in orders (h2): orders release d-373 at 2026-10-12 19:56:00 with 'fix: handle empty cart' could have introduced a bug that triggers notifications failures.
3. config_change in notifications (h3): the notifications release d-075 at 2026-10-12 22:56:00 might have changed connection settings, though the commit only touched logging.

## Evidence
- **e1** (single, supports h1, usable): At 00:57:40, notifications error_rate went up to 0.273 and notifications dependency_up went down to 0.000. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): notifications error_rate is 0.273 with max 0.274 and min 0.001, departed at 00:57:40. _[query_metrics c4]_
- **e3** (single, supports h1, usable): notifications dependency_up is 0.000 with max 1.00 and min 0.000, departed at 00:57:40. _[query_metrics c5]_
- **e4** (single, supports h1, usable): 13x ERROR from 00:57:40 to 00:58:45: 'could not connect to redis:6379: Connection refused'. _[search_logs c7]_
- **e5** (single, contradicts h2, usable): orders error_rate went up at 00:57:40 to 0.146, but orders dependency_up remains 1.00, indicating orders is a symptom of calling notifications, not the root cause. _[query_metrics c6]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 07:41:03 UTC, needs role `approver`

## Summary
The root cause is that the notifications service lost connectivity to its redis dependency at 00:57:40 UTC, as shown by dependency_up dropping to 0.000 and logs showing 'Connection refused' to redis:6379. This caused notifications error_rate to spike to 0.273, which in turn caused orders error_rate to rise because orders calls notifications. The most recent notifications release only changed logging and is unlikely to be the cause.

_Cost: 25117 tokens, 13 model calls, 11 tool calls, ₹0.3314, 5.7s_