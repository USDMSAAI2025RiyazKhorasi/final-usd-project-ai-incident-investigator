# Preliminary investigation report: A6-sc-063-r1

**Root cause:** dependency unavailable in **payments**. payments is failing because its external bank dependency became unreachable, causing the 5xx surge.

**Gate:** needs_review  |  confidence: stated 0.55, agreement 1.00, evidence margin 2.00, calibrated 0.62

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments is failing because its external bank dependency became unreachable, causing the 5xx surge.
2. dependency_unavailable in orders (h2): orders is also erroring because it calls payments, which is now failing, so orders is a secondary symptom rather than the root cause.
3. resource_exhaustion in payments (h3): payments may be experiencing resource exhaustion (e.g., connection pool or memory limits) that prevents it from reaching the bank or handling requests.

## Evidence
- **e1** (investigator, supports h1, usable): payments error_rate departed from normal (0.002 to 0.802) at 09:06:05, the earliest anomaly before orders and gateway. _[scan_anomalies c5]_
- **e2** (investigator, supports h1, usable): payments release d-483 at 09:05:58 (commit 5174884d20 by dev.patel) is titled 'ops: rotate bank API credentials' and is the only release on the call path to the incident before 09:06:05. _[list_deploys c6]_
- **e3** (investigator, supports h1, verifier: CONTRADICTS): commit diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml. _[get_commit_diff c7]_
- **e4** (investigator, supports h1, verifier: CONTRADICTS): payments ERROR logs show 'charge failed: 401 Unauthorized from bank gateway (expired token)' first seen at 09:06:10. _[search_logs c9]_
- **e5** (investigator, contradicts h1, values not found in raw result: ['401']): payments dependency_up metric is 1.00 with no sustained departure from normal, which might suggest the bank dependency is still reachable at a health-check level despite 401 errors. _[query_metrics c8]_
- **e6** (investigator, contradicts h3, verifier: INSUFFICIENT): payments cpu is 0.214 normal to 0.244 now with no sustained departure from normal. _[query_metrics c10]_
- **e7** (investigator, contradicts h3, verifier: INSUFFICIENT): payments memory is 184 normal to 187 now with no sustained departure from normal. _[query_metrics c11]_
- **e8** (investigator, contradicts h3, verifier: INSUFFICIENT): payments db_pool_in_use is 3.12 normal to 2.64 now with no sustained departure from normal. _[query_metrics c12]_
- **e9** (investigator, supports h2, values not found in raw result: ['0.014', '0.450']): orders error_rate departed from normal (0.014 to 0.450) at 09:06:10, five seconds after payments, consistent with being a secondary symptom of calling payments. _[query_metrics c13]_
- **e10** (investigator, supports h2, values not found in raw result: ['0.003', '0.243']): gateway error_rate departed from normal (0.003 to 0.243) at 09:06:30, 20 seconds after payments, consistent with being a secondary symptom of calling orders which calls payments. _[query_metrics c14]_
- **e11** (investigator, supports h1, verifier: IRRELEVANT): The service graph shows payments depends on an external bank and is called by orders, with no other service calls, making a bank dependency failure a plausible root cause. _[get_service_graph c15]_
- **e12** (investigator, supports h1, usable): Anomalies show payments error_rate jumped to 0.802 at 09:06:05, before orders and gateway, indicating payments is the first affected service. _[scan_anomalies c16]_
- **e13** (investigator, supports h1, values not found in raw result: ['483', '58']): The payments ERROR log shows 9x 'charge failed: 401 Unauthorized from bank gateway (expired token)' first seen at 09:06:10 and last at 09:07:05, which is after the d-483 deployment at 09:05:58 and aligns with a credential_failure rather than a code change at deployment time. _[search_logs c17]_
- **e14** (investigator, supports h1, usable): At 09:06:05 payments error_rate went up to 0.802 (normal 0.002), and at 09:06:10 orders error_rate went up to 0.450 (normal 0.014), showing payments was the first affected service before orders and gateway. _[scan_anomalies c19]_
- **e15** (investigator, contradicts h1, usable): At the time of the incident payments dependency_up was 1.00 with no sustained departure from normal, which contradicts the idea that the bank dependency was unreachable (dependency_unavailable). _[query_metrics c20]_
- **e16** (investigator, supports h1, usable): The d-483 release for payments at 2026-10-19 09:05:58 has commit 5174884d20 with message 'ops: rotate bank API credentials', which aligns with a dependency_unavailable or credential_failure in payments causing the 5xx surge. _[list_deploys c23]_
- **e17** (investigator, supports h2, values not found in raw result: ['09', '06', '10']): The service graph shows orders calls payments, so orders erroring at 09:06:10 is after payments at 09:06:05, making orders a secondary symptom rather than the root cause. _[get_service_graph c21]_
- **e18** (investigator, contradicts h3, verifier: SUPPORTS): The anomaly scan shows payments error_rate jumped to 0.802 at 09:06:05 with no prior latency or resource metric departure, and the release was a credential rotation, not a resource change. _[scan_anomalies c22]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The evidence points to payments as the first affected service and a credential rotation in d-483, but the contradiction that dependency_up remained 1.00 and the token diff suggests a config-level credential failure rather than a pure dependency unavailability means we need log and change details to confirm the exact failure mode before accepting.

_Cost: 79228 tokens, 45 model calls, 23 tool calls, ₹1.1190, 29.2s_