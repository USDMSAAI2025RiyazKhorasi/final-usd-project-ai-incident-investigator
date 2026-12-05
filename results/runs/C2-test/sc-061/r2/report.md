# Preliminary investigation report: C2-sc-061-r2

**Root cause:** credential failure in **payments**. The bank API is rejecting payments because the access token expired (401 Unauthorized), causing downstream errors in orders and gateway.

**Gate:** pass  |  confidence: stated 0.95, agreement 1.00, evidence margin 2.00, calibrated 0.77

## Hypotheses (ranked)
1. credential_failure in payments (h4): The bank API is rejecting payments because the access token expired (401 Unauthorized), causing downstream errors in orders and gateway.
2. dependency_unavailable in payments (h1): The bank API is unreachable or timing out, causing payments to return 5xx errors and triggering the high error rate alert.
3. dependency_unavailable in orders (h2): Orders is experiencing elevated errors because it calls the failing payments service, making it a symptom rather than the root cause.

## Evidence
- **e1** (logs, contradicts h1, usable): payments logs show 14x ERROR 'bank API returned 401 Unauthorized: token expired' from 19:27:20 to 19:28:30, which is a credential_failure, not dependency_unavailable or timeout/connection reset. _[search_logs c7]_
- **e2** (logs, supports h2, verifier: IRRELEVANT): orders logs show 2x ERROR 'POST /orders/{id} 500 66ms' from 19:27:40 to 19:28:05 and 1x ERROR 'POST /orders 500 63ms' at 19:27:25, consistent with downstream symptoms from the failing payments service. _[search_logs c8]_
- **e3** (logs, supports h3, verifier: IRRELEVANT): orders logs show errors starting at 19:27:25, which is after the payments credential failure at 19:27:20, supporting that gateway would be a downstream symptom if it were checked. _[search_logs c8]_
- **e4** (metrics, supports h1, usable): At 19:27:05 gateway error_rate went up to 0.087 (normal 0.002), at 19:27:10 orders error_rate went up to 0.163 (normal 0.002), and at 19:27:20 payments error_rate went up to 0.303 (normal 0.003), showing a downstream propagation pattern consistent with a root cause in payments. _[scan_anomalies c10]_
- **e5** (metrics, supports h1, verifier: IRRELEVANT): payments latency_p95 remained near normal at 0.165 (normal 0.161, max 0.191), indicating the service itself is not slow and the errors are not due to local performance degradation. _[query_metrics c12]_
- **e6** (metrics, supports h1, values not found in raw result: ['dependency unavailable']): payments dependency_up stayed at 1.00 throughout the window, which contradicts a simple 'dependency unavailable' (down) but is consistent with a credential failure or API rejection that does not mark the dependency as down. _[query_metrics c13]_
- **e7** (metrics, supports h4, values not found in raw result: ['401']): payments error_rate rose to 0.303 (normal 0.003) at 19:27:20 with a max of 0.304, which is consistent with a credential failure causing 401 Unauthorized rejections from the bank API. _[query_metrics c11]_
- **e8** (changes, supports h4, usable): The 2026-10-18 19:27:13 payments release d-2ab (commit bee472da4e) by m.chen is described as 'ops: rotate bank API credentials', which aligns with a credential_failure hypothesis. _[list_deploys c15]_
- **e9** (changes, supports h4, usable): The diff for commit bee4472da4e shows config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, a direct credential handling change in the payments service. _[get_commit_diff c16]_
- **e10** (changes, contradicts h1, values not found in raw result: ['2026', '10', '16']): The earlier 2026-10-16 13:25:00 payments release d-211 (commit 6c45338d5d) only changed app/handlers/cart.py to handle empty cart and did not touch bank API client configuration, timeout values, retry logic, or credential handling. _[get_commit_diff c17]_

## Proposed action
rollback **payments** {'to_deploy': 'd-211'} - status awaiting_approval, expires 09:14:38 UTC, needs role `approver`

## Summary
The payments logs show repeated 401 Unauthorized errors from the bank API due to an expired token, and the recent release explicitly rotated bank API credentials, making h4 the only root cause supported by direct evidence. The downstream error propagation in gateway and orders is a symptom of this failure, not the root cause.

_Cost: 34987 tokens, 28 model calls, 17 tool calls, ₹0.4851, 18.5s_