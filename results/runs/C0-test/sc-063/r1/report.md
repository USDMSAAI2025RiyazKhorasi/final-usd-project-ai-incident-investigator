# Preliminary investigation report: C0-sc-063-r1

**Root cause:** credential failure in **payments**. The payments service's bank API credentials were rolled back to an expired token (v6) in a release at 09:05:58 UTC, causing 401 Unauthorized errors from the bank gateway starting at 09:06:10 UTC.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 5.00, calibrated 0.80

## Hypotheses (ranked)
1. credential_failure in payments (h1): The payments service's bank API credentials were rolled back to an expired token (v6) in a release at 09:05:58 UTC, causing 401 Unauthorized errors from the bank gateway starting at 09:06:10 UTC.
2. dependency_unavailable in orders (h2): Orders could be affected by a temporary bank outage, but the logs show a specific expired token error rather than a general unavailability.
3. code_change in gateway (h3): The gateway had a recent fix for empty cart handling, but the error timeline and logs point to payments as the origin.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on payments fired at 09:06:38 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate departed from normal at 09:06:05 (normal 0.002, now 0.802), before orders at 09:06:10 and gateway at 09:06:30. _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): The most recent deploy at 09:05:58 UTC was a payments release d-483 by dev.patel: ops: rotate bank API credentials. _[list_deploys c4]_
- **e4** (single, supports h1, usable): Commit diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 in the payments release. _[get_commit_diff c5]_
- **e5** (single, supports h1, usable): Log search found 9x ERROR first 09:06:10 last 09:07:05: charge failed: 401 Unauthorized from bank gateway (expired token). _[search_logs c8]_

## Proposed action
rollback **payments** {'to_deploy': 'd-3c2'} - status awaiting_approval, expires 09:12:35 UTC, needs role `approver`

## Summary
The root cause is a credential_failure in the payments service caused by a release at 09:05:58 UTC that rolled the bank token back to v6, which the bank rejected as expired. This produced 401 errors starting at 09:06:10, leading to an 80% error rate by 09:06:05. Orders and gateway are downstream symptoms.

_Cost: 21162 tokens, 12 model calls, 9 tool calls, ₹0.2750, 7.0s_