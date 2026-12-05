# Preliminary investigation report: C0-sc-061-r1

**Root cause:** config change in **payments**. A recent deploy rotated the bank API token to an expired v6 version, causing 401 Unauthorized errors and cascading 5xx failures.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 4.00, calibrated 0.80

## Hypotheses (ranked)
1. config_change in payments (h1): A recent deploy rotated the bank API token to an expired v6 version, causing 401 Unauthorized errors and cascading 5xx failures.
2. code_change in orders (h2): Orders could be seen as the source since its error rate rose first, but its logs only show generic 500s and it depends on payments which is the actual failure point.
3. dependency_unavailable in gateway (h3): Gateway error rate rose first at 19:27:05, but this is just propagation from orders which in turn failed due to payments.

## Evidence
- **e1** (single, supports h1, usable): payments logs show 14x ERROR 'bank API returned 401 Unauthorized: token expired' from 19:27:20 to 19:28:30 _[search_logs c11]_
- **e2** (single, supports h1, usable): payments release d-2ab at 2026-10-18 19:27:13 by m.chen with message 'ops: rotate bank API credentials' is the only recent deploy before the incident _[list_deploys c13]_
- **e3** (single, supports h1, usable): commit diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6, which corresponds to the expired token causing 401 errors _[get_commit_diff c14]_
- **e4** (single, supports h1, usable): scan_anomalies shows payments error_rate departed at 19:27:20, after gateway at 19:27:05 and orders at 19:27:10, confirming propagation from upstream _[scan_anomalies c3]_
- **e5** (single, contradicts h2, usable): orders logs show only generic 500 errors with no mention of bank API or token issues, indicating orders is not the root cause _[search_logs c12]_

## Proposed action
rollback **payments** {'to_deploy': 'd-211'} - status awaiting_approval, expires 09:11:24 UTC, needs role `approver`

## Summary
The root cause is a config_change in the payments service: a deploy at 19:27:13 rotated the bank API token to an expired v6 version (vault://bank/token/v6), causing 401 Unauthorized errors from the bank API starting at 19:27:20. This propagated to orders and gateway, which is why the alert fired on payments but the error rates appeared first in gateway and orders. The payments service is the true root cause because it owns the failing dependency credential.

_Cost: 33781 tokens, 16 model calls, 14 tool calls, ₹0.4392, 8.0s_