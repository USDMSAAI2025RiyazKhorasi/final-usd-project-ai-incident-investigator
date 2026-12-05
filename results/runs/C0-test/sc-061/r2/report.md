# Preliminary investigation report: C0-sc-061-r2

**Root cause:** credential failure in **payments**. The recent bank API credential rotation deployed at 19:27:13 changed the token reference to an expired v6 token, causing the bank to return 401 Unauthorized and payments to fail with a 5xx error rate of 30.3%.

**Gate:** pass  |  confidence: stated 0.99, agreement n/a, evidence margin 5.00, calibrated 0.82

## Hypotheses (ranked)
1. credential_failure in payments (h1): The recent bank API credential rotation deployed at 19:27:13 changed the token reference to an expired v6 token, causing the bank to return 401 Unauthorized and payments to fail with a 5xx error rate of 30.3%.
2. dependency_unavailable in orders (h2): Orders could be failing because it calls payments, inventory, and notifications, and a failure in any of these downstream services would propagate as errors in orders.
3. dependency_unavailable in gateway (h3): Gateway could be failing because it calls orders, and if orders is returning errors due to downstream issues, gateway would also show elevated error rates.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on payments fired at 19:28:01 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): Gateway error_rate went up at 19:27:05 (0.002 to 0.087), orders at 19:27:10 (0.002 to 0.163), and payments at 19:27:20 (0.003 to 0.303). _[scan_anomalies c3]_
- **e3** (single, supports h1, usable): List_deploys showed a payments release at 2026-10-18 19:27:13 by m.chen with commit bee472da4e titled 'ops: rotate bank API credentials'. _[list_deploys c15]_
- **e4** (single, supports h1, usable): get_commit_diff for bee472da4e showed config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6. _[get_commit_diff c17]_
- **e5** (single, supports h1, usable): search_logs for payments with level ERROR and query 'bank' found 14x ERROR first 19:27:20 last 19:28:30: bank API returned 401 Unauthorized: token expired. _[search_logs c18]_

## Proposed action
rollback **payments** {'to_deploy': 'd-211'} - status awaiting_approval, expires 09:11:33 UTC, needs role `approver`

## Summary
The root cause is a credential failure in the payments service caused by a recent deploy (19:27:13) that rotated the bank API token to an expired v6 reference. This produced 401 errors starting at 19:27:20, driving the payments 5xx error rate to 30.3%. The upstream gateway and orders error rate spikes are symptoms of this downstream failure.

_Cost: 50464 tokens, 21 model calls, 19 tool calls, ₹0.6405, 8.5s_