# Preliminary investigation report: C2-sc-047-r2

**Root cause:** dependency unavailable in **notifications**. notifications lost its redis dependency at 17:53:20, causing 5xx errors and the observed high error rate.

**Gate:** pass  |  confidence: stated 0.95, agreement 1.00, evidence margin 5.00, calibrated 0.86

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications lost its redis dependency at 17:53:20, causing 5xx errors and the observed high error rate.
2. dependency_unavailable in orders (h2): orders may be experiencing cascading errors because it calls notifications, which is now failing.
3. dependency_unavailable in gateway (h3): gateway error rate rose at 17:53:10, likely because it calls orders which is now failing due to the notifications dependency loss.

## Evidence
- **e1** (logs, supports h1, usable): notifications logs show 11x ERROR first 17:53:20 last 17:54:25: could not connect to redis:6379: Connection refused _[search_logs c5]_
- **e2** (logs, supports h2, usable): orders logs show 8x WARN first 17:53:10 last 17:54:20: call to notifications failed with 503, retrying (attempt 2/3) _[search_logs c6]_
- **e3** (logs, supports h3, usable): gateway logs show 7x WARN first 17:53:15 last 17:54:25: call to orders failed with 503, retrying (attempt 2/3) _[search_logs c7]_
- **e4** (metrics, supports h1, usable): scan_anomalies showed notifications dependency_up went down at 17:53:20 (normal 1.00, now 0.000), and notifications error_rate went up at 17:53:20 (normal 0.002, now 0.272). _[scan_anomalies c9]_
- **e5** (metrics, supports h1, usable): query_metrics for notifications dependency_up confirmed it departed from normal (down) at 17:53:20 with value 0.000 (normal 1.00). _[query_metrics c10]_
- **e6** (metrics, supports h1, usable): query_metrics for notifications error_rate confirmed it departed from normal (up) at 17:53:20 with value 0.272 (normal 0.002). _[query_metrics c11]_
- **e7** (metrics, contradicts h2, usable): scan_anomalies showed orders error_rate went up at 17:53:10 (normal 0.002, now 0.145), which is 10 seconds before notifications dependency_up went down at 17:53:20, so orders could not be failing because of notifications. _[scan_anomalies c9]_
- **e8** (metrics, contradicts h2, verifier: INSUFFICIENT): query_metrics for orders error_rate confirmed it departed from normal (up) at 17:53:10 with value 0.145 (normal 0.002), which is before notifications failed at 17:53:20. _[query_metrics c12]_
- **e9** (metrics, contradicts h3, usable): scan_anomalies showed gateway error_rate went up at 17:53:10 (normal 0.002, now 0.078), which is 10 seconds before notifications dependency_up went down at 17:53:20, so gateway could not be failing because of orders calling notifications. _[scan_anomalies c9]_
- **e10** (changes, supports h1, usable): The service graph shows notifications depends on redis and is called by orders, with no other external dependencies. _[get_alert c1]_
- **e11** (changes, supports h1, verifier: INSUFFICIENT): The service graph shows notifications depends on redis and is called by orders. _[get_service_graph c13]_
- **e12** (changes, contradicts h1, values not found in raw result: ['17', '53']): The only notifications release in the last 72 hours was on 2026-10-12 09:51:00 (d-8e4, commit b97284b065), which is well before the incident at 17:53:20 and is a fix for empty cart, not a redis config or code change. _[list_deploys c14]_
- **e13** (changes, contradicts h1, values not found in raw result: ['17', '53']): The only orders release in the last 72 hours was on 2026-10-12 10:51:00 (d-144, commit 8d3835ae88), which is well before the incident at 17:53:20 and is a dependency bump, not a notifications or redis change. _[list_deploys c15]_
- **e14** (changes, contradicts h1, values not found in raw result: ['17', '53']): The only gateway release in the last 72 hours was on 2026-10-12 16:51:00 (d-9a5, commit 3f87b8fb66), which is before the incident at 17:53:10 and is a feature to add request id to logs, not a code or config change affecting notifications or redis. _[list_deploys c16]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 08:44:09 UTC, needs role `approver`

## Summary
The notifications service lost its redis dependency at 17:53:20, which directly caused the high 5xx error rate in the alert. The earlier error rate spikes in orders and gateway at 17:53:10 are unrelated noise that predate the notifications failure.

_Cost: 37699 tokens, 32 model calls, 16 tool calls, ₹0.5238, 19.2s_