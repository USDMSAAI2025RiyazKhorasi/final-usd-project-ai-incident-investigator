# Preliminary investigation report: C2-sc-064-r1

**Root cause:** credential failure in **payments**. The payments service began failing at 16:29:25 because its credentials for the bank external API were rejected (expired token), causing a 401 Unauthorized error and a subsequent spike in 5xx errors.

**Gate:** needs_review  |  confidence: stated 0.92, agreement 0.33, evidence margin 0.00, calibrated 0.52

## Hypotheses (ranked)
1. credential_failure in payments (h4): The payments service began failing at 16:29:25 because its credentials for the bank external API were rejected (expired token), causing a 401 Unauthorized error and a subsequent spike in 5xx errors.
2. dependency_unavailable in payments (h1): The payments service could not reach the bank dependency, causing its 5xx error rate to spike at 16:29:25.
3. dependency_unavailable in orders (h2): Orders began failing because it could not reach the payments service after payments started erroring at 16:29:25.

## Evidence
- **e1** (logs, supports h1, values not found in raw result: ['12', '16', '29']): payments logs show 12x ERROR first 16:29:25 last 16:30:30: charge failed: 401 Unauthorized from bank gateway (expired token) _[get_service_graph c4]_
- **e2** (logs, supports h1, verifier: CONTRADICTS): No WARN+ log lines for payments matching 'bank connection failure timeout network error' _[search_logs c5]_
- **e3** (logs, supports h1, usable): No ALL+ log lines for payments matching 'payment' before 16:29:25, indicating no prior payment-related errors _[search_logs c6]_
- **e4** (logs, contradicts h2, values not found in raw result: ['payment failure timeout error']): No WARN+ log lines for orders matching 'payment failure timeout error' around the incident time _[search_logs c7]_
- **e5** (logs, contradicts h2, values not found in raw result: ['16', '29', '25']): No evidence in orders logs of payment-related failures at or after 16:29:25 _[search_logs c8]_
- **e6** (metrics, supports h1, usable): payments error_rate departed from normal (up) at 16:29:25, rising from 0.002 to 0.302 (max 0.303). _[query_metrics c11]_
- **e7** (metrics, contradicts h1, verifier: IRRELEVANT): payments latency_p95 showed no sustained departure from normal (normal 0.137, now 0.152, max 0.166, min 0.120). _[query_metrics c12]_
- **e8** (metrics, contradicts h1, verifier: IRRELEVANT): payments db_pool_in_use showed no sustained departure from normal (normal 5.46, now 4.99, max 7.03, min 3.14). _[query_metrics c13]_
- **e9** (changes, supports h1, values not found in raw result: ['2026', '10', '19']): The payments release d-1b7 at 2026-10-19 16:29:17 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is a credential change that could cause the bank dependency to be unavailable. _[get_commit_diff c16]_
- **e10** (changes, supports h1, verifier: IRRELEVANT): The orders release d-1ab at 2026-10-17 11:27:00 is the only recent orders deploy and contains no changes to bank client configuration, timeout values, or retry logic. _[list_deploys c17]_
- **e11** (changes, supports h1, values not found in raw result: ['72', '29', '17']): list_deploys(service=payments, hours=72) returned 2 releases including payments release d-1b7 at 2026-10-19 16:29:17 (commit 88e6dacc49). _[get_alert c1]_
- **e12** (changes, supports h1, values not found in raw result: ['88']): get_commit_diff(sha=88e6dacc49) showed config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6. _[get_service_graph c2]_
- **e13** (changes, supports h1, values not found in raw result: ['14', '12', '401']): search_runbooks returned credential-errors#14 and credential-errors#12 indicating that an expired or wrong credential after a credential rotation release causes 401 Unauthorized and a sudden error rate rise. _[scan_anomalies c3]_
- **e14** (logs, contradicts h1, usable): The payments log shows 12x ERROR from 16:29:25 to 16:30:30 with message 'charge failed: 401 Unauthorized from bank gateway (expired token)', which indicates a credential_failure rather than a generic dependency_unavailable outage. _[search_logs c23]_
- **e15** (changes, supports h4, values not found in raw result: ['16', '29', '17']): The commit diff for d-1b7 at 16:29:17 shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6, confirming the release used the older token. _[get_commit_diff c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The evidence directly links the payments error spike to a 401 Unauthorized from an expired bank token, which is a credential_failure, and the h1 hypothesis is undermined by the explicit log message showing the root cause is the wrong token version.

_Cost: 55180 tokens, 45 model calls, 25 tool calls, ₹0.7649, 27.1s_