# Preliminary investigation report: C0-sc-064-r2

**Root cause:** credential failure in **payments**. The payments service's bank API token was rotated to an expired version (vault://bank/token/v6), causing 401 Unauthorized errors from the bank gateway starting at 16:29:25 UTC.

**Gate:** pass  |  confidence: stated 0.99, agreement n/a, evidence margin 5.00, calibrated 0.82

## Hypotheses (ranked)
1. credential_failure in payments (h1): The payments service's bank API token was rotated to an expired version (vault://bank/token/v6), causing 401 Unauthorized errors from the bank gateway starting at 16:29:25 UTC.
2. dependency_unavailable in orders (h2): Orders could be seen as failing because payments is down, but the root cause is upstream in payments.
3. dependency_unavailable in gateway (h3): Gateway shows elevated errors because it calls orders which calls payments, but it is only a symptom.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on payments fired at 16:30:05 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate departed from normal (0.002 to 0.302) at 16:29:25, before gateway and orders at 16:29:30. _[scan_anomalies c3]_
- **e3** (single, supports h1, usable): payments release d-1b7 (commit 88e6dacc49) deployed at 2026-10-19 16:29:17 by dev.patel with message 'ops: rotate bank API credentials'. _[list_deploys c12]_
- **e4** (single, supports h1, usable): Commit diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml. _[get_commit_diff c13]_
- **e5** (single, supports h1, usable): payments logs show 12x ERROR from 16:29:25 to 16:30:30: 'charge failed: 401 Unauthorized from bank gateway (expired token)'. _[search_logs c14]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e1f'} - status awaiting_approval, expires 09:13:11 UTC, needs role `approver`

## Summary
The payments service experienced a credential failure at 16:29:25 UTC when a bank API token rotation deployed an expired token (vault://bank/token/v6). This caused 401 Unauthorized errors from the bank gateway, leading to a 5xx error rate spike. Gateway and orders show elevated errors only because they call payments, making them symptoms rather than root causes.

_Cost: 36256 tokens, 17 model calls, 15 tool calls, ₹0.4680, 10.9s_