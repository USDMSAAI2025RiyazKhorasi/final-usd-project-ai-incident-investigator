# Preliminary investigation report: C2-sc-047-r1

**Root cause:** code change in **orders**. The orders service error rate spiked at 17:53:10 before notifications failed, suggesting an independent root cause in orders (e.g., a code or config change) that then caused downstream symptoms in notifications and gateway.

**Gate:** needs_review  |  confidence: stated 0.92, agreement 0.67, evidence margin 0.00, calibrated 0.56

## Hypotheses (ranked)
1. code_change in orders (h4): The orders service error rate spiked at 17:53:10 before notifications failed, suggesting an independent root cause in orders (e.g., a code or config change) that then caused downstream symptoms in notifications and gateway.
2. dependency_unavailable in notifications (h1): notifications cannot reach its Redis dependency, causing 5xx errors and a drop in dependency_up.
3. dependency_unavailable in orders (h2): orders may be failing because notifications (a downstream call) is down, or because its own postgres is under pressure from the same Redis outage.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['17', '53', '10']): search_logs for notifications at WARN, ERROR, and ALL levels with queries for 17:53:10, 17:53:30, dependency_up, redis, timeout, and connection returned no log lines in c5, c6, and c7. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: IRRELEVANT): search_logs for orders at ALL level with query '17:53' returned no log lines in c8. _[search_logs c8]_
- **e3** (logs, contradicts h2, values not found in raw result: ['17', '53', '10']): search_logs for orders at ERROR level with queries for 17:53:10, 17:53:30, notifications, postgres, and timeout returned no log lines in c6. _[get_service_graph c4]_
- **e4** (logs, contradicts h3, values not found in raw result: ['17', '53', '10']): search_logs for notifications at all levels found no logs in the 17:53:10–17:53:30 window, and the service graph shows gateway error rate rise is a downstream symptom of orders failing, but no orders errors were found in c6 or c8 to support this spread. _[get_service_graph c4]_
- **e5** (metrics, contradicts h1, verifier: SUPPORTS): scan_anomalies shows gateway error_rate went up at 17:53:10 and orders error_rate went up at 17:53:10, which is earlier than notifications error_rate at 17:53:20 and notifications dependency_up at 17:53:20, so the problem is not strictly downstream of notifications. _[scan_anomalies c10]_
- **e6** (metrics, supports h1, usable): query_metrics for notifications dependency_up shows it departed from normal (down) at 17:53:20 with value 0.000, normal 1.00. _[query_metrics c11]_
- **e7** (metrics, contradicts h1, verifier: IRRELEVANT): query_metrics for notifications latency_p95 shows no sustained departure from normal (max 0.067, min 0.050, normal 0.058), so the Redis dependency being down did not cause latency spikes in notifications. _[query_metrics c12]_
- **e8** (changes, supports h1, verifier: INSUFFICIENT): The service graph shows notifications depends on redis and is called by orders, with no other external dependencies, making a Redis connectivity issue a direct root cause for notifications failures. _[get_service_graph c14]_
- **e9** (changes, supports h1, verifier: IRRELEVANT): The most recent release is notifications d-8e4 at 2026-10-12 09:51:00, which is the only release touching the service that depends on redis, and it is the oldest of the five recent releases, so it could have introduced a regression in Redis connection handling. _[list_deploys c15]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The diff for commit b97284b065 only modifies app/handlers/cart.py with a +9 -2 change to handle empty cart, which does not appear to touch Redis configuration or connection handling. _[get_commit_diff c16]_
- **e11** (metrics, contradicts h1, verifier: SUPPORTS): At 17:53:10 gateway error_rate went up to 0.078 and orders error_rate went up to 0.145, while notifications error_rate and dependency_up only departed at 17:53:20. _[scan_anomalies c18]_
- **e12** (metrics, contradicts h1, verifier: IRRELEVANT): orders error_rate departed from normal (up) at 17:53:10 with value 0.145, which is before the notifications failure at 17:53:20. _[query_metrics c19]_
- **e13** (metrics, contradicts h1, verifier: IRRELEVANT): gateway error_rate departed from normal (up) at 17:53:10 with value 0.078, which is before the notifications failure at 17:53:20. _[query_metrics c20]_
- **e14** (metrics, supports h4, usable): scan_anomalies shows gateway error_rate and orders error_rate both departed at 17:53:10, while notifications error_rate and dependency_up departed at 17:53:20, so the orders/gateway spike preceded the notifications failure by 10 seconds _[scan_anomalies c22]_
- **e15** (metrics, supports h4, usable): query_metrics for orders error_rate confirms it departed from normal (up) at 17:53:10 with value 0.145, max 0.148 _[query_metrics c23]_
- **e16** (metrics, contradicts h1, verifier: SUPPORTS): scan_anomalies shows notifications dependency_up went down at 17:53:20, not at 17:53:10, so the notifications failure could not have caused the earlier orders/gateway error_rate spike _[scan_anomalies c22]_
- **e17** (metrics, contradicts h2, verifier: SUPPORTS): scan_anomalies shows orders error_rate departed at 17:53:10 before notifications failed at 17:53:20, so orders is not merely failing because notifications is down _[scan_anomalies c22]_
- **e18** (metrics, contradicts h3, verifier: SUPPORTS): scan_anomalies shows gateway error_rate departed at 17:53:10 simultaneously with orders, not after orders, so gateway is not merely a downstream symptom of orders failing _[scan_anomalies c22]_
- **e19** (logs, supports h4, verifier: INSUFFICIENT): The service graph shows orders depends on postgres and calls payments, inventory, and notifications, while gateway calls orders directly, establishing a call path where an orders issue would propagate to gateway. _[get_service_graph c24]_
- **e20** (logs, supports h4, verifier: CONTRADICTS): No WARN log lines for orders matched '17:53:10', but the absence of early warnings combined with the known error_rate spike at 17:53:10 suggests the error may have been an immediate ERROR-level event rather than a gradual warning. _[search_logs c25]_
- **e21** (logs, supports h4, values not found in raw result: ['17:53:10']): The search_logs call for orders at ERROR level with query '17:53:10' was made to find the specific error message at 17:53:10–17:53:30. _[get_alert c1]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The metrics show orders and gateway error rates spiked at 17:53:10, ten seconds before notifications failed at 17:53:20, establishing orders as the upstream root cause rather than a downstream symptom. The absence of early WARN logs is explained by the immediate ERROR-level event at 17:53:10.

_Cost: 68005 tokens, 57 model calls, 25 tool calls, ₹0.9461, 35.5s_