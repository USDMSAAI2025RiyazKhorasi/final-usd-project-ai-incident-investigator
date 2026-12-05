# Preliminary investigation report: C0-sc-035-r1

**Root cause:** code change in **gateway**. The gateway release at 05:21:03 UTC (commit 42ef3403d1) added discount code handling in checkout.py that likely raises 5xx when discount_code is missing from the request JSON, causing the error_rate spike at 05:21:10 UTC.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 5.00, calibrated 0.83

## Hypotheses (ranked)
1. code_change in gateway (h1): The gateway release at 05:21:03 UTC (commit 42ef3403d1) added discount code handling in checkout.py that likely raises 5xx when discount_code is missing from the request JSON, causing the error_rate spike at 05:21:10 UTC.
2. code_change in orders (h2): An earlier orders release at 03:19:00 added request id to logs, but no metric departure was observed before the gateway error spike.
3. dependency_unavailable in payments (h3): payments depends on bank, but dependency_up remained 1.00 and no error spike was seen in payments before the gateway alert.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on gateway fired at 05:21:54 UTC with gateway 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): Earliest anomaly at 05:21:10 gateway error_rate went up from normal 0.002 to now 0.139. _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): Gateway release d-461 at 2026-10-11 05:21:03 by s.okafor with commit 42ef3403d1 feat: apply discount codes at checkout. _[list_deploys c16]_
- **e4** (single, supports h1, usable): Commit diff shows app/handlers/checkout.py +31 -4 with code = request.json['discount_code'] added. _[get_commit_diff c17]_
- **e5** (single, contradicts h2, usable): orders error_rate normal 0.002 now 0.004 with no sustained departure from normal. _[query_metrics c4]_
- **e6** (single, contradicts h3, usable): payments error_rate normal 0.002 now 0.001 with no sustained departure from normal. _[query_metrics c6]_
- **e7** (single, contradicts h2, usable): orders db_query_p95 normal 0.023 now 0.026 with no sustained departure from normal. _[query_metrics c10]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-6dd'} - status awaiting_approval, expires 07:22:49 UTC, needs role `approver`

## Summary
The gateway error_rate spiked at 05:21:10 UTC, seven seconds after a gateway release at 05:21:03 that introduced discount code handling in checkout.py. All downstream services (orders, payments, inventory, notifications) and their dependencies show no anomalies, indicating the problem is isolated to gateway. The most likely cause is a code_change bug where missing discount_code keys in the request JSON cause 5xx responses.

_Cost: 78428 tokens, 27 model calls, 18 tool calls, ₹0.9801, 14.3s_