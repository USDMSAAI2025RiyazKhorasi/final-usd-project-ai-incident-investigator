# Preliminary investigation report: C0-sc-038-r3

**Root cause:** code change in **gateway**. The 02:50:55 UTC release introducing discount code checkout passed an invalid value to pricing.py, causing a TypeError and 5xx errors starting at 02:51:15.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 7.00, calibrated 0.85

## Hypotheses (ranked)
1. code_change in gateway (h1): The 02:50:55 UTC release introducing discount code checkout passed an invalid value to pricing.py, causing a TypeError and 5xx errors starting at 02:51:15.
2. config_change in gateway (h2): A configuration change in the same release could have altered discount or pricing behavior.
3. code_change in orders (h3): Orders could be the root cause if it calls pricing logic, but orders metrics are normal and it does not call gateway.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate fired on gateway at 02:51:57 UTC: gateway 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): gateway error_rate went up at 02:51:05 (normal 0.002, now 0.153). _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): gateway release d-6c8 at 2026-10-12 02:50:55 by r.iyer with commit 7dba2b2dd9 feat: apply discount codes at checkout. _[list_deploys c10]_
- **e4** (single, supports h1, usable): Commit diff shows app/handlers/checkout.py now does code = request.json['discount_code']. _[get_commit_diff c11]_
- **e5** (single, supports h1, usable): 10x ERROR in gateway from 02:51:15 to 02:52:25: Traceback in app/pricing.py line 41, in total TypeError: unsupported operand type(s). _[search_logs c14]_
- **e6** (single, supports h1, usable): 10 matching lines in 1 pattern for gateway ERROR matching 'pricing.py': Traceback in app/pricing.py line 41, in total TypeError: unsupported operand type(s). _[search_logs c15]_
- **e7** (single, contradicts h2, usable): orders error_rate is normal (0.000 now, max 0.006). _[query_metrics c4]_
- **e8** (single, contradicts h2, usable): orders latency_p95 is normal (0.113 now, max 0.117). _[query_metrics c5]_
- **e9** (single, contradicts h3, usable): notifications error_rate is normal (0.003 now, max 0.005). _[query_metrics c18]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-bd5'} - status awaiting_approval, expires 07:33:56 UTC, needs role `approver`

## Summary
The gateway error_rate spiked to 0.153 at 02:51:05, one minute after a release at 02:50:55 that added discount code checkout support. Gateway logs show a TypeError in app/pricing.py line 41 starting at 02:51:15, indicating the new feature passed an invalid type to pricing logic. No other service shows sustained anomalies, ruling out downstream or dependency issues.

_Cost: 73993 tokens, 27 model calls, 18 tool calls, ₹0.9293, 16.1s_