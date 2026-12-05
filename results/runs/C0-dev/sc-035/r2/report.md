# Preliminary investigation report: C0-sc-035-r2

**Root cause:** code change in **gateway**. The recent gateway release d-461 (commit 42ef3403d1) added unchecked access to request.json['discount_code'] in checkout.py, causing a TypeError in pricing.py and 500 errors that spiked the gateway error_rate to 0.139 at 05:21:10 UTC.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 7.00, calibrated 0.86

## Hypotheses (ranked)
1. code_change in gateway (h1): The recent gateway release d-461 (commit 42ef3403d1) added unchecked access to request.json['discount_code'] in checkout.py, causing a TypeError in pricing.py and 500 errors that spiked the gateway error_rate to 0.139 at 05:21:10 UTC.
2. config_change in gateway (h2): A configuration change in the same release could have caused the checkout handler to misbehave, though the commit diff only shows code changes.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on gateway fired at 05:21:54 UTC with gateway 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): gateway error_rate went up at 05:21:10 (normal 0.002, now 0.139). _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): gateway release d-461 at 2026-10-11 05:21:03 (commit 42ef3403d1) is the newest deploy, 8 seconds before the alert. _[list_deploys c12]_
- **e4** (single, supports h1, usable): Commit diff shows app/handlers/checkout.py added 'code = request.json['discount_code']' with no null/key check. _[get_commit_diff c13]_
- **e5** (single, supports h1, usable): ERROR logs show 'Traceback ... File "app/pricing.py", line 41, in total TypeError: unsupported operand type(s)' from 05:21:25 to 05:21:55. _[search_logs c15]_
- **e6** (single, contradicts h2, usable): orders error_rate is normal (0.004 max, no sustained departure). _[query_metrics c4]_
- **e7** (single, contradicts h2, usable): orders latency_p95 is normal (0.115 max, no sustained departure). _[query_metrics c5]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-6dd'} - status awaiting_approval, expires 07:23:14 UTC, needs role `approver`

## Summary
The gateway error rate spiked at 05:21:10 UTC to 0.139, while all downstream services (orders, payments, inventory, notifications) remained normal. A gateway release at 05:21:03 (commit 42ef3403d1) introduced a code change in checkout.py that accesses request.json['discount_code'] without validation, causing a TypeError in pricing.py and 500 errors. This is a code_change root cause in the gateway service.

_Cost: 39186 tokens, 19 model calls, 17 tool calls, ₹0.4996, 24.7s_