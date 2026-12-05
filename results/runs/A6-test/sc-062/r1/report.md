# Preliminary investigation report: A6-sc-062-r1

**Root cause:** credential failure in **payments**. The bank API credentials were rotated in a release at 02:26:38 to vault://bank/token/v6, but the bank rejected requests with 401 Unauthorized starting at 02:26:45, causing a spike in payments error_rate and downstream failures in orders and gateway.

**Gate:** pass  |  confidence: stated 0.95, agreement 1.00, evidence margin 2.00, calibrated 0.77

## Hypotheses (ranked)
1. credential_failure in payments (h4): The bank API credentials were rotated in a release at 02:26:38 to vault://bank/token/v6, but the bank rejected requests with 401 Unauthorized starting at 02:26:45, causing a spike in payments error_rate and downstream failures in orders and gateway.
2. dependency_unavailable in payments (h1): The bank API that payments depends on became unreachable or started rejecting requests, causing a sudden spike in 5xx errors at 02:26:45.
3. dependency_unavailable in orders (h2): Orders began failing at 02:27:05 because it calls payments, which is now erroring out, so the root cause is the payments dependency failure rather than an independent orders issue.

## Evidence
- **e1** (investigator, contradicts h1, values not found in raw result: ['401']): payments error_rate departed from normal at 02:26:45 with value 0.278, but this was due to 401 errors, not dependency unavailability. _[scan_anomalies c5]_
- **e2** (investigator, contradicts h1, usable): payments logs at 02:26:45 show 'upstream bank responded 401 Unauthorized; credential rejected', which is a credential failure, not an unreachable dependency. _[search_logs c10]_
- **e3** (investigator, contradicts h1, values not found in raw result: ['2026', '19', '02']): commit 4ebcd101f3 at 2026-10-19 02:26:38 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, just 7 minutes before the error spike. _[get_commit_diff c12]_
- **e4** (investigator, contradicts h2, verifier: SUPPORTS): orders error_rate departed at 02:27:05, 20 seconds after payments error_rate at 02:26:45, showing orders failed as a downstream symptom of payments. _[scan_anomalies c5]_
- **e5** (investigator, contradicts h3, usable): gateway error_rate departed at 02:27:10, 25 seconds after orders at 02:27:05, showing gateway failed as a downstream symptom of orders. _[scan_anomalies c5]_
- **e6** (investigator, contradicts h1, usable): payments dependency_up remained 1.00 with no sustained departure, indicating the bank API was reachable but rejected credentials. _[query_metrics c9]_
- **e7** (investigator, contradicts h1, verifier: SUPPORTS): the only recent payments release at 2026-10-19 02:26:38 was 'ops: rotate bank API credentials', directly preceding the incident. _[list_deploys c11]_
- **e8** (investigator, supports h1, values not found in raw result: ['401']): the commit diff shows bank_token_ref was changed to vault://bank/token/v6, which likely caused the 401 Unauthorized errors observed in logs. _[get_commit_diff c12]_
- **e9** (investigator, supports h4, verifier: IRRELEVANT): The service graph shows payments depends on bank and is called by orders, confirming the downstream failure path described in h4. _[get_service_graph c14]_
- **e10** (investigator, supports h4, usable): The deploy at 02:26:38 is payments release d-1ef (commit 4ebcd101f3, by r.iyer): ops: rotate bank API credentials, which changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6. _[list_deploys c15]_
- **e11** (investigator, supports h4, usable): The commit diff shows only config/secrets.ref.yaml changed, with bank_token_ref updated from vault://bank/token/v7 to vault://bank/token/v6, and no other code or config changes in the release. _[get_commit_diff c16]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e09'} - status awaiting_approval, expires 09:31:47 UTC, needs role `approver`

## Summary
The evidence directly links the 02:26:38 credential rotation to the 02:26:45 401 errors in payments, and the subsequent orders and gateway failures are clearly downstream symptoms. There are no unresolved contradictions to the accepted hypothesis.

_Cost: 48644 tokens, 28 model calls, 16 tool calls, ₹0.6670, 18.1s_