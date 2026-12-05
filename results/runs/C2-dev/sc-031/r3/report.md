# Preliminary investigation report: C2-sc-031-r3

**Root cause:** dependency unavailable in **payments**. payments began failing because its bank dependency became unreachable or unresponsive around 01:14:15.

**Gate:** needs_review  |  confidence: stated 0.35, agreement 1.00, evidence margin 0.00, calibrated 0.40

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments began failing because its bank dependency became unreachable or unresponsive around 01:14:15.
2. resource_exhaustion in payments (h2): payments ran out of a resource it owns (e.g., memory or DB connections to its own store) causing the 5xx surge at 01:14:15.
3. database_performance in payments (h3): payments' own database queries slowed or failed, producing the 5xx errors starting at 01:14:15.

## Evidence
- **e1** (logs, supports h1, usable): 6x ERROR first 01:14:15 last 01:15:15: timeout after 50ms calling bank, and 4x ERROR first 01:14:30 last 01:15:10: POST /charge 500 101ms _[search_logs c7]_
- **e2** (logs, contradicts h2, usable): No ALL+ log lines for payments matching 'out of memory OR OOM OR connection pool OR exhausted' _[search_logs c8]_
- **e3** (logs, contradicts h3, verifier: IRRELEVANT): No ALL+ log lines for payments matching 'out of memory OR OOM OR connection pool OR exhausted' _[search_logs c8]_
- **e4** (metrics, contradicts h1, values not found in raw result: ['1.00']): The scan_anomalies call c10 shows payments error_rate went up at 01:14:15 with no prior anomaly, but dependency_up in c13 shows payments dependency_up remained at 1.00 with no sustained departure from normal. _[scan_anomalies c10]_
- **e5** (metrics, contradicts h1, values not found in raw result: ['0.139']): The query_metrics call c11 for payments error_rate shows it departed at 01:14:15 to 0.310, but c12 shows latency_p95 only rose to 0.139 with no sustained departure, which is inconsistent with a typical dependency timeout causing high latency. _[query_metrics c11]_
- **e6** (metrics, contradicts h1, verifier: IRRELEVANT): The query_metrics call c12 for payments latency_p95 shows no sustained departure from normal (max 0.149), contradicting the expectation that a bank dependency failure would cause elevated latency. _[query_metrics c12]_
- **e7** (metrics, contradicts h1, usable): The query_metrics call c13 for payments dependency_up shows normal 1.00, now 1.00, max 1.00, min 1.00 with no sustained departure from normal, directly contradicting h1's claim that the bank dependency became unreachable around 01:14:15. _[query_metrics c13]_
- **e8** (changes, supports h1, values not found in raw result: ['5']): The service graph shows payments depends on bank and is called by orders, with no internal service dependencies that could cause a 5xx surge. _[get_service_graph c14]_
- **e9** (changes, supports h1, values not found in raw result: ['15']): The payments release d-3b0 at 2026-10-10 01:14:05 is a config change to bank timeouts, deployed 10 seconds before the incident at 01:14:15. _[list_deploys c15]_
- **e10** (changes, supports h1, verifier: CONTRADICTS): The diff for commit 0c623877a8 shows bank_timeout_ms changed from 2000 to 50 ms in config/settings.yaml, which would cause bank calls to time out quickly and appear unreachable. _[get_commit_diff c16]_
- **e11** (changes, supports h1, verifier: IRRELEVANT): The orders release d-7df at 2026-10-07 20:12:00 is unrelated, as it is more than 72 hours before the incident and only adds request id to logs. _[list_deploys c17]_
- **e12** (changes, supports h1, verifier: IRRELEVANT): The service graph shows payments depends on bank and is called by orders, so a bank timeout would directly affect payments and then propagate to orders. _[get_service_graph c18]_
- **e13** (changes, supports h1, values not found in raw result: ['15']): The payments release d-3b0 was deployed at 2026-10-10 01:14:05, which is 10 seconds before the incident start time of 01:14:15. _[list_deploys c19]_
- **e14** (changes, supports h1, verifier: CONTRADICTS): The diff for commit 0c623877a8 shows config/settings.yaml changed bank_timeout_ms from 2000 to 50, a config change that could cause bank dependency failures. _[get_commit_diff c20]_
- **e15** (changes, supports h1, values not found in raw result: ['2026', '10', '10']): Commit 0c623877a8 changed bank_timeout_ms from 2000 to 50 ms in config/settings.yaml, and release d-3b0 (commit 0c623877a8 by r.iyer) deployed at 2026-10-10 01:14:05, which is just before the incident at 01:14:15. _[get_commit_diff c21]_
- **e16** (changes, supports h1, usable): Release d-3b0 is the payments release at 2026-10-10 01:14:05 with commit 0c623877a8, confirming the bank_timeout_ms change was part of a broader config change in that release. _[list_deploys c22]_
- **e17** (changes, supports h1, values not found in raw result: ['5', '01', '14']): The service graph shows payments depends on bank and is called by orders, with no other service calls, so a bank dependency failure in payments would directly cause the 5xx surge at 01:14:15. _[get_service_graph c23]_
- **e18** (metrics, supports h1, usable): At 01:14:15 payments error_rate went up from normal 0.002 to 0.310, which is consistent with a dependency becoming unavailable at that time. _[scan_anomalies c25]_
- **e19** (metrics, supports h1, values not found in raw result: ['5', '01', '14']): payments calls no other service and depends on bank, so a bank dependency failure is on the direct call path to the payments service and can explain its 5xx surge at 01:14:15. _[get_service_graph c24]_
- **e20** (metrics, contradicts h2, verifier: SUPPORTS): The anomaly timeline shows no resource metric (cpu, memory, db_pool_in_use, disk_free) departed from normal at or before 01:14:15, so there is no evidence of resource exhaustion causing the payments error_rate spike at 01:14:15. _[scan_anomalies c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
Hypothesis h1 is contradicted by metrics showing payments' dependency_up remained normal and latency did not sustain elevated values, while a config change to bank_timeout_ms occurred seconds before the incident. I need the full release diff and bank-side metrics to determine if the root cause is a config_change rather than a true dependency_unavailable.

_Cost: 64251 tokens, 52 model calls, 25 tool calls, ₹0.9025, 47.7s_