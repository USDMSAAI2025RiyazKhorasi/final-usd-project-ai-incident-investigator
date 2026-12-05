# Preliminary investigation report: C0-sc-036-r1

**Root cause:** code change in **gateway**. The most recent gateway release d-895 introduced a discount code feature that changed pricing logic, causing a TypeError in app/pricing.py line 41 and a spike in 5xx errors starting at 12:13:25.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 5.00, calibrated 0.85

## Hypotheses (ranked)
1. code_change in gateway (h1): The most recent gateway release d-895 introduced a discount code feature that changed pricing logic, causing a TypeError in app/pricing.py line 41 and a spike in 5xx errors starting at 12:13:25.
2. database_performance in orders (h2): Orders could be experiencing slow database queries causing downstream gateway errors, but no latency or error departure was observed.
3. dependency_unavailable in payments (h3): Payments depends on bank and could be unreachable, but dependency_up is 1.00 with no error departure.

## Evidence
- **e1** (single, supports h1, usable): Commit 5926cae651 by s.okafor on gateway changed app/handlers/checkout.py to add code = request.json['discount_code'] at 2026-10-11 12:13:14. _[get_commit_diff c15]_
- **e2** (single, supports h1, usable): The most recent gateway release d-895 was deployed at 2026-10-11 12:13:14, just before the error rate departure at 12:13:25. _[list_deploys c14]_
- **e3** (single, supports h1, usable): Gateway ERROR logs show 9x Traceback in app/pricing.py line 41 TypeError: unsupported operand type(s) from 12:13:25 to 12:14:45. _[search_logs c17]_
- **e4** (single, supports h1, usable): scan_anomalies showed gateway error_rate departed from normal (0.002 to 0.153) at 12:13:25. _[scan_anomalies c3]_
- **e5** (single, contradicts h2, usable): orders error_rate remained normal (0.002 to 0.003) with no sustained departure, contradicting an orders-originated issue. _[query_metrics c5]_
- **e6** (single, contradicts h3, usable): payments dependency_up is 1.00 with no departure, contradicting a payments dependency failure. _[query_metrics c11]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-743'} - status awaiting_approval, expires 07:32:20 UTC, needs role `approver`

## Summary
The gateway error rate spiked to 15.3% at 12:13:25 following the deployment of release d-895 at 12:13:14. Error logs reveal a TypeError in app/pricing.py line 41 caused by the new discount code feature. No downstream services or dependencies show anomalies, confirming the root cause is a code_change in the gateway service.

_Cost: 42941 tokens, 21 model calls, 18 tool calls, ₹0.5421, 9.9s_