# Preliminary investigation report: C0-sc-047-r3

**Root cause:** dependency unavailable in **notifications**. notifications depends on redis which became unavailable at 17:53:20, causing its error_rate to spike and dependency_up to drop to 0.000.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin -2.00, calibrated 0.34

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications depends on redis which became unavailable at 17:53:20, causing its error_rate to spike and dependency_up to drop to 0.000.
2. dependency_unavailable in orders (h2): orders error_rate increased at 17:53:10 due to calling notifications which was returning 503 errors, but this is a symptom of the notifications failure.
3. dependency_unavailable in gateway (h3): gateway error_rate increased at 17:53:10 due to calling orders which was experiencing errors, but this is a downstream symptom.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed notifications error_rate went up at 17:53:20 to 0.272 and dependency_up went down to 0.000 at 17:53:20. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): search_logs for orders showed 8 WARN lines first at 17:53:10 last at 17:54:20: call to notifications failed with 503, retrying (attempt 2/3). _[search_logs c19]_
- **e3** (single, contradicts h1, usable): list_deploys for notifications showed only one release on 2026-10-12, which is well before the incident and thus unrelated. _[list_deploys c11]_
- **e4** (single, contradicts h1, usable): query_metrics for notifications cpu showed normal 0.300 with no sustained departure from normal. _[query_metrics c8]_
- **e5** (single, contradicts h1, usable): query_metrics for notifications memory showed normal 205 with no sustained departure from normal. _[query_metrics c9]_
- **e6** (single, contradicts h1, usable): query_metrics for notifications disk_free showed normal 8.00 with no sustained departure from normal. _[query_metrics c10]_

## Open contradictions
- e3 against h1
- e4 against h1
- e5 against h1
- e6 against h1

## Proposed action
restart **redis**  - status awaiting_approval, expires 07:40:49 UTC, needs role `approver`

## Summary
The HighErrorRate alert on notifications at 17:53:59 is caused by notifications depending on redis, which became unavailable at 17:53:20 as shown by the dependency_up metric dropping to 0.000 and error_rate rising to 0.272. Orders logs confirm notifications was already returning 503 errors to callers at 17:53:10. There are no recent deploys or resource exhaustion in notifications, pointing to a dependency failure as the root cause.

_Cost: 74698 tokens, 24 model calls, 21 tool calls, ₹0.9962, 22.0s_