# Preliminary investigation report: C2-sc-061-r1

**Root cause:** dependency unavailable in **payments**. The bank dependency became unavailable or slow starting around 19:27, causing payments to return 5xx and triggering the alert.

**Gate:** needs_review  |  confidence: stated 0.15, agreement 0.33, evidence margin -3.00, calibrated 0.10

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The bank dependency became unavailable or slow starting around 19:27, causing payments to return 5xx and triggering the alert.
2. credential_failure in payments (h4): The bank API credential rotation in release d-2ab (commit bee472da4e) at 19:27 changed the token reference to v6, which may be rejected by the bank, causing payments to fail and downstream order/gateway errors.
3. dependency_unavailable in orders (h2): Orders is experiencing elevated errors because it calls payments, which is failing, and this upstream failure is the root cause of the observed order and gateway error spikes.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['5', '19', '25']): The service graph shows payments depends on bank and is called by orders, but search_logs for payments returned no ALL, ERROR, or WARN log lines matching bank, timeout, 5xx, or connection between 19:25:00 and 19:28:31 UTC. _[get_service_graph c4]_
- **e2** (logs, contradicts h2, verifier: SUPPORTS): The service graph shows orders calls payments, but no payments logs indicate any bank or payment failure during the incident window, so orders cannot be failing due to a payments dependency issue. _[get_service_graph c4]_
- **e3** (logs, contradicts h3, usable): The service graph shows gateway calls orders, but without any evidence of orders or payments failure, gateway cannot be a downstream symptom of a payments dependency issue. _[get_service_graph c4]_
- **e4** (metrics, contradicts h1, verifier: SUPPORTS): scan_anomalies showed payments error_rate departed at 19:27:20, which is after gateway at 19:27:05 and orders at 19:27:10, so payments was not the first signal. _[scan_anomalies c9]_
- **e5** (metrics, contradicts h1, verifier: SUPPORTS): payments error_rate is 0.303 now with max 0.304, but this departure started at 19:27:20, the latest of the three services. _[query_metrics c10]_
- **e6** (metrics, contradicts h1, verifier: IRRELEVANT): payments latency_p95 is 0.165 now with no sustained departure from normal (max 0.191, min 0.119). _[query_metrics c11]_
- **e7** (metrics, contradicts h1, usable): payments dependency_up is 1.00 now with no sustained departure from normal (max 1.00, min 1.00), so the bank dependency is not reported as unavailable. _[query_metrics c12]_
- **e8** (changes, supports h1, verifier: CONTRADICTS): payments had a release d-2ab at 2026-10-18 19:27:13 by m.chen with message 'ops: rotate bank API credentials', which is exactly at the incident time and could explain bank call failures. _[list_deploys c13]_
- **e9** (changes, supports h1, verifier: CONTRADICTS): The commit bee472da4e changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, indicating a credential rotation that could cause credential_failure in payments if the v6 token is rejected. _[get_commit_diff c14]_
- **e10** (changes, contradicts h2, verifier: IRRELEVANT): orders had only one release d-e9c at 2026-10-16 15:25:00 by dev.patel with message 'refactor: tidy settings loader', which is well before the incident and does not touch bank call handling. _[list_deploys c15]_
- **e11** (changes, contradicts h2, verifier: IRRELEVANT): The commit c30591a20c only modified app/settings.py with a settings loader refactor and did not change any bank call or timeout behavior. _[get_commit_diff c16]_
- **e12** (changes, supports h4, verifier: INSUFFICIENT): The service graph shows payments depends on bank and is called by orders, with no other service calling bank directly, confirming a payments-side credential issue would propagate downstream to orders and gateway. _[get_alert c1]_
- **e13** (changes, supports h4, values not found in raw result: ['2026', '10', '18']): The commit diff for bee472da4e shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 at 2026-10-18 19:27:13 in release d-2ab, matching the incident time. _[get_service_graph c2]_
- **e14** (changes, supports h4, values not found in raw result: ['13']): The list_deploys output confirms release d-2ab (commit bee472da4e) was deployed at 2026-10-18 19:27:13, exactly when the incident started. _[scan_anomalies c3]_
- **e15** (changes, supports h4, values not found in raw result: ['19', '27']): The commit diff for d-2ab (bee472da4e) shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 at 19:27, which aligns with the incident time and supports the credential_failure hypothesis. _[get_commit_diff c22]_
- **e16** (changes, contradicts h1, verifier: SUPPORTS): The list_deploys shows no release named d-ab in the last 72 hours, so the lead's instruction to verify d-ab cannot be fulfilled and the claim that d-ab changed the token reference to v6 is unsupported by the release history. _[list_deploys c21]_
- **e17** (changes, contradicts h2, verifier: SUPPORTS): The service graph shows orders calls payments, so orders errors are downstream of payments failure, making orders a symptom rather than the root cause. _[get_service_graph c20]_
- **e18** (changes, contradicts h3, verifier: IRRELEVANT): The service graph shows gateway calls orders, so gateway errors are downstream of orders/payments failure, making gateway a symptom rather than the root cause. _[get_service_graph c20]_
- **e19** (logs, contradicts h4, values not found in raw result: ['19', '27', '13']): No WARN+ log lines for payments matched 'bank OR auth OR credential OR token OR 5xx OR error' between 19:27:13 and 19:28:31 UTC. _[search_logs c24]_
- **e20** (logs, contradicts h4, verifier: INSUFFICIENT): No ALL+ log lines for payments matched 'bank OR auth OR credential OR token OR rejected OR invalid OR timeout OR connection' in the same window. _[search_logs c25]_

## Open contradictions
- e7 against h1
- e8 against h1
- e9 against h1

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The h1 dependency_unavailable hypothesis is directly contradicted by e7 showing payments dependency_up remained 1.00, and by the credential rotation evidence in h4. We need log confirmation of bank call failures and exact change verification before accepting any root cause.

_Cost: 69821 tokens, 55 model calls, 25 tool calls, ₹0.9784, 31.3s_