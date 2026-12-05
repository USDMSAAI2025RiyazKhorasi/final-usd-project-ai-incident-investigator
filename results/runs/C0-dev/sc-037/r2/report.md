# Preliminary investigation report: C0-sc-037-r2

**Root cause:** code change in **gateway**. The gateway release d-c50 at 19:18:37 added a direct dictionary key access for discount_code in checkout.py, causing 500 errors when the field is absent.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 3.00, calibrated 0.83

## Hypotheses (ranked)
1. code_change in gateway (h1): The gateway release d-c50 at 19:18:37 added a direct dictionary key access for discount_code in checkout.py, causing 500 errors when the field is absent.
2. dependency_unavailable in orders (h2): orders depends on postgres and could be slow, but its error_rate and latency_p95 remained normal.
3. config_change in gateway (h3): A configuration change in a release broke the service, but the only recent change was a code commit.

## Evidence
- **e1** (single, supports h1, usable): The most recent gateway release d-c50 was deployed at 2026-10-11 19:18:37, 12 seconds before the error_rate departure at 19:18:45. _[list_deploys c14]_
- **e2** (single, supports h1, usable): Commit 0ec0342a77 by dev.patel on gateway added 'code = request.json['discount_code']' in app/handlers/checkout.py, which raises KeyError when the field is missing. _[get_commit_diff c15]_
- **e3** (single, supports h1, usable): gateway error_rate departed from normal 0.002 to 0.152 at 19:18:45 UTC. _[scan_anomalies c3]_
- **e4** (single, contradicts h2, usable): orders error_rate remained at normal 0.002 with max 0.003, no sustained departure from normal. _[query_metrics c5]_
- **e5** (single, contradicts h2, usable): gateway latency_p95 remained at normal 0.143 with max 0.159, no sustained departure from normal. _[query_metrics c10]_
- **e6** (single, contradicts h2, usable): gateway cpu remained at normal 0.201 with max 0.243, no sustained departure from normal. _[query_metrics c12]_
- **e7** (single, contradicts h2, usable): gateway memory remained at normal 175 with max 179, no sustained departure from normal. _[query_metrics c13]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-ce0'} - status awaiting_approval, expires 07:33:08 UTC, needs role `approver`

## Summary
The gateway error_rate spiked at 19:18:45 UTC immediately after release d-c50 at 19:18:37. The commit added a direct key access for discount_code in checkout.py, which causes 500 errors when the field is missing. All downstream services and gateway resource metrics remained normal, ruling out dependency or resource issues.

_Cost: 48177 tokens, 22 model calls, 18 tool calls, ₹0.6111, 22.7s_