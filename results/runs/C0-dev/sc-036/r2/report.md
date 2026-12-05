# Preliminary investigation report: C0-sc-036-r2

**Root cause:** code change in **gateway**. The gateway release d-895 at 12:13:14 introduced discount code handling in checkout.py, which triggered a TypeError in app/pricing.py line 41 causing 5xx errors and a spike in error_rate to 0.153 starting at 12:13:25.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 8.00, calibrated 0.85

## Hypotheses (ranked)
1. code_change in gateway (h1): The gateway release d-895 at 12:13:14 introduced discount code handling in checkout.py, which triggered a TypeError in app/pricing.py line 41 causing 5xx errors and a spike in error_rate to 0.153 starting at 12:13:25.
2. code_change in orders (h2): Orders could be passing malformed data to gateway after its own empty-cart fix, but orders error_rate remained normal at 0.003 with no sustained departure.
3. config_change in gateway (h3): A configuration change in the gateway release could have broken pricing, but the commit diff shows only a code change in checkout.py with no config modifications.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on gateway fired at 12:14:16 UTC with gateway 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): Service graph shows gateway calls orders and depends on nothing external, so the problem originates in gateway or its direct dependencies. _[get_service_graph c2]_
- **e3** (single, supports h1, usable): gateway error_rate departed from normal (up) at 12:13:25, with normal 0.002 and now 0.153. _[scan_anomalies c3]_
- **e4** (single, supports h1, usable): List of deploys shows gateway release d-895 at 2026-10-11 12:13:14 by s.okafor with commit 5926cae651 feat: apply discount codes at checkout, just before the anomaly. _[list_deploys c4]_
- **e5** (single, supports h1, usable): Commit diff for 5926cae651 shows app/handlers/checkout.py added code = request.json['discount_code'] in the discount codes at checkout feature. _[get_commit_diff c5]_
- **e6** (single, supports h1, usable): Gateway search_logs found 9x ERROR first 12:13:25 last 12:14:45: Traceback in app/pricing.py line 41, in total TypeError: unsupported operand type(s). _[search_logs c11]_
- **e7** (single, supports h1, usable): Gateway search_logs for 'pricing' found 9 matching lines in 1 pattern: same TypeError in app/pricing.py line 41 from 12:13:25 to 12:14:45. _[search_logs c12]_
- **e8** (single, supports h1, usable): Gateway search_logs for 'TypeError' found 9 matching lines in 1 pattern: same TypeError in app/pricing.py line 41 from 12:13:25 to 12:14:45. _[search_logs c14]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-743'} - status awaiting_approval, expires 07:32:29 UTC, needs role `approver`

## Summary
The HighErrorRate alert on gateway at 12:14:16 UTC was caused by a code change in the gateway service (release d-895 at 12:13:14) that added discount code handling. This triggered a TypeError in app/pricing.py line 41, leading to 5xx errors and an error_rate spike to 0.153 starting at 12:13:25. Orders and other downstream services remained normal, confirming the root cause is in gateway.

_Cost: 34048 tokens, 16 model calls, 14 tool calls, ₹0.4403, 8.9s_