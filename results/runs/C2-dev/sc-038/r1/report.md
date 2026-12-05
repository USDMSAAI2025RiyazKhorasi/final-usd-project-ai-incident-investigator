# Preliminary investigation report: C2-sc-038-r1

**Root cause:** code change in **orders**. A code change in orders introduced a bug that caused it to return 5xx to gateway, triggering the high error rate on gateway.

**Gate:** needs_review  |  confidence: stated 0.00, agreement 0.67, evidence margin -1.00, calibrated 0.15

## Hypotheses (ranked)
1. code_change in orders (h1): A code change in orders introduced a bug that caused it to return 5xx to gateway, triggering the high error rate on gateway.
2. database_performance in orders (h2): Orders' postgres queries became slow or failed, causing orders to time out and return 5xx to gateway.
3. dependency_unavailable in orders (h3): Orders could not reach one of its dependencies (payments, inventory, or notifications), causing it to return 5xx to gateway.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['02', '51', '15']): The service graph shows orders depends on postgres and is called by gateway, but gateway's own logs show a TypeError in app/pricing.py starting at 02:51:15 (call c6), which is a code issue in gateway, not orders. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: IRRELEVANT): search_logs for gateway with query '5xx' returned no ERROR+ log lines (call c5), so there is no evidence of 5xx errors from orders causing gateway to fail. _[search_logs c5]_
- **e3** (logs, contradicts h1, usable): Gateway logs show 10x ERROR first 02:51:15 last 02:52:25 for TypeError in app/pricing.py and two 500 errors at 02:51:25 and 02:52:20 (call c6), indicating gateway itself is failing before orders could be the cause. _[search_logs c6]_
- **e4** (logs, contradicts h1, values not found in raw result: ['5']): orders has no ERROR+ log lines at all in the time window (call c7), so orders did not return 5xx to gateway. _[search_logs c7]_
- **e5** (logs, contradicts h2, verifier: INSUFFICIENT): orders has only 1x WARN for a slow health check at 02:49:30 and 1x WARN for config reload skipped at 02:50:00 (call c8), with no database performance errors or slow query warnings. _[search_logs c8]_
- **e6** (logs, contradicts h2, verifier: IRRELEVANT): The service graph shows orders depends on postgres, but no database performance errors or slow query warnings appear in orders logs (call c4, c8). _[get_service_graph c4]_
- **e7** (metrics, contradicts h1, verifier: INSUFFICIENT): orders error_rate max was 0.006 with no sustained departure from normal, contradicting the claim that orders returned 5xx to gateway. _[query_metrics c12]_
- **e8** (metrics, contradicts h2, verifier: INSUFFICIENT): orders error_rate max was 0.006 with no sustained departure from normal, contradicting the claim that orders timed out and returned 5xx to gateway. _[query_metrics c12]_
- **e9** (metrics, contradicts h3, verifier: INSUFFICIENT): orders error_rate max was 0.006 with no sustained departure from normal, contradicting the claim that orders could not reach dependencies and returned 5xx to gateway. _[query_metrics c12]_
- **e10** (changes, contradicts h1, values not found in raw result: ['09', '21', '48']): The orders release d-d40 at 2026-10-09 21:48:00 (commit 537941e4b9) only contains a fix for empty cart, and there are no orders releases after that time, so it cannot explain a 5xx surge starting at 02:51:15 on 2026-10-12. _[get_alert c1]_
- **e11** (changes, contradicts h2, values not found in raw result: ['09', '21', '48']): The orders release d-d40 at 2026-10-09 21:48:00 (commit 537941e4b9) only contains a fix for empty cart, and there are no orders releases after that time, so it cannot explain a 5xx surge starting at 02:51:15 on 2026-10-12. _[get_alert c1]_
- **e12** (changes, contradicts h3, values not found in raw result: ['09', '21', '48']): The orders release d-d40 at 2026-10-09 21:48:00 (commit 537941e4b9) only contains a fix for empty cart, and there are no orders releases after that time, so it cannot explain a 5xx surge starting at 02:51:15 on 2026-10-12. _[get_alert c1]_
- **e13** (changes, supports h4, values not found in raw result: ['6', '2026', '10']): The gateway release d-6c8 at 2026-10-12 02:50:55 (commit 7dba2b2dd9) by r.iyer includes app/handlers/checkout.py with a new line 'code = request.json['discount_code']', which is a code change in gateway that could introduce a TypeError and 500 errors starting at 02:51:15. _[get_commit_diff c16]_
- **e14** (changes, contradicts h4, usable): The diff of commit 7dba2b2dd9 in gateway shows app/handlers/checkout.py changed with +31 -4 lines and the only visible addition is 'code = request.json['discount_code']', which does not touch app/pricing.py and cannot cause a TypeError there. _[get_commit_diff c19]_
- **e15** (changes, contradicts h4, verifier: IRRELEVANT): The service graph shows gateway calls orders and depends on nothing external, with no indication that gateway calls a pricing module or that a change in checkout.py would propagate to app/pricing.py. _[get_service_graph c20]_
- **e16** (changes, contradicts h4, values not found in raw result: ['6', '02', '51']): The full diff of gateway release d-6c8 (commit 7dba2b2dd9) only modified app/handlers/checkout.py and did not touch app/pricing.py or any shared module, so it cannot explain the TypeError in app/pricing.py at 02:51:15. _[get_commit_diff c22]_
- **e17** (changes, supports h4, values not found in raw result: ['51']): Release d-6c8 was deployed at 2026-10-12 02:50:55, which is just before the incident start time of 02:51:15. _[list_deploys c21]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The gateway logs show a TypeError in app/pricing.py starting at 02:51:15, which is a code issue in gateway, but the current evidence does not confirm which code change introduced it. We need the full diff and complete logs to link the error to a specific change before accepting a root cause.

_Cost: 57554 tokens, 44 model calls, 23 tool calls, ₹0.8004, 29.3s_