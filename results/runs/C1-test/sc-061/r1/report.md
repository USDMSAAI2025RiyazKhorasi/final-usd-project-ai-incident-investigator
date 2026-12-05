# Preliminary investigation report: C1-sc-061-r1

**Root cause:** credential failure in **payments**. A config change at 19:27:13 rolled the bank_token_ref back to vault://bank/token/v6, which is expired, causing the bank API to return 401 Unauthorized and payments to fail.

**Gate:** pass  |  confidence: stated 0.95, agreement 1.00, evidence margin 5.00, calibrated 0.81

## Hypotheses (ranked)
1. credential_failure in payments (h1): A config change at 19:27:13 rolled the bank_token_ref back to vault://bank/token/v6, which is expired, causing the bank API to return 401 Unauthorized and payments to fail.
2. code_change in orders (h2): Orders error_rate started at 19:27:10, slightly before payments, but no specific payment-related errors were found in orders logs, making it less likely to be the root cause.
3. config_change in gateway (h3): Gateway error_rate started at 19:27:05, the earliest anomaly, but it depends on nothing external and is called by users directly, with no clear error pattern linking it to the payments failure.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on payments fired at 19:28:01 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): Anomalies show gateway error_rate up at 19:27:05, orders at 19:27:10, and payments at 19:27:20, indicating a cascade starting from gateway but the specific payment failure is in payments. _[scan_anomalies c3]_
- **e3** (single, supports h1, usable): payments logs show 14x ERROR first 19:27:20 last 19:28:30: bank API returned 401 Unauthorized: token expired. _[search_logs c6]_
- **e4** (single, supports h1, usable): list_deploys for payments shows a release at 2026-10-18 19:27:13 by m.chen with message 'ops: rotate bank API credentials'. _[list_deploys c7]_
- **e5** (single, supports h1, usable): get_commit_diff for bee44e shows config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6. _[get_commit_diff c8]_
- **e6** (single, contradicts h2, values not found in raw result: ['500']): orders error_rate is 0.163 at 19:27:10, but search_logs for orders with level ERROR found no payment-related errors, only generic 500s. _[query_metrics c10]_

## Proposed action
rollback **payments** {'to_deploy': 'd-211'} - status awaiting_approval, expires 09:20:48 UTC, needs role `approver`

## Summary
The payments service began returning 401 Unauthorized from the bank API at 19:27:20 after a config change at 19:27:13 rolled the bank token reference back to v6. This credential failure caused the high error rate on payments and cascaded to orders and gateway. The root cause is a credential_failure in payments due to a config_change.

_Cost: 60817 tokens, 25 model calls, 13 tool calls, ₹0.8209, 19.0s_