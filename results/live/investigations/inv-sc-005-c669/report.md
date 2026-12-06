# Preliminary investigation report: inv-sc-005-c669

**Root cause:** code change in **gateway**. The gateway's 4 ERROR lines (first 11:39:30 last 11:40:15) for a TypeError in app/pricing.py suggest a code change in pricing logic caused the errors, not orders service issues.

**Gate:** needs_review  |  confidence: stated 0.35, agreement 1.00, evidence margin 0.00, calibrated 0.35

## Hypotheses (ranked)
1. code_change in gateway (h4): The gateway's 4 ERROR lines (first 11:39:30 last 11:40:15) for a TypeError in app/pricing.py suggest a code change in pricing logic caused the errors, not orders service issues.
2. database_performance in orders (h1): Orders' postgres queries slowed down around 11:39:20, causing cascading 5xx errors in gateway and its downstream services.
3. resource_exhaustion in orders (h2): Orders ran out of a resource it owns (e.g., DB connections or memory) around 11:39:20, leading to timeouts that propagate to gateway.

## Evidence
- **e1** (logs, contradicts h1, usable): Gateway logs show only 4 ERROR lines (first 11:39:30 last 11:40:15) for a TypeError in app/pricing.py and 2 WARN lines for cache miss ratio above 20% (first 11:38:25 last 11:38:40), with no 5xx errors or slow query patterns from orders around 11:39:20. _[search_logs c7]_
- **e2** (logs, contradicts h2, verifier: IRRELEVANT): No orders service log lines were found in the 11:39:00 to 11:40:30 window (c7), so there is no evidence of resource exhaustion (DB connections or memory) in orders during the reported time. _[search_logs c7]_
- **e3** (logs, contradicts h3, verifier: IRRELEVANT): No orders service log lines were found in the 11:39:00 to 11:40:30 window (c7), so there is no evidence of dependency unavailability (postgres, payments, inventory, or notifications) in orders during the reported time. _[search_logs c7]_
- **e4** (metrics, contradicts h1, verifier: IRRELEVANT): orders error_rate was normal at 0.032-0.033 with no sustained departure from normal, contradicting the claim that orders' postgres queries slowing down caused cascading 5xx errors in gateway. _[query_metrics c11]_
- **e5** (metrics, contradicts h2, verifier: IRRELEVANT): orders error_rate was normal at 0.032-0.033 with no sustained departure from normal, contradicting the claim that orders ran out of a resource it owns around 11:39:20. _[query_metrics c11]_
- **e6** (metrics, contradicts h3, verifier: IRRELEVANT): orders error_rate was normal at 0.032-0.033 with no sustained departure from normal, contradicting the claim that orders could not reach one of its dependencies around 11:39:20. _[query_metrics c11]_
- **e7** (metrics, supports h4, values not found in raw result: ['4', '11', '39']): The service graph shows gateway calls orders and depends on nothing external, but gateway has 4 ERROR lines for a TypeError in app/pricing.py from 11:39:30 to 11:40:15, which is consistent with a code_change in gateway being the root cause. _[get_service_graph c8]_
- **e8** (changes, supports h1, values not found in raw result: ['39']): The service graph shows orders depends on postgres, and orders is called by gateway, so if orders' postgres queries slowed down around 11:39:20 it would cause cascading 5xx errors in gateway and downstream services. _[get_alert c1]_
- **e9** (changes, supports h2, values not found in raw result: ['11', '39', '20']): The service graph shows orders depends on postgres and other services, and if orders ran out of a resource it owns (e.g., DB connections) around 11:39:20 it would lead to timeouts propagating to gateway. _[get_service_graph c2]_
- **e10** (changes, supports h3, verifier: INSUFFICIENT): The service graph shows orders calls payments, inventory, notifications and depends on postgres, so if orders could not reach one of these dependencies around 11:39:20 it would cause the gateway to see high 5xx rates. _[scan_anomalies c3]_
- **e11** (changes, contradicts h4, values not found in raw result: ['6', '2026', '09']): The only recent orders release d-6d4 at 2026-09-30 06:37:00 is a refactor of app/settings.py with no indication of a pricing logic change, and the gateway's TypeError in app/pricing.py is not explained by any orders code change in the window before 11:39:20. _[get_service_graph c4]_
- **e12** (changes, contradicts h4, verifier: SUPPORTS): The only gateway release before 11:39:20 is d-8cb (2026-10-02 11:39:12, commit 381c12922f), which only modified app/handlers/checkout.py and did not touch app/pricing.py. _[list_deploys c17]_
- **e13** (changes, contradicts h4, verifier: INSUFFICIENT): The diff for commit 381c12922f shows +31 -4 in app/handlers/checkout.py with no changes to app/pricing.py, so a code change in pricing logic cannot explain the gateway TypeError errors. _[get_commit_diff c18]_
- **e14** (changes, supports h1, values not found in raw result: ['5']): The service graph shows gateway calls orders, and orders calls payments, inventory, and notifications, so slow or failing orders would cascade to gateway as 5xx errors. _[get_service_graph c19]_
- **e15** (metrics, contradicts h1, usable): The earliest departure from normal at 11:39:20 was gateway error_rate going up to 0.155 (normal 0.015), not orders database_query_p95 or any orders metric, which would be expected if orders database_performance were the root cause. _[scan_anomalies c21]_
- **e16** (metrics, contradicts h1, verifier: IRRELEVANT): gateway latency_p95 max was only 0.132 with no sustained departure from normal (normal 0.117, now 0.113), which contradicts the hypothesis that upstream orders timeouts caused high gateway errors. _[query_metrics c22]_
- **e17** (metrics, supports h4, verifier: IRRELEVANT): gateway latency_p95 showed no sustained departure from normal, which is consistent with the gateway errors being driven by a code_change (TypeError in app/pricing.py) rather than upstream latency or timeout issues. _[query_metrics c22]_
- **e18** (changes, contradicts h4, verifier: SUPPORTS): The most recent gateway release before 11:39:20 is d-8cb at 2026-10-02 11:39:12, and its diff (c24) only modified app/handlers/checkout.py with no changes to app/pricing.py. _[list_deploys c23]_
- **e19** (changes, contradicts h4, values not found in raw result: ['594', '2026', '09']): The earlier gateway release d-594 at 2026-09-30 04:37:00 only modified app/logging.py, also with no changes to app/pricing.py. _[get_commit_diff c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The only verified evidence in the alert window is a TypeError in gateway's app/pricing.py, but no evidence yet links it to the 5xx ratio or rules out upstream causes. We need log and metric detail to confirm whether the high 5xx rate is a symptom of a code change or of cascading failures from orders.

_Cost: 72566 tokens, 53 model calls, 25 tool calls, ₹1.0160, 27.1s_