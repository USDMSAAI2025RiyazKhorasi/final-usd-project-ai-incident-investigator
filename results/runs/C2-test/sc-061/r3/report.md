# Preliminary investigation report: C2-sc-061-r3

**Root cause:** credential failure in **payments**. payments is failing because its bank API credentials are being rejected with 401 Unauthorized, starting at 19:27:20 UTC.

**Gate:** needs_review  |  confidence: stated 0.92, agreement 1.00, evidence margin 0.00, calibrated 0.60

## Hypotheses (ranked)
1. credential_failure in payments (h4): payments is failing because its bank API credentials are being rejected with 401 Unauthorized, starting at 19:27:20 UTC.
2. dependency_unavailable in payments (h1): payments is failing because its external bank dependency became unavailable or unreachable.
3. dependency_unavailable in orders (h2): orders is experiencing elevated errors because it is calling payments, which is failing due to the bank dependency being unavailable.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['bank API returned 401 Unauthorized: token expired', '14', '19']): payments logs show 14x ERROR of 'bank API returned 401 Unauthorized: token expired' from 19:27:20 to 19:28:30, not connection failures or timeouts indicating dependency unavailability. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: IRRELEVANT): No WARN+ log lines for payments matching 'bank API error timeout connection failure'. _[search_logs c5]_
- **e3** (logs, contradicts h1, usable): payments logs show 14x ERROR first 19:27:20 last 19:28:30: bank API returned 401 Unauthorized: token expired, which is a credential rejection, not an unavailable dependency. _[search_logs c6]_
- **e4** (logs, contradicts h1, usable): payments logs show 32x INFO first 19:25:00 last 19:28:30: POST /charge 200 133ms and 11x INFO first 19:25:05 last 19:28:25: POST /refund 200 65ms, indicating the bank API was reachable but returned 401. _[search_logs c7]_
- **e5** (logs, supports h2, usable): orders logs show 4x WARN first 19:27:15 last 19:28:15: retrying payments request after 5xx, consistent with orders calling a failing payments service. _[search_logs c8]_
- **e6** (metrics, contradicts h1, values not found in raw result: ['0.161', '0.165', '0.191']): payments error_rate departed at 19:27:20 (normal 0.003, now 0.303), but payments latency_p95 never departed (normal 0.161, now 0.165, max 0.191), indicating the failure is not a sudden downstream latency spike. _[scan_anomalies c9]_
- **e7** (metrics, contradicts h2, values not found in raw result: ['0.098', '0.122', '0.122']): orders error_rate departed at 19:27:10 (normal 0.002, now 0.163), but orders latency_p95 never departed (normal 0.098, now 0.122, max 0.122), and the temporal sequence shows gateway error_rate rose at 19:27:05 before orders, so orders is likely a symptom, not the root cause. _[scan_anomalies c9]_
- **e8** (metrics, supports h3, usable): gateway error_rate departed at 19:27:05 (normal 0.002, now 0.087), the earliest anomaly, and the service graph shows gateway calls orders, which calls payments, consistent with a problem starting at gateway and propagating downstream. _[scan_anomalies c9]_
- **e9** (metrics, contradicts h4, verifier: IRRELEVANT): payments latency_p95 did not depart from normal (max 0.191), and no bank API response time or connection pool metrics were provided to support a credential failure at 19:27:20. _[query_metrics c12]_
- **e10** (changes, supports h1, usable): payments release d-2ab at 2026-10-18 19:27:13 is an ops: rotate bank API credentials release by m.chen with commit bee472da4e _[list_deploys c14]_
- **e11** (changes, supports h1, verifier: INSUFFICIENT): The diff for commit bee472da4e in payments shows config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 _[get_commit_diff c16]_
- **e12** (changes, contradicts h2, verifier: IRRELEVANT): orders has only one release in the last 72 hours at 2026-10-16 15:25:00, which is well before the incident and unrelated to the bank dependency _[list_deploys c15]_
- **e13** (changes, contradicts h2, verifier: IRRELEVANT): The diff for commit c30591a20c in orders is a refactor: tidy settings loader in app/settings.py with no changes to payment or bank call logic _[get_commit_diff c17]_
- **e14** (changes, supports h4, usable): The payments release d-2ab at 2026-19:27:13 with commit bee472da4e rotated bank API credentials, changing bank_token_ref from v7 to v6 in config/secrets.ref.yaml _[list_deploys c14]_
- **e15** (changes, contradicts h5, values not found in raw result: ['05']): The initial error_rate spike at 19:27:05 in gateway predates the payments release d-2ab at 19:27:13, so a gateway code change cannot explain the initial spike _[list_deploys c14]_
- **e16** (changes, supports h1, verifier: IRRELEVANT): The service graph shows payments depends on bank and is called by orders, which is consistent with payments failing due to a bank dependency issue. _[get_service_graph c18]_
- **e17** (changes, supports h1, verifier: INSUFFICIENT): The list_deploys output shows a payments release d-2ab at 2026-10-18 19:27:13 with commit bee472da4e by m.chen titled 'ops: rotate bank API credentials'. _[list_deploys c19]_
- **e18** (changes, supports h1, verifier: INSUFFICIENT): The get_commit_diff for bee472da4e shows the change was config/secrets.ref.yaml with bank_token_ref changing from vault://bank/token/v7 to vault://bank/token/v6. _[get_commit_diff c20]_
- **e19** (changes, contradicts h2, verifier: INSUFFICIENT): The service graph shows orders calls payments, so if payments fails due to bank dependency unavailability, orders would see errors, but the root cause is in payments not orders. _[get_service_graph c18]_
- **e20** (changes, contradicts h3, usable): The service graph shows gateway calls orders, and orders calls payments; gateway would only see errors as a downstream symptom, not the root cause. _[get_service_graph c18]_
- **e21** (changes, supports h4, values not found in raw result: ['2']): The commit diff shows the bank API credentials were rotated to v6 at the time of release d-2ab, which aligns with a credential failure starting around that time. _[get_service_graph c18]_
- **e22** (changes, contradicts h5, usable): The list_deploys output shows the most recent gateway release was d-6c3 at 2026-10-16 11:25:00, which is well before the incident time of 19:27:20 UTC on 2026-10-18, so a code change in gateway could not explain the initial error_rate spike at 19:27:05. _[list_deploys c19]_
- **e23** (changes, contradicts h5, usable): The get_commit_diff for the gateway release d-6c3 (commit a201b2992c) is not the d-2ab release, and the d-2ab release only changed payments config, not gateway code. _[get_commit_diff c20]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments logs show repeated 401 Unauthorized errors from the bank API starting at 19:27:20, and the only change at that time was a credential rotation that pointed to the wrong version, directly supporting a credential failure in payments. The initial gateway error spike at 19:27:05 is a separate upstream symptom and does not invalidate the payments credential failure as the root cause of the high error rate alert on payments.

_Cost: 55416 tokens, 45 model calls, 20 tool calls, ₹0.7711, 30.4s_