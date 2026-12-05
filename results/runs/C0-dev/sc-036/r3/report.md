# Preliminary investigation report: C0-sc-036-r3

**Root cause:** code change in **gateway**. The 12:13:14 UTC release d-895 introduced a discount code feature in gateway that passes an unvalidated value to pricing.py, causing a TypeError and 5xx errors starting at 12:13:25.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 5.00, calibrated 0.85

## Hypotheses (ranked)
1. code_change in gateway (h1): The 12:13:14 UTC release d-895 introduced a discount code feature in gateway that passes an unvalidated value to pricing.py, causing a TypeError and 5xx errors starting at 12:13:25.
2. database_performance in orders (h2): orders database queries could be slow, but db_query_p95 remained normal at 0.021s.
3. config_change in gateway (h3): A configuration change could have caused the error, but the only recent change was a code deploy at 12:13:14.

## Evidence
- **e1** (single, supports h1, usable): list_deploys showed gateway release d-895 at 2026-10-11 12:13:14 by s.okafor with commit 5926cae651 feat: apply discount codes at checkout. _[list_deploys c12]_
- **e2** (single, supports h1, usable): get_commit_diff for 5926cae651 showed app/handlers/checkout.py added code = request.json['discount_code'] without validation. _[get_commit_diff c13]_
- **e3** (single, supports h1, usable): search_logs for gateway ERROR level found 9x Traceback in app/pricing.py line 41 starting at 12:13:25 with TypeError: unsupported operand type(s). _[search_logs c16]_
- **e4** (single, supports h1, usable): scan_anomalies showed gateway error_rate departed from normal (0.002 to 0.153) at 12:13:25, before the alert at 12:14:16. _[scan_anomalies c3]_
- **e5** (single, supports h1, usable): query_metrics for gateway error_rate confirmed departure at 12:13:25 with now 0.153 and max 0.154. _[query_metrics c18]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-743'} - status awaiting_approval, expires 07:32:36 UTC, needs role `approver`

## Summary
The gateway error_rate anomaly started at 12:13:25, shortly after the 12:13:14 release d-895 that added discount code handling. Error logs show a TypeError in app/pricing.py line 41 beginning at the same time. No downstream service (orders, payments, inventory, notifications) shows elevated errors or latency, and gateway resources are normal. This points to a code_change in gateway as the root cause.

_Cost: 45329 tokens, 20 model calls, 18 tool calls, ₹0.5761, 7.3s_