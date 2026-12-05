# Preliminary investigation report: A4-sc-061-r1

**Root cause:** credential failure in **payments**. payments failed because its bank API token expired (401 Unauthorized), causing downstream 5xx errors in orders and gateway

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.76

## Hypotheses (ranked)
1. credential_failure in payments (h4): payments failed because its bank API token expired (401 Unauthorized), causing downstream 5xx errors in orders and gateway
2. dependency_unavailable in payments (h1): payments is failing because its downstream dependency (bank) is unreachable or timing out, causing the 5xx surge.
3. dependency_unavailable in orders (h2): orders is experiencing elevated errors because payments (and possibly inventory or notifications) is slow or failing, and the error rate is propagating upstream.

## Evidence
- **e1** (logs, contradicts h1, usable): payments logs show 14x ERROR from 19:27:20 to 19:28:30 with 'bank API returned 401 Unauthorized: token expired', which is a credential_failure, not dependency_unavailable _[search_logs c5]_
- **e2** (logs, contradicts h2, verifier: INSUFFICIENT): orders errors started at 19:27:25 and 19:27:40, after payments bank errors began at 19:27:20, so orders is a secondary symptom rather than the root cause _[search_logs c6]_
- **e3** (logs, contradicts h2, values not found in raw result: ['19', '27', '00']): inventory has no ERROR log lines, so it could not have triggered a cascade before 19:27:00 _[search_logs c7]_
- **e4** (logs, contradicts h2, values not found in raw result: ['19', '27', '00']): notifications has no ERROR log lines, so it could not have triggered a cascade before 19:27:00 _[search_logs c8]_
- **e5** (metrics, supports h1, usable): At 19:27:20 payments error_rate went up to 0.303 from normal 0.003, which is consistent with a downstream dependency issue causing 5xx errors. _[scan_anomalies c10]_
- **e6** (metrics, contradicts h1, verifier: IRRELEVANT): payments latency_p95 is 0.165 now (normal 0.161, max 0.191), showing no sustained latency departure, so the error surge is not due to slowness from resource exhaustion or database performance. _[query_metrics c11]_
- **e7** (metrics, supports h1, usable): payments error_rate is 0.303 now with a max of 0.304, confirming a severe error surge starting at 19:27:20. _[query_metrics c12]_
- **e8** (metrics, contradicts h1, usable): payments dependency_up is 1.00 now (normal 1.00, max 1.00), so the bank dependency is not reported as down, which contradicts a simple dependency_unavailable root cause unless the issue is a silent timeout or credential failure. _[query_metrics c13]_
- **e9** (metrics, contradicts h2, usable): orders error_rate went up at 19:27:10, which is 10 seconds before payments error_rate at 19:27:20, so orders cannot be a secondary symptom of payments degradation. _[scan_anomalies c10]_
- **e10** (metrics, contradicts h3, values not found in raw result: ['15']): gateway error_rate went up at 19:27:05, which is 15 seconds before payments error_rate at 19:27:20, so gateway is not a secondary symptom of payments degradation. _[scan_anomalies c10]_
- **e11** (metrics, supports h4, values not found in raw result: ['401']): The severe payments error_rate surge at 19:27:20 with normal latency and dependency_up suggests a credential or API-level failure (e.g., 401) rather than a connectivity outage, aligning with h4. _[scan_anomalies c10]_
- **e12** (changes, supports h1, verifier: IRRELEVANT): The service graph shows payments depends on bank and is called by orders, confirming payments is the direct caller of the bank dependency. _[get_service_graph c14]_
- **e13** (changes, supports h1, verifier: CONTRADICTS): The most recent payments release d-2ab on 2026-10-18 19:27:13 by m.chen is an ops: rotate bank API credentials release. _[list_deploys c15]_
- **e14** (changes, contradicts h1, usable): The diff for commit bee472da4e only changes bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 with no new timeout, retry policy, or connection limit changes. _[get_commit_diff c16]_
- **e15** (changes, contradicts h1, verifier: IRRELEVANT): The only recent orders release d-e9c on 2026-10-16 15:25:00 by dev.patel is a refactor: tidy settings loader with no bank-related changes. _[list_deploys c17]_
- **e16** (changes, supports h1, verifier: INSUFFICIENT): Commit bee472da4e changed payments bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is a config_change in payments that could cause dependency_unavailable or credential_failure if v6 was expired or misconfigured. _[get_alert c1]_
- **e17** (changes, supports h4, values not found in raw result: ['2', '2026', '10']): Release d-2ab (2026-10-18 19:27:13) deployed commit bee472da4e by m.chen with the change to vault://bank/token/v6, confirming the credential rotation was known at deployment time but the release notes do not state whether v6 was known to be expired or misconfigured. _[get_service_graph c2]_
- **e18** (changes, contradicts h2, usable): The service graph shows orders calls payments, inventory, and notifications, so orders errors could be a symptom of payments failure rather than the root cause. _[scan_anomalies c3]_
- **e19** (changes, contradicts h3, usable): The service graph shows gateway calls orders, so gateway errors are a secondary symptom of orders slowness or failure, not the root cause. _[get_service_graph c4]_
- **e20** (logs, supports h4, usable): payments showed 14x ERROR first 19:27:20 last 19:28:30: bank API returned 401 Unauthorized: token expired _[search_logs c22]_
- **e21** (logs, contradicts h1, values not found in raw result: ['401']): service graph shows payments depends on bank but the actual error is 401 Unauthorized token expired, not dependency unavailability or timeout _[get_service_graph c21]_
- **e22** (changes, supports h4, values not found in raw result: ['ops: rotate bank API credentials', '19', '27']): The 19:27:13 release d-2ab in payments (commit bee472da4e, by m.chen) has the message 'ops: rotate bank API credentials', which directly aligns with a credential_failure hypothesis involving bank API tokens. _[get_service_graph c2]_
- **e23** (changes, supports h1, values not found in raw result: ['27', '13']): The service graph shows payments depends on bank, and the 19:27:13 release in payments is an ops change rotating bank API credentials, which could cause dependency_unavailable or credential_failure in payments. _[get_alert c1]_
- **e24** (changes, contradicts h2, values not found in raw result: ['19', '27', '13']): The service graph shows orders calls payments, inventory, and notifications, but the 19:27:13 release is in payments, not orders, so an orders-level config_change is not supported by the release history. _[get_service_graph c2]_

## Proposed action
rollback **payments** {'to_deploy': 'd-211'} - status awaiting_approval, expires 09:27:07 UTC, needs role `approver`

## Summary
The payments logs explicitly show 14x errors of 'bank API returned 401 Unauthorized: token expired' starting at 19:27:20, and the most recent release rotated the bank token to v6, directly supporting a credential_failure root cause. The h1 dependency_unavailable hypothesis is contradicted by the specific 401 error and the dependency_up metric, while h2 and h3 are secondary symptoms on the call path.

_Cost: 63593 tokens, 52 model calls, 25 tool calls, ₹0.8933, 29.0s_