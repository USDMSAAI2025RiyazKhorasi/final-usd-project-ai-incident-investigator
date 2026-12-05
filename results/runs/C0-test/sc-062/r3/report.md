# Preliminary investigation report: C0-sc-062-r3

**Root cause:** credential failure in **payments**. The payments service failed because a recent deploy rotated bank API credentials to an invalid vault path (v6), causing the bank to return 401 Unauthorized.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 5.00, calibrated 0.80

## Hypotheses (ranked)
1. credential_failure in payments (h1): The payments service failed because a recent deploy rotated bank API credentials to an invalid vault path (v6), causing the bank to return 401 Unauthorized.
2. code_change in payments (h2): The code change in the deploy introduced a bug in credential handling that caused 5xx errors.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on payments fired at 02:27:21 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate went up at 02:26:45 (normal 0.002, now 0.278), preceding orders at 02:27:05 and gateway at 02:27:10. _[scan_anomalies c3]_
- **e3** (single, supports h1, usable): payments release d-1ef at 2026-10-19 02:26:38 by r.iyer with commit 4ebcd101f3 'ops: rotate bank API credentials' was the most recent deploy before the error spike. _[list_deploys c8]_
- **e4** (single, supports h1, usable): Commit diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml. _[get_commit_diff c9]_
- **e5** (single, supports h1, usable): payments logs show 8x ERROR from 02:26:45 to 02:27:50: 'upstream bank responded 401 Unauthorized; credential rejected'. _[search_logs c10]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e09'} - status awaiting_approval, expires 09:12:28 UTC, needs role `approver`

## Summary
The payments service experienced a credential failure after a deploy at 02:26:38 UTC rotated the bank API token to vault://bank/token/v6, which the bank rejected with 401 Unauthorized. This caused the error rate to spike at 02:26:45 UTC. The orders and gateway error rate increases are secondary effects from calling the failing payments service.

_Cost: 24916 tokens, 13 model calls, 11 tool calls, ₹0.3307, 7.3s_