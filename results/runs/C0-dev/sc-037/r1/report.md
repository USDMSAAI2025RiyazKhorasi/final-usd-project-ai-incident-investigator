# Preliminary investigation report: C0-sc-037-r1

**Root cause:** code change in **gateway**. The most recent gateway release (19:18:37 UTC) added an unvalidated read of 'discount_code' from request.json, causing 5xx errors when the field is missing.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 3.00, calibrated 0.81

## Hypotheses (ranked)
1. code_change in gateway (h1): The most recent gateway release (19:18:37 UTC) added an unvalidated read of 'discount_code' from request.json, causing 5xx errors when the field is missing.
2. database_performance in orders (h2): orders database queries could be slow, but db_query_p95 shows no sustained departure from normal.
3. config_change in gateway (h3): A configuration change could have caused the error spike, but no config changes were found in the last 72 hours.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed gateway error_rate went up at 19:18:45 (normal 0.002, now 0.152), the earliest and only sustained departure. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): list_deploys showed gateway release d-c50 at 2026-10-11 19:18:37 by dev.patel, the only deploy in the last 72 hours and 8 minutes before the first anomaly. _[list_deploys c9]_
- **e3** (single, supports h1, usable): get_commit_diff for 0ec0342a77 showed app/handlers/checkout.py was modified to add 'code = request.json['discount_code']' without validation or a default value. _[get_commit_diff c10]_
- **e4** (single, contradicts h2, usable): query_metrics for orders error_rate showed normal 0.002, now 0.002, max 0.003, with no sustained departure from normal. _[query_metrics c4]_
- **e5** (single, contradicts h2, usable): query_metrics for orders latency_p95 showed normal 0.078, now 0.079, max 0.094, with no sustained departure from normal. _[query_metrics c5]_
- **e6** (single, contradicts h2, usable): query_metrics for gateway cpu showed normal 0.201, now 0.224, max 0.243, with no sustained departure from normal. _[query_metrics c14]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-ce0'} - status awaiting_approval, expires 07:32:45 UTC, needs role `approver`

## Summary
The only service with a sustained anomaly is gateway, whose error_rate spiked at 19:18:45. The only recent change is a code deploy at 19:18:37 that added an unvalidated read of 'discount_code' from request.json. All downstream services and resource metrics remain normal, making this a code_change root cause in gateway.

_Cost: 51982 tokens, 23 model calls, 21 tool calls, ₹0.6548, 8.9s_