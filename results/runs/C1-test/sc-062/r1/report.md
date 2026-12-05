# Preliminary investigation report: C1-sc-062-r1

**Root cause:** credential failure in **payments**. The payments service failed because a recent release rotated the bank API credentials to an invalid token version (vault://bank/token/v6), causing upstream 401 Unauthorized errors.

**Gate:** pass  |  confidence: stated 0.95, agreement 1.00, evidence margin 4.00, calibrated 0.80

## Hypotheses (ranked)
1. credential_failure in payments (h1): The payments service failed because a recent release rotated the bank API credentials to an invalid token version (vault://bank/token/v6), causing upstream 401 Unauthorized errors.
2. config_change in payments (h2): A configuration change in the same release broke the service by pointing the bank token reference to the wrong vault path.
3. dependency_unavailable in orders (h3): Orders could be failing because it calls payments which is now returning errors, but this is a symptom rather than the root cause.

## Evidence
- **e1** (single, supports h1, verifier: INSUFFICIENT): Alert HighErrorRate on payments fired at 02:27:21 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate departed from normal (0.002 to 0.278) at 02:26:45, before orders (02:27:05) and gateway (02:27:10). _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): payments logs show 8x ERROR 'upstream bank responded 401 Unauthorized; credential rejected' from 02:26:45 to 02:27:50. _[search_logs c9]_
- **e4** (single, supports h1, usable): payments release d-1ef at 2026-10-19 02:26:38 by r.iyer with message 'ops: rotate bank API credentials' is the newest deploy before the error spike. _[list_deploys c10]_
- **e5** (single, supports h1, usable): Commit diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml. _[get_commit_diff c11]_
- **e6** (single, contradicts h3, verifier: IRRELEVANT): orders has no ERROR log lines matching 'bank', indicating the issue is not a broader bank dependency outage affecting multiple services. _[search_logs c12]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e09'} - status awaiting_approval, expires 09:20:58 UTC, needs role `approver`

## Summary
The payments service began erroring at 02:26:45 with 401 Unauthorized responses from the upstream bank API. The only change in the preceding 72 hours was a release at 02:26:38 that rotated bank API credentials to vault://bank/token/v6, which is an invalid token version. This is a credential_failure in the payments service. Orders and gateway errors are downstream symptoms.

_Cost: 41070 tokens, 23 model calls, 13 tool calls, ₹0.5454, 9.7s_