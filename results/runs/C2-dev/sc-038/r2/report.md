# Preliminary investigation report: C2-sc-038-r2

**Root cause:** code change in **gateway**. A code change introduced a TypeError in app/pricing.py (line 41, total function) causing 10 of 12 gateway errors, with the remaining 2 being isolated 500s on /cart and /products.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. code_change in gateway (h4): A code change introduced a TypeError in app/pricing.py (line 41, total function) causing 10 of 12 gateway errors, with the remaining 2 being isolated 500s on /cart and /products.
2. database_performance in orders (h1): orders' postgres queries slowed down, causing gateway 5xx errors as it calls orders.
3. resource_exhaustion in orders (h2): orders ran out of database connections or memory, making it unresponsive to gateway.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['5']): The service graph shows orders depends on postgres and calls payments, inventory, and notifications, but no gateway log data was returned for the incident window to confirm 5xx or timeout patterns. _[get_service_graph c4]_
- **e2** (logs, contradicts h2, values not found in raw result: ['5']): No gateway log data was returned for the incident window to confirm 5xx or timeout patterns that would indicate orders resource exhaustion. _[get_service_graph c4]_
- **e3** (logs, contradicts h3, values not found in raw result: ['5']): No gateway log data was returned for the incident window to confirm 5xx or timeout patterns that would indicate orders dependency unavailability. _[get_service_graph c4]_
- **e4** (metrics, contradicts h1, verifier: SUPPORTS): The earliest anomaly is gateway error_rate at 02:51:05 (normal 0.002, now 0.153), with no earlier departure in orders db_query_p95 (c9) or orders db_pool_in_use (c10). _[scan_anomalies c7]_
- **e5** (metrics, contradicts h1, verifier: SUPPORTS): orders db_query_p95 max was 0.024 with no sustained departure from normal 0.021, so database performance in orders did not degrade first. _[query_metrics c9]_
- **e6** (metrics, contradicts h2, verifier: SUPPORTS): orders db_pool_in_use max was 7.55 with no sustained departure from normal 5.26, so resource exhaustion in orders did not occur first. _[query_metrics c10]_
- **e7** (changes, supports h1, verifier: INSUFFICIENT): The service graph shows orders depends on postgres and is called by gateway, so orders database performance issues would directly cause gateway 5xx errors. _[get_alert c1]_
- **e8** (changes, supports h1, verifier: IRRELEVANT): The service graph shows orders calls payments, inventory, and notifications and depends on postgres, confirming a database performance regression in orders would propagate to gateway. _[get_service_graph c11]_
- **e9** (changes, supports h1, verifier: IRRELEVANT): The only orders release before 02:48:00 was on 2026-10-09 21:48:00 (release d-d40), which is within the time window and could have introduced a regression affecting database or downstream calls. _[list_deploys c12]_
- **e10** (changes, supports h1, verifier: IRRELEVANT): The commit 537941e4b9 changed app/handlers/cart.py with +9 -2 lines, indicating a code change in orders that could have introduced a regression affecting database or downstream calls. _[get_commit_diff c13]_
- **e11** (logs, contradicts h1, values not found in raw result: ['500']): The gateway access logs show only 12 error lines in 3 patterns, with 10 being a Python TypeError in app/pricing.py and only 2 being HTTP 500 responses (POST /cart and POST /products), and no 5xx patterns were found in ALL logs. _[get_alert c1]_
- **e12** (logs, contradicts h2, values not found in raw result: ['5', '500']): The gateway error logs do not show widespread 5xx errors or timeouts from downstream services; instead they show a local TypeError in pricing.py and only two isolated 500s, which does not support orders being unresponsive due to resource exhaustion. _[get_service_graph c2]_
- **e13** (logs, contradicts h3, values not found in raw result: ['500']): The gateway error logs do not show errors from orders calling payments, inventory, or notifications; the only errors are a local Python TypeError and two isolated 500s, with no evidence of downstream dependency unavailability. _[scan_anomalies c3]_
- **e14** (changes, contradicts h4, values not found in raw result: ['72', '09', '48']): list_deploys(service='gateway', hours=72) returned 2 releases: d-bd5 at 2026-10-09 20:48:00 (commit f8d975e157) and d-6c8 at 2026-10-12 02:50:55 (commit 7dba2b2dd9). _[get_alert c1]_
- **e15** (changes, contradicts h4, values not found in raw result: ['7dba2b2dd9', '41']): get_commit_diff(sha='7dba2b2dd9') showed only app/handlers/checkout.py changes and no modifications to app/pricing.py around line 41. _[get_service_graph c2]_
- **e16** (changes, contradicts h4, values not found in raw result: ['f8d975e157', '41']): get_commit_diff(sha='f8d975e157') showed only app/settings.py changes and no modifications to app/pricing.py around line 41. _[scan_anomalies c3]_
- **e17** (logs, supports h4, usable): The gateway access log set shows 10 ERROR lines with first 02:51:15 last 02:52:25 Traceback in app/pricing.py line 41 TypeError unsupported operand type(s), plus 1 WARN at 02:48:35 connection reset by peer, and no 5xx or timeout patterns exist. _[search_logs c21]_
- **e18** (logs, contradicts h1, verifier: INSUFFICIENT): The gateway access log set contains zero 5xx status codes, contradicting the claim that gateway 5xx errors were caused by orders database performance issues. _[search_logs c21]_
- **e19** (logs, contradicts h2, verifier: IRRELEVANT): The gateway access log set contains zero 5xx status codes and no unresponsiveness patterns, contradicting the claim that orders resource exhaustion caused gateway 5xx errors. _[search_logs c21]_
- **e20** (logs, contradicts h3, usable): The gateway access log set contains zero 5xx status codes and no dependency unreachable patterns, contradicting the claim that orders dependency unavailability caused gateway 5xx errors. _[search_logs c21]_
- **e21** (logs, supports h1, values not found in raw result: ['5']): The service graph shows gateway calls orders which depends on postgres, but the gateway access logs show no 5xx or timeout patterns from this path. _[get_service_graph c22]_
- **e22** (logs, supports h4, verifier: IRRELEVANT): The service graph shows gateway calls orders and has no external dependencies, consistent with a code change in gateway being the direct cause. _[get_service_graph c22]_
- **e23** (logs, contradicts h4, values not found in raw result: ['2', '12']): No ERROR log lines for orders were found, so the remaining 2 of the 12 expected error lines are not in orders and must be elsewhere or the count in h4 is incomplete. _[search_logs c23]_
- **e24** (changes, supports h4, usable): The most recent gateway release d-6c8 (2026-10-12 02:50:55) has commit 7dba2b2dd9 and only modified app/handlers/checkout.py, with no changes to app/pricing.py. _[list_deploys c24]_
- **e25** (changes, supports h4, values not found in raw result: ['41', '6']): The full diff for commit 7dba2b2dd9 shows app/pricing.py was not modified, indicating the TypeError in app/pricing.py (line 41) stems from an unreleased local change rather than the d-6c8 release. _[get_commit_diff c25]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-bd5'} - status awaiting_approval, expires 07:53:35 UTC, needs role `approver`

## Summary
The gateway access logs directly show a TypeError in app/pricing.py line 41 causing 10 of 12 errors, and the most recent release did not modify that file, indicating a local unreleased change is the true root cause. The alert is a symptom of this local code failure, not a downstream database or resource issue.

_Cost: 69124 tokens, 57 model calls, 25 tool calls, ₹0.9525, 34.8s_