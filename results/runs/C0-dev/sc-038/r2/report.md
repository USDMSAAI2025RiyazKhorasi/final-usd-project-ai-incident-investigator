# Preliminary investigation report: C0-sc-038-r2

**Root cause:** code change in **gateway**. The gateway release at 02:50:55 introduced a code change that caused a TypeError in app/pricing.py, leading to 5xx errors starting at 02:51:05.

**Gate:** pass  |  confidence: stated 0.90, agreement n/a, evidence margin 5.00, calibrated 0.84

## Hypotheses (ranked)
1. code_change in gateway (h1): The gateway release at 02:50:55 introduced a code change that caused a TypeError in app/pricing.py, leading to 5xx errors starting at 02:51:05.
2. config_change in gateway (h2): A configuration change in the gateway release could have caused the pricing.py TypeError, though the commit diff points to a code change.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on gateway fired at 02:51:57 UTC with gateway 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): gateway error_rate went up at 02:51:05 (normal 0.002, now 0.153). _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): gateway release d-6c8 at 2026-10-12 02:50:55 by r.iyer with commit 7dba2b2dd9: feat: apply discount codes at checkout. _[list_deploys c16]_
- **e4** (single, supports h1, usable): Commit diff shows app/handlers/checkout.py with code = request.json['discount_code'] added. _[get_commit_diff c17]_
- **e5** (single, supports h1, usable): gateway logs show 10x ERROR from 02:51:15 to 02:52:25: Traceback in app/pricing.py line 41, TypeError: unsupported operand type(s). _[search_logs c21]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-bd5'} - status awaiting_approval, expires 07:33:40 UTC, needs role `approver`

## Summary
The gateway error rate spiked at 02:51:05 to 0.153, just after a gateway release at 02:50:55 that introduced discount code handling. Logs confirm a TypeError in app/pricing.py at the same time. All downstream services remain normal, indicating the root cause is a code change in the gateway service.

_Cost: 54486 tokens, 23 model calls, 21 tool calls, ₹0.6851, 15.1s_