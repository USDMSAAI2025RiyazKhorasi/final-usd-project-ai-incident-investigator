# Preliminary investigation report: C2-sc-064-r3

**Root cause:** credential failure in **payments**. The payments service began failing with 401 Unauthorized from the bank gateway at 16:29:25 due to an expired token, causing downstream orders retries and the HighErrorRate alert.

**Gate:** pass  |  confidence: stated 0.95, agreement 1.00, evidence margin 2.00, calibrated 0.77

## Hypotheses (ranked)
1. credential_failure in payments (h4): The payments service began failing with 401 Unauthorized from the bank gateway at 16:29:25 due to an expired token, causing downstream orders retries and the HighErrorRate alert.
2. dependency_unavailable in payments (h1): The bank dependency became unavailable, causing payments to return 5xx errors and triggering the HighErrorRate alert.
3. dependency_unavailable in orders (h2): Orders is experiencing elevated errors because it calls the failing payments service, making it a downstream symptom rather than the root cause.

## Evidence
- **e1** (logs, contradicts h1, usable): payments logs show 12x ERROR from 16:29:25 to 16:30:30 of 'charge failed: 401 Unauthorized from bank gateway (expired token)' and 1x WARN of 'connection reset by peer while reading response (recovered)' at 16:28:55, with no bank connection failures, timeouts, or 5xx responses to a bank dependency. _[search_logs c7]_
- **e2** (logs, contradicts h2, verifier: SUPPORTS): orders logs show only 5x WARN of 'payments returned 503; retrying' from 16:29:55 to 16:30:20, which is a downstream symptom of the payments issue, not an independent root cause. _[search_logs c8]_
- **e3** (metrics, supports h1, usable): At 16:29:25 payments error_rate went up from normal 0.002 to 0.302, and at 16:29:30 gateway and orders error_rate went up, indicating payments failed first. _[scan_anomalies c10]_
- **e4** (metrics, supports h1, verifier: INSUFFICIENT): payments error_rate reached max 0.303 and min 0.000 with normal 0.002, confirming a severe error spike at 16:29:25. _[query_metrics c11]_
- **e5** (metrics, supports h1, verifier: IRRELEVANT): payments latency_p95 max 0.166 and min 0.120 with normal 0.137 shows no sustained latency departure, consistent with a hard error rather than slowness. _[query_metrics c12]_
- **e6** (metrics, contradicts h1, usable): payments dependency_up remained 1.00 with no sustained departure from normal, which contradicts the claim that the bank dependency became unavailable. _[query_metrics c13]_
- **e7** (changes, supports h4, values not found in raw result: ['2026', '10', '19']): The payments release d-1b7 at 2026-10-19 16:29:17 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, a config_change that aligns with the 16:29:25 credential_failure timing in h4. _[get_commit_diff c16]_
- **e8** (changes, contradicts h1, verifier: INSUFFICIENT): The service graph shows payments calls no other service and depends only on bank, so a bank dependency_unavailable is possible but the config diff points to a credential issue rather than a general unavailability. _[get_alert c1]_
- **e9** (changes, contradicts h1, verifier: INSUFFICIENT): The only recent payments release is the credential rotation at 16:29:17, not a general bank outage, making a simple dependency_unavailable less likely than a credential_failure. _[list_deploys c15]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): No recent gateway or shared bank client library releases in the last 72 hours, ruling out a code_change in a shared dependency as the cause. _[list_deploys c17]_
- **e11** (changes, supports h1, values not found in raw result: ['2026', '10', '19']): The diff for commit 88e6dacc49 shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml at 2026-10-19 16:29:17. _[get_commit_diff c19]_
- **e12** (changes, supports h1, values not found in raw result: ['401', '16', '29']): The change is a config change (ops: rotate bank API credentials) that updated the token reference, and the resulting 401 Unauthorized from the bank at 16:29:25 indicates a credential_failure in payments. _[get_commit_diff c19]_
- **e13** (changes, contradicts h2, usable): The service graph shows orders calls payments, so orders errors are a downstream symptom of payments failing, not an independent root cause. _[get_service_graph c20]_
- **e14** (changes, contradicts h3, usable): The service graph shows gateway calls orders, so gateway error rate is a downstream effect of orders failing, not an independent root cause. _[get_service_graph c20]_
- **e15** (logs, contradicts h1, usable): payments logs show 12x ERROR from 16:29:25 to 16:30:30 with message 'charge failed: 401 Unauthorized from bank gateway (expired token)' _[search_logs c23]_
- **e16** (logs, supports h4, usable): payments logs show 12x ERROR from 16:29:25 to 16:30:30 with message 'charge failed: 401 Unauthorized from bank gateway (expired token)' _[search_logs c23]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e1f'} - status awaiting_approval, expires 09:19:15 UTC, needs role `approver`

## Summary
The evidence shows a config change rotated the bank token to an older version (v6) at 16:29:17, and the payments service began returning 401 Unauthorized from the bank at 16:29:25, which is a credential_failure. Downstream services (orders and gateway) are merely symptoms of this root cause.

_Cost: 52536 tokens, 43 model calls, 23 tool calls, ₹0.7294, 26.6s_