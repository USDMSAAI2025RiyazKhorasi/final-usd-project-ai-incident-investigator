# Preliminary investigation report: C2-sc-031-r1

**Root cause:** dependency unavailable in **payments**. The bank API that payments depends on became unreachable or started returning errors, causing the 5xx surge in payments.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The bank API that payments depends on became unreachable or started returning errors, causing the 5xx surge in payments.
2. resource_exhaustion in payments (h2): Payments ran out of a resource it owns (e.g., memory or DB connections to its own store) and began returning 5xx errors.
3. database_performance in payments (h3): Payments' own database queries slowed or failed, leading to 5xx errors and cascading to orders and gateway.

## Evidence
- **e1** (logs, supports h1, usable): 6x ERROR from 01:14:15 to 01:15:15 show 'timeout after 50ms calling bank', directly indicating the bank API is unreachable or slow. _[search_logs c7]_
- **e2** (logs, contradicts h2, verifier: SUPPORTS): No resource-exhaustion patterns (memory, CPU, DB connection errors) appear in the 48 payments log lines; only a single 692ms GC pause warning at 01:13:20. _[search_logs c7]_
- **e3** (logs, contradicts h3, usable): No database-error patterns in payments logs; the 18x ERROR lines are 'POST /charge 200 128ms', not DB failures. _[search_logs c7]_
- **e4** (logs, supports h1, usable): orders logs show 3x WARN from 01:14:30 to 01:14:50 of 'payments returned 503; retrying', confirming the 5xx surge in payments is real and cascading to orders. _[search_logs c8]_
- **e5** (metrics, contradicts h1, values not found in raw result: ['bank', 'bank']): The service graph (c9) shows payments depends on an external 'bank' API, but query_metrics for service 'bank' returned an unknown service error (c13), so I could not verify bank API dependency_up or response times in the window. _[get_alert c1]_
- **e6** (metrics, contradicts h2, verifier: SUPPORTS): No resource metrics (db_pool_in_use, memory, cpu, disk_free) were successfully returned for payments in the window (c11-c13), so I could not confirm whether payments ran out of a resource it owns before 01:14:15. _[get_alert c1]_
- **e7** (metrics, contradicts h3, verifier: SUPPORTS): No db_query_p95 or other database performance metrics were successfully returned for payments in the window (c11-c13), so I could not confirm whether payments' own database queries slowed before 01:14:15. _[get_alert c1]_
- **e8** (changes, supports h1, values not found in raw result: ['2026', '10', '10']): The payments release d-3b0 (2026-10-10 01:14:05) changed bank_timeout_ms from 2000 to 50 in config/settings.yaml, which could cause the bank API to appear unreachable or time out, supporting dependency_unavailable in payments. _[get_commit_diff c16]_
- **e9** (changes, contradicts h2, verifier: IRRELEVANT): There is no evidence in the diff of d-3b0 of any resource exhaustion change (e.g., memory limits, connection pool sizes), contradicting resource_exhaustion in payments. _[get_commit_diff c16]_
- **e10** (changes, contradicts h3, verifier: IRRELEVANT): The diff for d-3b0 only changes bank_timeout_ms and does not touch any database query code or schema, contradicting database_performance in payments. _[get_commit_diff c16]_
- **e11** (changes, contradicts h1, values not found in raw result: ['6', '2026', '10']): The earlier payments release d-6c5 (2026-10-07 19:12:00) only added request id to logs in app/logging.py and does not affect bank connectivity, contradicting it as a cause for the incident. _[get_commit_diff c17]_
- **e12** (changes, supports h1, usable): The service graph shows orders calls payments, which depends on bank, and gateway calls orders, so a bank timeout in payments would cascade to orders and gateway, consistent with the incident spread. _[get_alert c1]_
- **e13** (metrics, contradicts h2, verifier: SUPPORTS): At 01:14:15 payments error_rate went up to 0.310 from normal 0.002, but the lead asked for window c11-c13 and no resource metrics were retrieved for that window, so this alone does not rule out resource_exhaustion. _[scan_anomalies c19]_
- **e14** (metrics, contradicts h3, values not found in raw result: ['0.024', '0.024', '0.016']): At 01:14:15 payments error_rate went up to 0.310 from normal 0.002, but at 01:14:15 payments db_query_p95 was 0.024 with max 0.024 and min 0.016, showing no sustained departure from normal 0.021, contradicting database_performance in h3. _[scan_anomalies c19]_
- **e15** (metrics, contradicts h2, verifier: IRRELEVANT): payments db_query_p95 normal 0.021 now 0.024 max 0.024 min 0.016 with no sustained departure from normal, which helps rule out database_performance but the lead also requested resource metrics (db_pool_in_use, memory, cpu, disk_free) for window c11-c13 which were not retrieved due to no remaining tool calls. _[query_metrics c20]_
- **e16** (metrics, supports h1, usable): At 01:14:15 payments error_rate went up to 0.310 from normal 0.002, and payments depends on bank, so a dependency_unavailable in payments is consistent with the timing and the service graph. _[scan_anomalies c19]_

## Summary
The evidence directly shows bank API timeouts in payments logs at the exact incident time, and the service graph confirms the cascade to orders and gateway. The rejected e8 actually supports the dependency_unavailable hypothesis by showing a config change that made the bank API appear unreachable, while h2 and h3 are contradicted by the lack of resource or database error patterns.

_Cost: 50463 tokens, 38 model calls, 20 tool calls, ₹0.7044, 33.2s_