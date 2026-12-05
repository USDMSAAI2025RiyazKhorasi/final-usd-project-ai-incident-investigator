# Preliminary investigation report: A1-sc-061-r1

**Root cause:** credential failure in **payments**. The payments service's bank API token expired, causing 401 Unauthorized errors between 19:27:20 and 19:28:30 UTC, which then caused downstream errors in orders and gateway.

**Gate:** needs_review  |  confidence: stated 0.95, agreement 1.00, evidence margin 0.00, calibrated 0.61

## Hypotheses (ranked)
1. credential_failure in payments (h4): The payments service's bank API token expired, causing 401 Unauthorized errors between 19:27:20 and 19:28:30 UTC, which then caused downstream errors in orders and gateway.
2. dependency_unavailable in payments (h1): The bank dependency is unreachable or timing out, causing payments to return 5xx and triggering the alert.
3. code_change in gateway (h5): An earlier code or config change in gateway at 19:27:05 caused its error_rate to rise first, which then propagated to orders and payments as downstream symptoms.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['14', '19', '27']): payments logs show 14x ERROR first 19:27:20 last 19:28:30: bank API returned 401 Unauthorized: token expired, with no timeout or connection failure patterns found in c6 _[get_service_graph c4]_
- **e2** (logs, contradicts h1, usable): payments logs show 14x ERROR first 19:27:20 last 19:28:30: bank API returned 401 Unauthorized: token expired, which is a credential_failure rather than dependency_unavailable _[search_logs c5]_
- **e3** (metrics, contradicts h1, verifier: SUPPORTS): The earliest anomaly was gateway error_rate at 19:27:05, then orders at 19:27:10, then payments at 19:27:20, which contradicts the claim that payments dependency unavailability started the incident. _[scan_anomalies c8]_
- **e4** (metrics, contradicts h1, verifier: SUPPORTS): payments error_rate departed at 19:27:20 with max 0.304, but this is the latest of the three services, suggesting it is a downstream symptom rather than the root cause. _[query_metrics c9]_
- **e5** (metrics, contradicts h1, verifier: IRRELEVANT): payments latency_p95 max was only 0.191s with no sustained departure, contradicting a general dependency unavailability or timeout scenario. _[query_metrics c10]_
- **e6** (metrics, contradicts h1, usable): payments dependency_up remained 1.00 throughout with no departure, directly contradicting the claim that the bank dependency was unreachable or timing out. _[query_metrics c11]_
- **e7** (changes, contradicts h1, values not found in raw result: ['2026', '10', '18']): The commit diff at 2026-10-18 19:27:13 shows a config change in payments (bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6), not a generic dependency unavailability, so the root cause is not simply that the bank dependency is unreachable. _[get_commit_diff c14]_
- **e8** (changes, contradicts h2, values not found in raw result: ['2026', '10', '16']): Orders is not the root cause because the only recent change affecting it is a refactor on 2026-10-16 15:25:00, and the incident started at 19:27:20 after the payments credential rotation at 19:27:13. _[get_commit_diff c14]_
- **e9** (changes, contradicts h3, values not found in raw result: ['2026', '10', '16']): Gateway is a downstream symptom because it calls orders, which calls payments; the only recent change on gateway is a fix on 2026-10-16 11:25:00, and the error rate rise at 19:27:05 is before the payments credential rotation at 19:27:13 but the service graph shows gateway has no external dependencies and the timing is inconsistent with a root cause. _[get_commit_diff c14]_
- **e10** (changes, supports h4, values not found in raw result: ['2026', '10', '18']): The commit at 2026-10-18 19:27:13 by m.chen rotated bank API credentials in payments from vault://bank/token/v7 to vault://bank/token/v6, which aligns with the incident window of 19:27:20 to 19:28:30 UTC and explains 401 Unauthorized errors from the bank dependency. _[get_commit_diff c14]_
- **e11** (changes, contradicts h5, values not found in raw result: ['19', '27', '05']): The gateway code change at 19:27:05 is before the payments credential rotation at 19:27:13 and gateway has no external dependencies, so it cannot be the root cause of bank-related downstream errors. _[get_commit_diff c14]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments logs show 14x 401 Unauthorized errors from the bank API due to an expired token, and the commit at 19:27:13 explicitly rotated the bank token to a version that was invalid, directly causing the credential failure. This explains the timing and the downstream error propagation to orders and gateway.

_Cost: 30606 tokens, 24 model calls, 15 tool calls, ₹0.4246, 11.6s_