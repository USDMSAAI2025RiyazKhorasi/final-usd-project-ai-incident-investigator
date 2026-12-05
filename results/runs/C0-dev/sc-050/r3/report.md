# Preliminary investigation report: C0-sc-050-r3

**Root cause:** dependency unavailable in **notifications**. notifications cannot connect to its redis dependency (Connection refused), causing dependency_up to drop to 0.000 and error_rate to spike at 14:07:30.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 4.00, calibrated 0.84

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications cannot connect to its redis dependency (Connection refused), causing dependency_up to drop to 0.000 and error_rate to spike at 14:07:30.
2. config_change in notifications (h2): a recent config change in the notifications release might have altered the redis connection string or host.
3. code_change in orders (h3): the orders service might have a code change that caused it to call notifications in a way that triggers errors, but this is less likely given the timing.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed notifications error_rate went up at 14:07:30 (normal 0.002, now 0.451) and dependency_up went down at 14:07:30 (normal 1.00, now 0.000). _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics for notifications dependency_up showed normal 1.00, now 0.000, departed down at 14:07:30. _[query_metrics c4]_
- **e3** (single, supports h1, usable): search_logs for notifications ERROR level showed 13x 'could not connect to redis:6379: Connection refused' first at 14:07:30 last at 14:08:35. _[search_logs c6]_
- **e4** (single, contradicts h2, usable): list_deploys for notifications showed only one release at 2026-10-13 12:06:00 (commit 7a1ae125e6) which is a logging change hours before the incident. _[list_deploys c7]_
- **e5** (single, contradicts h3, usable): query_metrics for orders error_rate showed it went up at 14:07:45, after notifications at 14:07:30, indicating orders is a downstream symptom, not the root cause. _[query_metrics c10]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 07:42:15 UTC, needs role `approver`

## Summary
The notifications service lost connectivity to its redis dependency at 14:07:30, as evidenced by dependency_up dropping to 0.000 and logs showing 'Connection refused' to redis:6379. This caused notifications error_rate to spike to 0.451, which in turn caused orders and gateway error rates to rise shortly after. The only recent deploy to notifications was a logging change hours earlier and is unrelated.

_Cost: 28778 tokens, 14 model calls, 12 tool calls, ₹0.3806, 7.7s_