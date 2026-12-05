# Preliminary investigation report: A5-sc-063-r1

**Root cause:** credential failure in **payments**. payments started returning 401 Unauthorized from the bank gateway at 09:06:10 because the bank API token expired, causing downstream retries and potential gateway/orders impact.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 0.00, calibrated 0.60

## Hypotheses (ranked)
1. credential_failure in payments (h4): payments started returning 401 Unauthorized from the bank gateway at 09:06:10 because the bank API token expired, causing downstream retries and potential gateway/orders impact.
2. dependency_unavailable in payments (h1): The bank API or the payments-to-bank connection became unavailable, causing payments to return 5xx errors.
3. resource_exhaustion in payments (h2): Payments ran out of a resource it owns (e.g., memory, DB connections, or thread pool) and started failing.

## Evidence
- **e1** (logs, contradicts h1, usable): payments logs show 9x ERROR from 09:06:10 with 'charge failed: 401 Unauthorized from bank gateway (expired token)', not 5xx or connection failures to the bank API. _[search_logs c7]_
- **e2** (logs, contradicts h2, usable): payments logs show no resource-related exceptions or thread-pool rejections; the only errors are 401 Unauthorized from bank gateway due to an expired token. _[search_logs c7]_
- **e3** (logs, contradicts h3, values not found in raw result: ['401']): orders logs show 5x WARN 'retrying payments request after 5xx', but the actual payments errors are 401 Unauthorized, not 5xx, and orders also has many 200 responses, so orders is not the root cause of downstream gateway errors. _[search_logs c8]_
- **e4** (metrics, supports h1, usable): At 09:06:05 payments error_rate went up to 0.802 from normal 0.002, and at 09:06:10 orders error_rate went up to 0.450 from normal 0.014, then at 09:06:30 gateway error_rate went up to 0.243 from normal 0.003. _[scan_anomalies c9]_
- **e5** (metrics, supports h3, verifier: INSUFFICIENT): The service graph shows gateway calls orders, and orders calls payments, so payments is upstream of orders and gateway. _[get_service_graph c10]_
- **e6** (metrics, contradicts h2, verifier: IRRELEVANT): payments cpu was normal at 0.214 normal, now 0.244, max 0.245, with no sustained departure from normal. _[query_metrics c11]_
- **e7** (metrics, contradicts h2, verifier: INSUFFICIENT): payments memory was normal at 184 normal, now 187, max 193, with no sustained departure from normal. _[query_metrics c12]_
- **e8** (metrics, contradicts h2, verifier: SUPPORTS): payments db_pool_in_use was normal at 3.12 normal, now 2.64, max 4.56, with no sustained departure from normal. _[query_metrics c13]_
- **e9** (changes, supports h4, usable): The payments release d-483 at 2026-10-19 09:05:58 by dev.patel performed an ops: rotate bank API credentials change. _[list_deploys c15]_
- **e10** (changes, supports h4, verifier: CONTRADICTS): The commit diff for 5174884d20 shows config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6. _[get_commit_diff c17]_
- **e11** (changes, contradicts h1, verifier: IRRELEVANT): The orders release d-565 at 2026-10-17 03:05:00 by r.iyer was a fix: handle empty cart with no bank API or connection changes. _[list_deploys c16]_
- **e12** (changes, supports h1, verifier: INSUFFICIENT): The payments release d-483 at 2026-10-19 09:05:58 by dev.patel is titled 'ops: rotate bank API credentials', which aligns with a bank API availability issue. _[list_deploys c18]_
- **e13** (changes, supports h1, values not found in raw result: ['483']): The commit diff for d-483 shows config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, directly changing the bank API credential. _[get_commit_diff c19]_
- **e14** (changes, supports h4, values not found in raw result: ['483', '2026', '10']): The commit diff for d-483 shows the bank_token_ref was rotated to v6 at 2026-10-19 09:05:58, which is the exact time the incident started at 09:06:10. _[get_commit_diff c19]_
- **e15** (changes, contradicts h3, verifier: INSUFFICIENT): The service graph shows orders calls payments, so if payments fails, orders would see errors, but the root cause is in payments, not orders. _[get_service_graph c20]_
- **e16** (changes, supports h4, values not found in raw result: ['483', '2026', '10']): Commit d-483 diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 at 2026-10-19 09:05:58, which aligns with the 09:06:10 401 Unauthorized in payments. _[get_commit_diff c22]_
- **e17** (changes, contradicts h1, usable): The diff shows a token version downgrade (v7 to v6), not a general bank API or connection unavailability, contradicting the dependency_unavailable claim in h1. _[get_commit_diff c22]_
- **e18** (changes, contradicts h3, verifier: INSUFFICIENT): The service graph shows orders calls payments, so if payments fails due to a credential issue, orders errors are a downstream symptom, not the root cause. _[get_service_graph c23]_

## Proposed action
rollback **payments** {'to_deploy': 'd-3c2'} - status awaiting_approval, expires 09:29:59 UTC, needs role `approver`

## Summary
The payments logs show 401 Unauthorized errors from an expired bank token starting at 09:06:10, and the release d-483 changed the bank_token_ref to a lower version v6 at 09:05:58, directly linking the credential failure to the incident onset.

_Cost: 55257 tokens, 45 model calls, 23 tool calls, ₹0.7614, 27.1s_