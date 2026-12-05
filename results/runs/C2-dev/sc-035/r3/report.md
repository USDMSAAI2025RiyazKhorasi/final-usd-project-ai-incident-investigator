# Preliminary investigation report: C2-sc-035-r3

**Root cause:** code change in **gateway**. A code change in a recent release introduced a bug in gateway that causes 5xx errors starting at 05:21:10.

**Gate:** pass  |  confidence: stated 0.85, agreement 1.00, evidence margin 4.00, calibrated 0.84

## Hypotheses (ranked)
1. code_change in gateway (h1): A code change in a recent release introduced a bug in gateway that causes 5xx errors starting at 05:21:10.
2. dependency_unavailable in orders (h2): Orders became unreachable or slow due to a failure in one of its dependencies (payments, inventory, or notifications), causing gateway to return 5xx errors.
3. database_performance in orders (h3): Orders' postgres database queries degraded, making orders slow and causing gateway to time out and return 5xx errors.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['05', '19', '00']): The service graph shows gateway calls orders and depends on nothing external, but search_logs for gateway returned no ERROR or WARN lines in the window 05:19:00..05:22:24 (c5, c6). _[get_service_graph c4]_
- **e2** (logs, contradicts h2, values not found in raw result: ['05', '19', '00']): The service graph shows orders calls payments, inventory, and notifications, but search_logs for orders returned no ERROR or WARN lines in the window 05:19:00..05:22:24 (c7, c8). _[get_service_graph c4]_
- **e3** (logs, contradicts h3, values not found in raw result: ['05', '19', '00']): The service graph shows orders depends on postgres, but search_logs for orders returned no ERROR or WARN lines in the window 05:19:00..05:22:24 (c7, c8). _[get_service_graph c4]_
- **e4** (metrics, supports h1, usable): At 05:21:10, gateway error_rate went up from normal 0.002 to 0.139, which aligns with the claimed start time of the code_change in gateway. _[scan_anomalies c9]_
- **e5** (metrics, contradicts h2, verifier: INSUFFICIENT): orders error_rate max was 0.004 with no sustained departure from normal, so orders did not become unreachable or slow due to a dependency failure before gateway's error spike. _[query_metrics c11]_
- **e6** (metrics, contradicts h3, values not found in raw result: [' postgres queries did not degrade before gateway']): orders latency_p95 max was 0.115 with no sustained departure from normal, so orders' postgres queries did not degrade before gateway's error spike. _[query_metrics c12]_
- **e7** (changes, contradicts h1, verifier: SUPPORTS): The gateway release d-461 was deployed at 2026-10-11 05:21:03, which is after the incident start time of 05:21:10, so it cannot explain 5xx errors starting at 05:21:10. _[list_deploys c15]_
- **e8** (changes, contradicts h1, verifier: SUPPORTS): The earlier gateway release d-6dd was deployed at 2026-10-09 02:19:00, well before the incident, and its diff only added request id to logs with no change to request handling or error responses. _[list_deploys c15]_
- **e9** (changes, contradicts h2, verifier: IRRELEVANT): The only orders release d-be4 was deployed at 2026-10-09 03:19:00, which is well before the incident, and it was a dependency bump with no indication of breaking changes to payments, inventory, or notifications. _[list_deploys c17]_
- **e10** (changes, contradicts h1, values not found in raw result: ['5', '05', '21']): The diff for gateway commit 42ef3403d1 only added discount code application in checkout.py with no error handling or query changes that would cause 5xx errors at 05:21:10. _[get_commit_diff c16]_
- **e11** (changes, supports h1, usable): gateway release d-461 was deployed at 2026-10-11 05:21:03, which is 7 seconds before the incident start time of 05:21:10. _[list_deploys c18]_
- **e12** (changes, supports h1, values not found in raw result: ['461', '5']): The diff for d-461 in app/handlers/checkout.py shows a code change adding discount_code handling that could introduce a bug causing 5xx errors. _[get_commit_diff c19]_
- **e13** (changes, supports h1, values not found in raw result: ['5']): gateway calls orders and is called by users directly, so a bug in gateway can directly cause 5xx errors to users without being a symptom of another service. _[get_service_graph c20]_
- **e14** (changes, supports h1, usable): gateway release d-461 was deployed at 2026-10-11 05:21:03 with commit 42ef3403d1, and the error spike occurred at 05:21:10, confirming a 7-second offset. _[list_deploys c21]_
- **e15** (changes, supports h1, values not found in raw result: ['5']): The diff for commit 42ef3403d1 in app/handlers/checkout.py added the line 'code = request.json['discount_code']', which can raise a KeyError and cause 5xx errors if the field is absent. _[get_commit_diff c22]_
- **e16** (changes, contradicts h2, values not found in raw result: ['5']): The service graph shows gateway calls orders, not the reverse, and orders is the only dependency of gateway, so an orders dependency failure would not directly cause gateway 5xx errors unless orders itself is slow, which is not supported by the graph. _[get_service_graph c23]_
- **e17** (changes, supports h1, usable): Release d-461 for gateway occurred at 2026-10-11 05:21:03 (commit 42ef3403d1 by s.okafor), which is 7 seconds before the incident start at 05:21:10. _[list_deploys c24]_
- **e18** (changes, supports h1, values not found in raw result: ['5']): The diff for app/handlers/checkout.py in commit 42ef3403d1 shows the line 'code = request.json['discount_code']', which can raise a KeyError if the key is missing, producing a 5xx error. _[get_commit_diff c25]_
- **e19** (changes, contradicts h2, verifier: IRRELEVANT): Release d-461 is a gateway release, not an orders release, and no orders release is listed at 05:21:10, so orders dependency failure is not supported by the deploy history. _[list_deploys c24]_
- **e20** (changes, contradicts h3, verifier: IRRELEVANT): No orders database performance release is listed at 05:21:10, and the only orders release is d-be4 at 03:19:00, so database performance in orders is not supported by the deploy history. _[list_deploys c24]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-6dd'} - status awaiting_approval, expires 07:31:39 UTC, needs role `approver`

## Summary
The metrics show a sharp gateway error rate spike at 05:21:10 that aligns with the d-461 release deployed 7 seconds prior, and the rejected evidence either contains unverified values or describes a pre-existing release with no relevant changes. No other hypothesis has any usable supporting evidence, and the open contradictions list is empty.

_Cost: 59634 tokens, 47 model calls, 25 tool calls, ₹0.8216, 29.0s_