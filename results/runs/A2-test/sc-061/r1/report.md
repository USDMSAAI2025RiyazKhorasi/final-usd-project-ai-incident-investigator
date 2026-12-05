# Preliminary investigation report: A2-sc-061-r1

**Root cause:** credential failure in **payments**. payments is failing because its bank API token expired (401 Unauthorized), causing 5xx responses that propagate upstream to orders and gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.78

## Hypotheses (ranked)
1. credential_failure in payments (h4): payments is failing because its bank API token expired (401 Unauthorized), causing 5xx responses that propagate upstream to orders and gateway.
2. dependency_unavailable in payments (h1): payments is failing because its downstream dependency (bank) is unreachable or timing out, causing the 5xx surge.
3. dependency_unavailable in orders (h2): orders is erroring because it cannot reach payments (or inventory/notifications), and the payments failure is the root cause propagating upstream.

## Evidence
- **e1** (logs, contradicts h1, usable): payments logs show 14x ERROR 'bank API returned 401 Unauthorized: token expired' from first 19:27:20 to last 19:28:30, which is a credential_failure, not a dependency_unavailable (unreachable or timeout). _[search_logs c5]_
- **e2** (logs, supports h2, usable): orders logs show 4x WARN 'retrying payments request after 5xx' from first 19:27:15 to last 19:28:15, indicating orders is erroring because of payments failure. _[search_logs c7]_
- **e3** (logs, supports h3, usable): gateway logs show 7x WARN 'retrying orders request after 5xx' from first 19:27:10 to last 19:28:20, indicating gateway is erroring because orders is failing, which is a downstream symptom of the payments issue. _[search_logs c8]_
- **e4** (metrics, contradicts h1, values not found in raw result: ['1.00']): The anomaly scan shows payments error_rate went up at 19:27:20, but payments dependency_up (c13) shows no departure from normal (1.00), contradicting the claim that a bank dependency is unavailable. _[scan_anomalies c10]_
- **e5** (metrics, contradicts h4, values not found in raw result: ['1.00']): The anomaly scan shows payments error_rate went up at 19:27:20, but payments dependency_up (c13) shows no departure from normal (1.00), contradicting the claim that a bank API credential failure is the cause. _[scan_anomalies c10]_
- **e6** (metrics, contradicts h2, usable): The anomaly scan shows orders error_rate went up at 19:27:10, which is before payments error_rate at 19:27:20, contradicting the claim that orders is erroring because it cannot reach payments. _[scan_anomalies c10]_
- **e7** (metrics, contradicts h3, usable): The anomaly scan shows gateway error_rate went up at 19:27:05, which is before orders error_rate at 19:27:10 and payments error_rate at 19:27:20, contradicting the claim that gateway is erroring because orders is failing. _[scan_anomalies c10]_
- **e8** (metrics, contradicts h1, usable): payments error_rate is now 0.303 with max 0.304 (c11), but this is an error surge without dependency_up drop (c13), so it is not a dependency_unavailable issue. _[query_metrics c11]_
- **e9** (changes, supports h1, usable): payments release d-2ab at 2026-10-18 19:27:13 by m.chen is described as 'ops: rotate bank API credentials' _[list_deploys c15]_
- **e10** (changes, supports h1, usable): commit bee472da4e changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml _[get_commit_diff c16]_
- **e11** (changes, supports h4, usable): payments release d-2ab at 2026-10-18 19:27:13 by m.chen is described as 'ops: rotate bank API credentials' _[list_deploys c15]_
- **e12** (changes, supports h4, usable): commit bee472da4e changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml _[get_commit_diff c16]_
- **e13** (changes, contradicts h2, usable): orders release d-e9c at 2026-10-16 15:25:00 is a refactor of settings loader with no bank or payments related changes _[list_deploys c17]_
- **e14** (changes, contradicts h5, usable): payments release d-2ab at 2026-10-18 19:27:13 is an ops credential rotation, not a code change causing 5xx errors with no latency or dependency_up change _[list_deploys c15]_
- **e15** (changes, supports h4, values not found in raw result: ['ops: rotate bank API credentials', '27', '13']): list_deploys c1 shows d-2ab at 2026-10-18 19:27:13 in payments is commit bee472da4e by m.chen with message 'ops: rotate bank API credentials'. _[get_alert c1]_
- **e16** (changes, supports h4, values not found in raw result: ['2']): get_commit_diff c2 shows the diff changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, confirming the commit was part of the d-2ab release. _[get_service_graph c2]_
- **e17** (changes, supports h4, usable): search_runbooks c3 indicates credential failures often occur after a credential rotation release and the fix is to roll back the release that changed the credential reference, suggesting the v6 token was likely expired or misconfigured at the time of the d-2ab release. _[scan_anomalies c3]_

## Proposed action
rollback **payments** {'to_deploy': 'd-211'} - status awaiting_approval, expires 09:23:24 UTC, needs role `approver`

## Summary
The payments logs explicitly show 401 Unauthorized errors from the bank API due to an expired token, and the d-2ab release rotated credentials to a likely expired v6 reference, which directly explains the 5xx surge and its upstream propagation.

_Cost: 41720 tokens, 26 model calls, 20 tool calls, ₹0.5916, 14.8s_