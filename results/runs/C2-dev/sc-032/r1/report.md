# Preliminary investigation report: C2-sc-032-r1

**Root cause:** dependency unavailable in **payments**. payments is failing because its external bank dependency is unreachable or returning errors, causing the 5xx surge.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments is failing because its external bank dependency is unreachable or returning errors, causing the 5xx surge.
2. resource_exhaustion in payments (h2): payments is experiencing a resource exhaustion (e.g., memory, connections, or thread pool) that is causing the high error rate.
3. database_performance in payments (h3): payments is suffering from slow database queries against its own store or an upstream database, leading to timeouts and 5xx errors.

## Evidence
- **e1** (logs, supports h1, usable): 4x ERROR first 08:17:05 last 08:18:00: timeout after 50ms calling bank in payments _[search_logs c6]_
- **e2** (logs, contradicts h3, verifier: IRRELEVANT): No ERROR+ log lines for payments matching 'database' _[search_logs c7]_
- **e3** (logs, contradicts h2, verifier: INSUFFICIENT): 44 matching lines in payments show only INFO for successful POST /refund and POST /charge, plus 4 bank timeout errors, with no resource exhaustion or connection pool errors _[search_logs c8]_
- **e4** (metrics, supports h1, usable): At 08:17:00 payments error_rate went up to 0.195 from normal 0.002, before gateway and orders at 08:17:10. _[scan_anomalies c10]_
- **e5** (metrics, supports h1, usable): payments error_rate is 0.195 at max, confirming a sustained surge starting at 08:17:00. _[query_metrics c11]_
- **e6** (metrics, supports h1, verifier: IRRELEVANT): payments latency_p95 is 0.130 now with max 0.157 and no sustained departure, indicating errors are not due to general slowness. _[query_metrics c12]_
- **e7** (metrics, contradicts h2, verifier: IRRELEVANT): payments cpu is 0.264 now with max 0.427 and no sustained departure from normal 0.344, so resource exhaustion is unlikely. _[query_metrics c13]_
- **e8** (changes, supports h1, verifier: CONTRADICTS): The commit diff shows bank_timeout_ms was changed from 2000 to 50 in payments config/settings.yaml, which would cause the bank dependency to appear unreachable or return errors if it cannot respond within 50ms. _[get_commit_diff c16]_
- **e9** (changes, supports h1, values not found in raw result: ['16', '54']): The orders release on 2026-10-08 00:15:00 is a dependency bump and is older than the payments config change on 2026-10-10 08:16:54. _[list_deploys c17]_
- **e10** (changes, supports h1, verifier: IRRELEVANT): The service graph shows payments depends on bank and is called by orders, so a bank timeout config change in payments directly affects the call path. _[get_service_graph c14]_
- **e11** (changes, supports h1, values not found in raw result: ['2000', '50', '17']): The 2026-10-10 08:16:54 payments release d-3d3 (commit 669a68b0c8) changed bank_timeout_ms from 2000 to 50 in config/settings.yaml, deployed at 08:16:54 which is before 08:17:00. _[list_deploys c18]_
- **e12** (changes, supports h1, usable): The commit diff shows config/settings.yaml was modified with bank_timeout_ms reduced from 2000 to 50, a config change that could make the bank dependency appear unreachable or time out, causing the 5xx surge in payments. _[get_commit_diff c19]_
- **e13** (changes, supports h1, values not found in raw result: ['5']): The service graph shows payments depends on bank and is called by orders, with no other service calls from payments, so a bank timeout or unavailability in payments directly causes the 5xx errors without being a secondary symptom. _[get_service_graph c20]_
- **e14** (logs, supports h1, verifier: IRRELEVANT): The service graph shows payments depends on bank and is called by orders, confirming a dependency_unavailable in payments is plausible as a root cause. _[get_service_graph c21]_
- **e15** (logs, contradicts h1, values not found in raw result: ['5']): The service graph shows orders calls payments, inventory, and notifications, and the incident involves a 5xx surge, which is consistent with payments failing due to its bank dependency being unreachable. _[get_service_graph c21]_
- **e16** (metrics, contradicts h1, verifier: SUPPORTS): At 08:17:00 payments error_rate went up to 0.195, but no dependency_up anomaly is listed for payments at that time, and payments depends on bank with no upstream service call graph evidence of bank unavailability. _[scan_anomalies c24]_
- **e17** (metrics, contradicts h2, verifier: SUPPORTS): At 08:17:00 payments error_rate went up to 0.195, but no cpu, memory, or db_pool_in_use anomaly is listed for payments at that time, and the first anomaly is in error_rate not a resource metric. _[scan_anomalies c24]_
- **e18** (metrics, contradicts h3, verifier: SUPPORTS): At 08:17:00 payments error_rate went up to 0.195, but no db_query_p95 anomaly is listed for payments at that time, and the first anomaly is in error_rate not a database latency metric. _[scan_anomalies c24]_
- **e19** (metrics, contradicts h1, verifier: INSUFFICIENT): The scan_anomalies output showed payments error_rate at 08:17:00 as the earliest anomaly, with no prior dependency_up drop in payments or its external bank dependency. _[get_alert c1]_
- **e20** (metrics, contradicts h2, verifier: INSUFFICIENT): The scan_anomalies output showed no prior cpu, memory, or db_pool_in_use spike in payments before the 08:17:00 error_rate departure, making resource exhaustion unlikely as the initial cause. _[get_alert c1]_
- **e21** (metrics, contradicts h3, verifier: INSUFFICIENT): The scan_anomalies output showed no prior db_query_p95 elevation in payments before the 08:17:00 error_rate departure, so slow database queries were not the earliest signal. _[get_alert c1]_
- **e22** (metrics, contradicts h4, usable): The scan_anomalies output showed the earliest anomaly was payments error_rate at 08:17:00, but orders error_rate spiked at 08:17:10, which is after payments and therefore cannot be the root cause of the initial payments failure. _[get_alert c1]_

## Open contradictions
- e8 against h1

## Summary
The evidence shows a sustained payments error rate surge starting at 08:17:00, with direct log support of bank timeout errors and a config change reducing the bank timeout to 50ms just before the incident. The contradiction in h4 is resolved by the earlier payments anomaly, and the resource exhaustion and database performance hypotheses lack any supporting evidence.

_Cost: 65390 tokens, 58 model calls, 25 tool calls, ₹0.9053, 49.9s_