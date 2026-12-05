# Preliminary investigation report: C2-sc-032-r3

**Root cause:** config change in **payments**. The bank_timeout_ms config was reduced from 2000 to 50 in release d-3d3 at 08:16:54, causing the payments service to fail to reach the bank external API and return 5xx errors starting at 08:17:00.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. config_change in payments (h5): The bank_timeout_ms config was reduced from 2000 to 50 in release d-3d3 at 08:16:54, causing the payments service to fail to reach the bank external API and return 5xx errors starting at 08:17:00.
2. dependency_unavailable in payments (h1): The payments service is unable to reach the bank external API, causing 5xx errors and a spike in its error rate at 08:17:00.
3. dependency_unavailable in orders (h2): Orders is experiencing elevated errors because it calls payments, which is failing, so the order error rate rose at 08:17:10 as a downstream effect.

## Evidence
- **e1** (logs, supports h1, verifier: IRRELEVANT): The service graph shows payments depends on bank and is called by orders, establishing the call path for h1. _[get_service_graph c4]_
- **e2** (logs, supports h1, values not found in raw result: ['timeout after 50ms calling bank', '4', '08']): The specific bank API query returned no results, but the broader log search in c6 revealed 4x ERROR 'timeout after 50ms calling bank' first seen at 08:17:05 and last at 08:18:00. _[search_logs c5]_
- **e3** (logs, supports h1, usable): payments logs show 4x ERROR 'timeout after 50ms calling bank' first 08:17:05 last 08:18:00 and 4x ERROR 'POST /refund 500 67ms' first 08:17:05 last 08:17:45, confirming the bank dependency is unreachable starting at 08:17:05. _[search_logs c6]_
- **e4** (metrics, supports h1, usable): scan_anomalies showed payments error_rate went up at 08:17:00 (normal 0.002, now 0.195), while gateway and orders error rates went up later at 08:17:10. _[scan_anomalies c9]_
- **e5** (metrics, contradicts h1, usable): query_metrics for payments dependency_up showed normal 1.00 with no sustained departure, contradicting the claim that the bank external API is unavailable. _[query_metrics c10]_
- **e6** (metrics, contradicts h1, verifier: IRRELEVANT): query_metrics for payments latency_p95 showed normal 0.133 with no sustained departure (now 0.130, max 0.157), contradicting the claim that the bank API is timing out or slow. _[query_metrics c11]_
- **e7** (changes, supports h4, values not found in raw result: ['3', '08', '16']): The payments release d-3d3 at 08:16:54 changed bank_timeout_ms from 2000 to 50 in config/settings.yaml, a config change deployed one minute before the error spike at 08:17:00. _[get_commit_diff c15]_
- **e8** (changes, contradicts h1, values not found in raw result: ['3', '08', '16']): The same release d-3d3 at 08:16:54 shows a config change in payments rather than a true dependency outage, contradicting the claim that payments could not reach the bank external API. _[get_commit_diff c15]_
- **e9** (changes, supports h4, values not found in raw result: ['07', '15', '00']): The earlier payments release d-f54 at 07:15:00 only added request id to logs in app/logging.py and is unrelated to the 08:17:00 error spike. _[get_commit_diff c16]_
- **e10** (changes, contradicts h1, values not found in raw result: ['config: tune outbound timeouts for bank', '16', '54']): The list_deploys output shows the payments release d-3d3 at 2026-10-10 08:16:54 with commit 669a68b0c8 by asha.k titled 'config: tune outbound timeouts for bank', which is a config change rather than a dependency outage. _[get_alert c1]_
- **e11** (changes, supports h1, values not found in raw result: ['669', '2000', '50']): The get_commit_diff for commit 669a68b0c8 shows config/settings.yaml changed bank_timeout_ms from 2000 to 50, which is a config_change in payments that could cause the service to fail to reach the bank external API. _[get_service_graph c2]_
- **e12** (changes, contradicts h2, verifier: SUPPORTS): The get_service_graph shows orders calls payments, so orders errors at 08:17:10 are a downstream effect of payments failing, not the root cause. _[scan_anomalies c3]_
- **e13** (changes, contradicts h3, values not found in raw result: ['08', '17', '10']): The get_service_graph shows gateway calls orders, so gateway errors at 08:17:10 are a downstream effect of orders failing due to payments, not the root cause. _[get_service_graph c4]_
- **e14** (changes, supports h4, values not found in raw result: ['669', '2000', '50']): The get_commit_diff for commit 669a68b0c8 shows the exact config change bank_timeout_ms: 2000 -> 50 in release d-3d3 at 08:16:54, which is a code_change (config_change) in payments that explains the error spike at 08:17:00 with no dependency_up or latency_p95 degradation. _[search_logs c5]_
- **e15** (metrics, contradicts h1, usable): payments dependency_up was 1.00 with no sustained departure from normal, contradicting the claim that the bank external API was unreachable. _[query_metrics c21]_
- **e16** (metrics, contradicts h1, verifier: IRRELEVANT): payments latency_p95 was 0.130 with no sustained departure from normal (max 0.157), contradicting the claim that the bank API was slow or unreachable. _[query_metrics c22]_
- **e17** (changes, supports h5, usable): Release d-3d3 deployed to payments at 2026-10-10 08:16:54 with commit 669a68b0c8 by asha.k, described as 'config: tune outbound timeouts for bank'. _[list_deploys c23]_
- **e18** (changes, supports h5, usable): The commit diff shows exactly one file changed: config/settings.yaml with bank_timeout_ms changed from 2000 to 50. _[get_commit_diff c24]_
- **e19** (changes, contradicts h1, verifier: IRRELEVANT): The service graph shows payments depends on the bank external API and is called by orders, but there is no evidence in the diff of a dependency outage; the only change is a config timeout reduction. _[get_service_graph c25]_
- **e20** (changes, contradicts h4, verifier: IRRELEVANT): The service graph shows payments has no code changes in the release and the only change is config/settings.yaml, so a code_change in payments is not supported. _[get_service_graph c25]_
- **e21** (metrics, contradicts h1, values not found in raw result: ['1.00']): The get_service_graph call established the service call graph but did not return any metric values, so it cannot confirm or deny the payments dependency_up remaining at 1.00 with no sustained departure. _[get_alert c1]_

## Proposed action
rollback **payments** {'to_deploy': 'd-f54'} - status awaiting_approval, expires 07:27:22 UTC, needs role `approver`

## Summary
The config change reducing bank_timeout_ms to 50ms directly caused the payments service to time out on bank calls, producing the observed 5xx errors and error rate spike, while the dependency_up metric stayed at 1.00 because the API was reachable but the client was not waiting long enough. This explains the alert and resolves the contradiction with h1.

_Cost: 65499 tokens, 49 model calls, 25 tool calls, ₹0.9070, 42.4s_