# Preliminary investigation report: C0-sc-035-r3

**Root cause:** code change in **gateway**. The gateway release d-461 at 05:21:03 added discount code handling in checkout.py that reads request.json['discount_code'], causing a TypeError in app/pricing.py line 41 and 5xx errors starting at 05:21:10.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 5.00, calibrated 0.85

## Hypotheses (ranked)
1. code_change in gateway (h1): The gateway release d-461 at 05:21:03 added discount code handling in checkout.py that reads request.json['discount_code'], causing a TypeError in app/pricing.py line 41 and 5xx errors starting at 05:21:10.
2. database_performance in orders (h2): Orders database queries could be slow, but db_query_p95 and db_pool_in_use show no sustained departure from normal.
3. dependency_unavailable in payments (h3): Payments depends on a bank external API, but error_rate is normal and no dependency_up issues are seen.

## Evidence
- **e1** (single, supports h1, usable): List_deploys showed gateway release d-461 at 2026-10-11 05:21:03 by s.okafor with commit 42ef3403d1, which is just before the error spike at 05:21:10. _[list_deploys c16]_
- **e2** (single, supports h1, usable): get_commit_diff for sha 42ef3403d1 showed app/handlers/checkout.py with +31 -4 lines including 'code = request.json['discount_code']'. _[get_commit_diff c17]_
- **e3** (single, supports h1, usable): search_logs for gateway ERROR level showed 3x Traceback in app/pricing.py line 41 TypeError: unsupported operand type(s), first 05:21:25 last 05:21:55. _[search_logs c19]_
- **e4** (single, supports h1, usable): get_alert showed HighErrorRate on gateway at 05:21:54 with gateway 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e5** (single, supports h1, usable): scan_anomalies showed gateway error_rate departed from normal (0.002 to 0.139) at 05:21:10. _[scan_anomalies c3]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-6dd'} - status awaiting_approval, expires 07:19:32 UTC, needs role `approver`

## Summary
The gateway error rate spiked at 05:21:10 to 0.139, just after the gateway release d-461 at 05:21:03. The commit diff added discount_code handling in checkout.py, and error logs show a TypeError in app/pricing.py line 41. No downstream service shows anomalies, confirming the root cause is a code change in the gateway.

_Cost: 54934 tokens, 23 model calls, 20 tool calls, ₹0.6908, 18.6s_