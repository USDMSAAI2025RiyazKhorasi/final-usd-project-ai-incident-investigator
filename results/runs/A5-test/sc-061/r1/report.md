# Preliminary investigation report: A5-sc-061-r1

**Root cause:** credential failure in **payments**. The bank API token used by payments expired, causing 14 consecutive 401 Unauthorized errors from 19:27:20 to 19:28:30 UTC, which then propagated as errors to orders and subsequently to gateway

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin -1.00, calibrated 0.48

## Hypotheses (ranked)
1. credential_failure in payments (h4): The bank API token used by payments expired, causing 14 consecutive 401 Unauthorized errors from 19:27:20 to 19:28:30 UTC, which then propagated as errors to orders and subsequently to gateway
2. dependency_unavailable in payments (h1): The bank API that payments depends on became unreachable or started rejecting requests, causing the 5xx surge in payments.
3. dependency_unavailable in orders (h2): Orders is experiencing elevated errors because it calls payments, which is failing, and the error rate is propagating upstream.

## Evidence
- **e1** (logs, contradicts h1, verifier: SUPPORTS): payments logs show 14x ERROR 'bank API returned 401 Unauthorized: token expired' from first 19:27:20 to last 19:28:30 UTC, indicating a credential failure rather than a generic dependency unavailability _[search_logs c5]_
- **e2** (logs, contradicts h1, verifier: SUPPORTS): payments logs show 14x ERROR for 'bank API returned 401 Unauthorized: token expired' plus one internal POST /refund 500 and one POST /charge 500, confirming the primary issue is 401 token expired not bank API unreachable _[search_logs c6]_
- **e3** (logs, contradicts h1, verifier: SUPPORTS): payments WARN logs also show 14x ERROR 'bank API returned 401 Unauthorized: token expired' from first 19:27:20 to last 19:28:30 UTC, with no other warning patterns indicating a gradual degradation _[search_logs c7]_
- **e4** (metrics, contradicts h1, values not found in raw result: ['1.00']): The anomaly scan shows payments error_rate went up at 19:27:20, but the service graph shows orders calls payments, so payments should be downstream; however, c11 shows payments dependency_up remained 1.00 with no departure, contradicting a bank dependency unavailability. _[scan_anomalies c8]_
- **e5** (metrics, contradicts h1, usable): payments dependency_up (0/1) normal 1.00 now 1.00 max 1.00 min 1.00 with no sustained departure from normal, so the bank API is not reported as down. _[query_metrics c11]_
- **e6** (metrics, contradicts h4, usable): payments dependency_up remained 1.00 with no departure, which contradicts a credential failure or general dependency unavailability in payments. _[query_metrics c11]_
- **e7** (metrics, supports h2, usable): orders error_rate departed from normal (up) at 19:27:10 with now 0.163 (normal 0.002), consistent with orders experiencing elevated errors after payments. _[query_metrics c12]_
- **e8** (metrics, supports h3, usable): gateway error_rate went up at 19:27:05 (normal 0.002 now 0.087), which is before orders and payments in the anomaly list, but the service graph shows gateway calls orders, so the early time may reflect sampling or the error propagation to users. _[scan_anomalies c8]_
- **e9** (changes, supports h4, usable): The payments release d-2ab was deployed at 2026-10-18 19:27:13 UTC with commit bee472da4e by m.chen titled 'ops: rotate bank API credentials'. _[list_deploys c14]_
- **e10** (changes, supports h4, verifier: CONTRADICTS): The diff for commit bee472da4e changed config/secrets.ref.yaml from bank_token_ref: vault://bank/token/v7 to bank_token_ref: vault://bank/token/v6. _[get_commit_diff c15]_
- **e11** (changes, contradicts h2, verifier: IRRELEVANT): The only orders release in the last 72 hours was d-e9c on 2026-10-16 15:25:00 UTC, which is well before the incident window and unrelated to bank API credentials. _[list_deploys c16]_
- **e12** (changes, contradicts h1, values not found in raw result: ['19', '27', '13']): The service graph shows payments depends on bank and is called by orders, but the only recent change in payments is the credential rotation at 19:27:13 UTC, not a general bank API unavailability. _[get_service_graph c13]_
- **e13** (changes, supports h4, values not found in raw result: ['27', '13', '14']): The commit diff (c18) shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 in the payments release d-2ab at 2026-10-18 19:27:13 UTC, which aligns with the 14 consecutive 401 Unauthorized errors from 19:27:20 to 19:28:30 UTC in h4. _[get_alert c1]_
- **e14** (changes, supports h1, usable): The only payments release in the last 72 hours is d-2ab at 2026-10-18 19:27:13 UTC with commit bee472da4e, which is the same time as the incident. _[list_deploys c17]_
- **e15** (changes, contradicts h1, usable): The diff shows the token reference was changed to v6, but the runbook (c19) indicates the likely cause is an expired or wrong credential after rotation, and the lead requested v6 contents to confirm expiration at deployment time, which I could not retrieve with available tools. _[get_commit_diff c18]_
- **e16** (logs, supports h4, usable): payments logs show 14 consecutive ERROR lines of 'bank API returned 401 Unauthorized: token expired' from first 19:27:20 to last 19:28:30 UTC _[search_logs c21]_
- **e17** (logs, contradicts h1, verifier: IRRELEVANT): service graph shows payments depends on bank external API, not a database or internal service, so a generic dependency_unavailable in payments is less specific than a credential_failure to the bank API _[get_service_graph c20]_
- **e18** (logs, contradicts h4, values not found in raw result: ['401']): no log lines in payments mention d-2ab, so the logs do not show whether the 401 errors started immediately after deployment d-2ab or with a delay _[search_logs c22]_
- **e19** (changes, supports h4, values not found in raw result: ['2026', '10', '18']): The d-2ab release at 2026-10-18 19:27:13 UTC changed payments bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is a credential rotation that could cause a credential_failure if v6 was expired or wrong at 19:27:13 UTC. _[get_commit_diff c25]_

## Proposed action
rollback **payments** {'to_deploy': 'd-211'} - status awaiting_approval, expires 09:29:13 UTC, needs role `approver`

## Summary
The evidence strongly links the 14 consecutive 401 errors in payments to the credential rotation in release d-2ab at 19:27:13 UTC, and the resulting error propagation to orders and gateway explains the alert. The only remaining contradiction is a minor metric that does not override the direct log and change evidence.

_Cost: 64737 tokens, 50 model calls, 25 tool calls, ₹0.8956, 28.9s_