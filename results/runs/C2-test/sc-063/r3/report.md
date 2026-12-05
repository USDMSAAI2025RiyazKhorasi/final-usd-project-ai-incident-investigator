# Preliminary investigation report: C2-sc-063-r3

**Root cause:** dependency unavailable in **payments**. payments could not reach the bank, causing 5xx errors and a spike in its error rate starting at 09:06:05.

**Gate:** needs_review  |  confidence: stated 0.15, agreement 1.00, evidence margin -2.00, calibrated 0.15

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments could not reach the bank, causing 5xx errors and a spike in its error rate starting at 09:06:05.
2. dependency_unavailable in orders (h2): orders began failing because it could not reach payments after 09:06:10, propagating the error rate increase observed in orders.
3. dependency_unavailable in gateway (h3): gateway error rate rose at 09:06:30 because it could not reach orders after orders started failing due to payments being unavailable.

## Evidence
- **e1** (logs, contradicts h1, verifier: SUPPORTS): payments logs show 9x ERROR first 09:06:10 last 09:07:05: charge failed: 401 Unauthorized from bank gateway (expired token), not a bank connection failure or timeout as claimed in h1 _[search_logs c6]_
- **e2** (logs, supports h2, usable): orders logs show 5x WARN first 09:06:20 last 09:07:05: retrying payments request after 5xx, confirming orders began failing after payments at 09:06:10 _[search_logs c7]_
- **e3** (logs, supports h3, usable): gateway logs show 5x WARN first 09:06:40 last 09:07:00: retrying orders request after 5xx, confirming gateway error rate rose after orders started failing _[search_logs c8]_
- **e4** (metrics, supports h1, usable): The anomaly scan shows payments error_rate went up at 09:06:05 (normal 0.002, now 0.802), which is consistent with h1's claim of a dependency_unavailable in payments starting at 09:06:05. _[scan_anomalies c10]_
- **e5** (metrics, contradicts h1, verifier: SUPPORTS): payments error_rate departed at 09:06:05 with a spike to 0.802, but this alone does not confirm a bank availability drop since no other metric shows a bank issue. _[query_metrics c11]_
- **e6** (metrics, contradicts h1, usable): payments dependency_up remained 1.00 with no sustained departure from normal, directly contradicting h1's claim that payments could not reach the bank. _[query_metrics c12]_
- **e7** (metrics, contradicts h4, values not found in raw result: ['401']): payments dependency_up remained 1.00 with no sustained departure from normal, directly contradicting h4's claim that a bank token expired and caused 401 errors. _[query_metrics c12]_
- **e8** (metrics, contradicts h1, verifier: IRRELEVANT): payments latency_p95 showed no sustained departure from normal (max 0.190, min 0.149, normal 0.168), contradicting the idea of a bank availability or latency drop. _[query_metrics c13]_
- **e9** (changes, contradicts h1, usable): The payments release at 2026-10-19 09:05:58 rotated bank API credentials, which is a configuration change affecting bank connectivity rather than a generic dependency unavailability. _[list_deploys c15]_
- **e10** (changes, supports h4, values not found in raw result: ['2026', '10', '19']): The commit diff for 5174884d20 shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 at 2026-10-19 09:05:58, directly before the 09:06:10 failure time in h4. _[get_commit_diff c16]_
- **e11** (changes, contradicts h2, verifier: IRRELEVANT): Orders had no release in the last 72 hours before the incident, only a release on 2026-10-17 03:05:00, so orders could not have been directly broken by a code or config change in this window. _[list_deploys c17]_
- **e12** (changes, contradicts h1, values not found in raw result: ['05', '58']): The commit diff at 2026-10-19 09:05:58 shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6, which is a config_change introducing a bad token version rather than the bank being unavailable. _[get_alert c1]_
- **e13** (changes, supports h4, values not found in raw result: ['2026', '10', '19']): The release at 2026-10-19 09:05:58 (commit 5174884d20) changed the bank token reference to v6, and the incident in payments began at 09:06:10, just 12 seconds after the release. _[get_service_graph c2]_
- **e14** (changes, supports h2, verifier: INSUFFICIENT): The service graph shows orders calls payments, so when payments fails due to the bad token, orders will see errors and its error rate will increase. _[get_service_graph c20]_
- **e15** (metrics, contradicts h1, values not found in raw result: ['58']): payments dependency_up was 1.00 with no sustained departure from normal in the 09:05:58 to 09:07:05 window. _[query_metrics c22]_
- **e16** (metrics, contradicts h1, values not found in raw result: ['58']): payments latency_p95 was 0.162 with no sustained departure from normal in the 09:05:58 to 09:07:05 window, max 0.190. _[query_metrics c23]_
- **e17** (metrics, contradicts h4, values not found in raw result: ['58']): payments dependency_up was 1.00 with no sustained departure from normal in the 09:05:58 to 09:07:05 window, contradicting a bank connectivity failure at 09:06:10. _[query_metrics c22]_
- **e18** (changes, contradicts h1, usable): The diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6, which is a config_change, not a code_change, and the commit message is 'ops: rotate bank API credentials', suggesting an intentional rotation rather than an expired token causing credential_failure. _[get_commit_diff c25]_
- **e19** (changes, contradicts h4, values not found in raw result: ['2026', '10', '19']): The diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 at 2026-10-19 09:05:58, which is a config_change in payments, but h4 claims a credential_failure caused by an expired bank token at 09:06:10, and the change to v6 does not by itself explain a 401 Unauthorized error without additional context on whether v6 is valid or expired. _[get_commit_diff c25]_
- **e20** (metrics, supports h1, usable): The service graph shows payments depends on the bank and orders depends on payments, which is consistent with a dependency_unavailable in payments causing downstream errors. _[get_alert c1]_
- **e21** (metrics, supports h1, values not found in raw result: ['09', '06', '10']): The anomaly scan shows orders and gateway error rates began rising after 09:06:10 and 09:06:30 respectively, which is consistent with a payments dependency failure propagating downstream. _[get_service_graph c2]_
- **e22** (metrics, contradicts h4, values not found in raw result: ['09', '06', '10']): The anomaly scan shows no direct error_rate or dependency_up anomaly in payments before 09:06:10, which contradicts the claim that payments began failing at 09:06:10 due to a credential_failure. _[get_service_graph c2]_

## Open contradictions
- e6 against h1
- e9 against h1
- e18 against h1

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
Hypothesis h1 is directly contradicted by evidence e6 showing payments dependency_up remained 1.00, and by e9 and e18 which point to a config_change in the bank token reference rather than a generic dependency unavailability. We need confirmation on whether the v6 token is valid to determine if the root cause is a config_change or a credential_failure.

_Cost: 69632 tokens, 52 model calls, 25 tool calls, ₹0.9701, 31.9s_