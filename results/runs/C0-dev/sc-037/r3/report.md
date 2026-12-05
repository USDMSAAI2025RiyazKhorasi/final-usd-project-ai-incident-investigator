# Preliminary investigation report: C0-sc-037-r3

**Root cause:** code change in **gateway**. The gateway release d-c50 (commit 0ec0342a77) added discount code handling in checkout.py which passes a string to pricing.py line 41, causing a TypeError and 5xx errors starting at 19:18:45.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 4.00, calibrated 0.84

## Hypotheses (ranked)
1. code_change in gateway (h1): The gateway release d-c50 (commit 0ec0342a77) added discount code handling in checkout.py which passes a string to pricing.py line 41, causing a TypeError and 5xx errors starting at 19:18:45.
2. dependency_unavailable in orders (h2): Orders could be slow or unavailable causing gateway errors, but orders metrics show no anomaly and no sustained departure from normal.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed gateway error_rate went up at 19:18:45 to 0.152 (normal 0.002). _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): list_deploys showed gateway release d-c50 at 2026-10-11 19:18:37 (commit 0ec0342a77) feat: apply discount codes at checkout just before the error spike. _[list_deploys c6]_
- **e3** (single, supports h1, usable): search_logs found 11x ERROR for gateway with Traceback in app/pricing.py line 41 TypeError: unsupported operand type(s) from 19:19:05 to 19:20:05. _[search_logs c9]_
- **e4** (single, contradicts h2, usable): query_metrics for orders error_rate showed normal 0.002 with max 0.003 and no sustained departure from normal. _[query_metrics c4]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-ce0'} - status awaiting_approval, expires 07:33:18 UTC, needs role `approver`

## Summary
The gateway error spike at 19:18:45 is caused by a code change in release d-c50 (commit 0ec0342a77) that added discount code handling, leading to a TypeError in app/pricing.py line 41. Orders and other services show no anomalies, ruling out downstream dependency issues.

_Cost: 32609 tokens, 15 model calls, 13 tool calls, ₹0.4244, 10.1s_