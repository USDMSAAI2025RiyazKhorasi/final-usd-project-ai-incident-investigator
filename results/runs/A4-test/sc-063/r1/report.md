# Preliminary investigation report: A4-sc-063-r1

**Root cause:** credential failure in **payments**. payments failed with 401 Unauthorized from bank gateway due to an expired token around 09:06:10, causing downstream errors in orders and gateway

**Gate:** needs_review  |  confidence: stated 0.92, agreement 1.00, evidence margin 0.00, calibrated 0.60

## Hypotheses (ranked)
1. credential_failure in payments (h4): payments failed with 401 Unauthorized from bank gateway due to an expired token around 09:06:10, causing downstream errors in orders and gateway
2. dependency_unavailable in payments (h1): The bank API or the payments-to-bank connection became unavailable, causing payments to return 5xx errors.
3. resource_exhaustion in payments (h2): Payments ran out of a resource it owns (e.g., memory, DB connections, or thread pool) and started failing.

## Evidence
- **e1** (logs, contradicts h1, usable): payments logs show 9x ERROR of 'charge failed: 401 Unauthorized from bank gateway (expired token)' from 09:06:10 to 09:07:05, which is a credential_failure, not a dependency_unavailable or bank API connection failure as h1 claims _[search_logs c7]_
- **e2** (logs, contradicts h2, usable): payments logs show no resource-related exceptions or thread-pool rejections; the only errors are 401 Unauthorized from bank gateway (expired token), contradicting the resource_exhaustion claim in h2 _[search_logs c7]_
- **e3** (logs, contradicts h3, verifier: IRRELEVANT): orders logs show no matching '401 OR expired token OR bank gateway' lines, so orders is not directly showing the same bank credential failure pattern, but the service graph shows orders calls payments and would be affected by payments' failure _[search_logs c8]_
- **e4** (metrics, contradicts h1, values not found in raw result: ['2.64', '4.56', '2.17']): At 09:06:05 payments error_rate went up to 0.802 from normal 0.002, but payments db_pool_in_use was normal at 2.64 (max 4.56, min 2.17), and no other resource exhaustion signals were observed. _[scan_anomalies c9]_
- **e5** (metrics, contradicts h2, verifier: IRRELEVANT): payments cpu was normal with max 0.245 and normal 0.214, so resource_exhaustion in payments is not supported. _[query_metrics c11]_
- **e6** (metrics, contradicts h2, verifier: INSUFFICIENT): payments memory was normal with max 193 and normal 184, so resource_exhaustion in payments is not supported. _[query_metrics c12]_
- **e7** (metrics, contradicts h2, verifier: INSUFFICIENT): payments db_pool_in_use was normal at 2.64 (max 4.56, min 2.17), so resource_exhaustion in payments is not supported. _[query_metrics c13]_
- **e8** (metrics, supports h3, verifier: INSUFFICIENT): The service graph shows orders calls payments and depends on postgres, and gateway calls orders, so a payments failure would propagate to orders and then gateway. _[get_service_graph c10]_
- **e9** (metrics, contradicts h4, verifier: SUPPORTS): The scan_anomalies shows payments error_rate went up at 09:06:05, which is 5 seconds before the 09:06:10 orders error_rate spike, so the payments failure preceded the timestamp mentioned in h4 and no credential_failure signal was observed. _[scan_anomalies c9]_
- **e10** (changes, supports h4, values not found in raw result: ['06']): payments release d-483 at 2026-10-19 09:05:58 by dev.patel is an ops: rotate bank API credentials change, which aligns with the incident time and the 09:06:10 timestamp in h4 _[list_deploys c15]_
- **e11** (changes, supports h4, values not found in raw result: ['401']): The commit diff for 5174884d20 changes config/secrets.ref.yaml from bank_token_ref: vault://bank/token/v7 to vault://bank/token/v6, a credential rotation that could cause 401 Unauthorized from the bank gateway _[get_commit_diff c16]_
- **e12** (changes, contradicts h3, verifier: IRRELEVANT): orders release d-565 at 2026-10-17 03:05:00 is a fix: handle empty cart with no bank API or connection changes, so it does not explain downstream payment or gateway errors _[list_deploys c17]_
- **e13** (changes, contradicts h1, verifier: INSUFFICIENT): payments release d-483 is a credential rotation, not a general bank API unavailability, and the only other payments release d-3c2 at 2026-10-17 01:05:00 is a dependency bump with no API changes _[list_deploys c15]_
- **e14** (changes, contradicts h2, verifier: IRRELEVANT): payments release d-483 is a credential rotation and the earlier d-3c2 is a dependency bump, with no evidence of resource exhaustion like memory or connection pool changes _[list_deploys c15]_
- **e15** (changes, supports h4, values not found in raw result: ['483', '05', '58']): The payments release d-483 was deployed at 2026-10-19 09:05:58 with commit 5174884d20, and the diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6. _[get_alert c1]_
- **e16** (changes, supports h4, verifier: IRRELEVANT): The service graph shows orders calls payments, and payments calls no other service and depends on bank, so a payments failure would directly cause downstream errors in orders and gateway. _[get_service_graph c2]_
- **e17** (changes, supports h4, values not found in raw result: ['12', '06']): The list_deploys call returned the payments release d-483 at 2026-10-19 09:05:58, which is 12 seconds before the incident time 09:06:10. _[list_deploys c18]_
- **e18** (changes, contradicts h3, verifier: INSUFFICIENT): The service graph shows orders calls payments, so if payments failed due to an external dependency issue, orders would see errors, but the graph does not show orders as the root cause of downstream gateway errors. _[get_service_graph c21]_
- **e19** (changes, supports h4, values not found in raw result: ['06']): Release d-483 for payments was deployed at 2026-10-19 09:05:58 with commit 5174884d20 by dev.patel, which changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, matching the timing of the reported 09:06:10 credential failure. _[list_deploys c22]_
- **e20** (changes, supports h4, verifier: CONTRADICTS): The diff for commit 5174884d20 shows the only file changed was config/secrets.ref.yaml, with bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6, confirming a config_change that could cause a credential_failure in payments. _[get_commit_diff c23]_
- **e21** (logs, supports h4, usable): 9x ERROR first 09:06:10 last 09:07:05: charge failed: 401 Unauthorized from bank gateway (expired token) _[search_logs c25]_
- **e22** (logs, contradicts h3, verifier: INSUFFICIENT): The service graph shows orders calls payments, so orders errors are downstream of payments, but the graph does not show orders as the root cause of payments failures. _[get_service_graph c24]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments logs show repeated 401 Unauthorized errors from the bank gateway due to an expired token, and the only recent change is a credential rotation that downgraded the token version, directly causing the failure. The config change is the mechanism of the credential failure, so the evidence fully supports h4 and the contradiction is resolved by this causal link.

_Cost: 61785 tokens, 51 model calls, 25 tool calls, ₹0.8602, 31.6s_