# Preliminary investigation report: C1-sc-065-r1

**Root cause:** credential failure in **payments**. The payments service started failing with bank 401 Unauthorized at 23:50:55 because a recent release rotated the bank API credentials to an invalid vault path (vault://bank/token/v6).

**Gate:** pass  |  confidence: stated 0.98, agreement 1.00, evidence margin 3.00, calibrated 0.80

## Hypotheses (ranked)
1. credential_failure in payments (h1): The payments service started failing with bank 401 Unauthorized at 23:50:55 because a recent release rotated the bank API credentials to an invalid vault path (vault://bank/token/v6).
2. dependency_unavailable in orders (h2): Orders could be considered failing because its dependencies (payments, inventory, notifications) are slow or erroring, but this is a downstream symptom, not the root cause.
3. dependency_unavailable in gateway (h3): Gateway errors are caused by calling the failing orders service, making it a symptom rather than the root cause.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies at c3 showed payments error_rate went up earliest at 23:50:55, before orders at 23:51:05 and gateway at 23:51:20. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): search_logs on payments at c5 found 15x ERROR with first/last 23:50:55/23:52:15 stating upstream bank responded 401 Unauthorized; credential rejected. _[search_logs c5]_
- **e3** (single, supports h1, usable): list_deploys at c6 showed a payments release at 2026-10-19 23:50:47 by dev.patel with message ops: rotate bank API credentials. _[list_deploys c6]_
- **e4** (single, supports h1, values not found in raw result: ['401']): get_commit_diff at c7 showed the commit changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is the invalid credential causing the 401. _[get_commit_diff c7]_

## Proposed action
rollback **payments** {'to_deploy': 'd-cf7'} - status awaiting_approval, expires 09:21:34 UTC, needs role `approver`

## Summary
The root cause is a credential_failure in the payments service: a release at 23:50:47 rotated the bank API token to an invalid vault path (v6), causing 401 Unauthorized errors from the bank starting at 23:50:55. This made payments error_rate spike to 0.302, which in turn caused orders and gateway to show high error rates as downstream symptoms.

_Cost: 20722 tokens, 14 model calls, 7 tool calls, ₹0.2891, 9.1s_