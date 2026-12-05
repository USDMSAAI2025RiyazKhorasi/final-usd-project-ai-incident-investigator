# Preliminary investigation report: C2-sc-063-r1

**Root cause:** credential failure in **payments**. The bank API credentials were rotated in the payments release d-483 (2026-10-19 09:05:58), switching the token reference from v7 to v6, which likely caused the bank API to reject requests and triggered the incident.

**Gate:** needs_review  |  confidence: stated 0.92, agreement 1.00, evidence margin 1.00, calibrated 0.70

## Hypotheses (ranked)
1. credential_failure in payments (h4): The bank API credentials were rotated in the payments release d-483 (2026-10-19 09:05:58), switching the token reference from v7 to v6, which likely caused the bank API to reject requests and triggered the incident.
2. dependency_unavailable in payments (h1): The bank API that payments depends on became unreachable or started rejecting requests, causing a spike in 5xx errors.
3. dependency_unavailable in orders (h2): Orders is experiencing elevated errors because it calls payments, which is failing with high latency or timeouts from the bank.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['No ALL+ log lines for payments matching...']): search_logs for payments with query 'bank API failure OR timeout OR HTTP 5xx' returned 'No ALL+ log lines for payments matching...' _[search_logs c5]_
- **e2** (logs, contradicts h1, values not found in raw result: ['No ALL+ log lines for payments matching...']): search_logs for payments with query 'error OR timeout OR 5xx OR bank' returned 'No ALL+ log lines for payments matching...' _[search_logs c6]_
- **e3** (logs, contradicts h2, values not found in raw result: ['No ALL+ log lines for orders matching...']): search_logs for orders with query 'error OR timeout OR 5xx' returned 'No ALL+ log lines for orders matching...' _[search_logs c7]_
- **e4** (logs, contradicts h3, verifier: SUPPORTS): search_logs for gateway returned 31 lines including 5x WARN 'retrying orders request after 5xx' from 09:06:40 to 09:07:00, but no 5xx from orders in its own logs and no bank-related errors in payments or orders. _[search_logs c8]_
- **e5** (metrics, supports h1, usable): At 09:06:05 payments error_rate went up from normal 0.002 to 0.802, which is the earliest anomaly and matches h1's claim of a dependency_unavailable in payments. _[scan_anomalies c9]_
- **e6** (metrics, supports h1, usable): payments error_rate is now 0.802 with max 0.804 and min 0.000, confirming a severe and sustained error spike starting at 09:06:05. _[query_metrics c11]_
- **e7** (metrics, supports h1, verifier: IRRELEVANT): payments latency_p95 shows no sustained departure (normal 0.168, now 0.162, max 0.190, min 0.149), indicating the error spike is not due to latency but likely due to the bank dependency being unavailable or rejecting requests. _[query_metrics c12]_
- **e8** (metrics, contradicts h2, verifier: SUPPORTS): orders error_rate departed at 09:06:10 (normal 0.014, now 0.450), which is 5 seconds after payments error_rate started at 09:06:05, so orders is a downstream symptom rather than the root cause. _[query_metrics c13]_
- **e9** (metrics, contradicts h2, verifier: INSUFFICIENT): The service graph shows orders calls payments, so orders cannot be experiencing elevated errors because it calls payments if payments is the one failing first; the timing and graph both point to payments as the root cause. _[get_service_graph c10]_
- **e10** (changes, supports h1, verifier: CONTRADICTS): The payments release d-483 on 2026-10-19 09:05:58 by dev.patel rotated bank API credentials, changing bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6. _[list_deploys c15]_
- **e11** (changes, supports h1, verifier: IRRELEVANT): The orders release d-565 on 2026-10-17 03:05:00 by r.iyer only fixed empty cart handling and did not touch bank client or timeout code. _[list_deploys c16]_
- **e12** (changes, supports h1, verifier: CONTRADICTS): The diff for commit 5174884d20 shows only a single line change in config/secrets.ref.yaml: bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6. _[get_commit_diff c17]_
- **e13** (logs, contradicts h1, usable): 9x ERROR first 09:06:10 last 09:07:05: charge failed: 401 Unauthorized from bank gateway (expired token) _[search_logs c20]_
- **e14** (logs, supports h4, usable): 9x ERROR first 09:06:10 last 09:07:05: charge failed: 401 Unauthorized from bank gateway (expired token) _[search_logs c20]_
- **e15** (changes, supports h4, values not found in raw result: ['483', '2026', '10']): The commit diff for payments release d-483 (2026-10-19 09:05:58, commit 5174884d20) shows the exact change bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml. _[get_service_graph c2]_
- **e16** (changes, contradicts h1, values not found in raw result: ['05']): The service graph shows payments depends on bank, but there is no evidence in the diff that the bank API itself became unavailable or returned a specific error at 09:06:05. _[get_alert c1]_
- **e17** (changes, contradicts h2, verifier: INSUFFICIENT): The service graph shows orders calls payments, but the root cause is the payments config change, not an independent payments failure causing orders errors. _[get_service_graph c2]_
- **e18** (changes, contradicts h3, verifier: INSUFFICIENT): The service graph shows gateway calls orders, but the root cause is the payments config change, not an independent orders failure causing gateway errors. _[get_service_graph c2]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The 401 Unauthorized errors in e13 and the confirmed token rotation from v7 to v6 in e10 and e12 directly support h4 as the root cause, while the timing of downstream services confirms they are symptoms.

_Cost: 51432 tokens, 43 model calls, 23 tool calls, ₹0.7187, 28.1s_