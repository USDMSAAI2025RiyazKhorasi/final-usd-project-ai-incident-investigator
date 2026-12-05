# Preliminary investigation report: C2-sc-031-r2

**Root cause:** dependency unavailable in **payments**. The payments service could not reach its bank dependency, causing a surge in 5xx errors that then propagated to orders and gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 6.00, calibrated 0.86

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The payments service could not reach its bank dependency, causing a surge in 5xx errors that then propagated to orders and gateway.
2. database_performance in payments (h2): A slowdown in the payments service's own database or state store caused the error rate to spike, with the effect cascading to orders and gateway.
3. resource_exhaustion in payments (h3): The payments service exhausted a local resource (e.g., memory or connections), leading to 5xx errors that propagated upstream to orders and gateway.

## Evidence
- **e1** (logs, contradicts h1, verifier: SUPPORTS): The service graph shows payments depends on the bank, but the search for bank connection timeout/connection failure ERROR logs in payments returned no matching log lines. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, usable): The search for all ERROR level logs in payments with an empty query returned no results, indicating no payment service errors were recorded in the examined window. _[search_logs c5]_
- **e3** (metrics, supports h1, usable): At 01:14:15 payments error_rate went up to 0.310 (normal 0.002), and at 01:14:20 gateway error_rate went up to 0.094 (normal 0.004), then at 01:14:30 orders error_rate went up to 0.177 (normal 0.014), showing payments is upstream of the cascade. _[scan_anomalies c7]_
- **e4** (metrics, supports h1, usable): payments error_rate reached max 0.311 and min 0.001 with a departure at 01:14:15, consistent with a sudden failure to reach the bank dependency. _[query_metrics c8]_
- **e5** (metrics, contradicts h2, verifier: IRRELEVANT): payments latency_p95 was 0.139 (normal 0.126), max 0.149, with no sustained departure from normal, contradicting a database performance slowdown that would typically raise latency. _[query_metrics c9]_
- **e6** (metrics, contradicts h3, verifier: IRRELEVANT): payments cpu was 0.250 (normal 0.259), max 0.320, with no sustained departure from normal, contradicting resource exhaustion as the root cause. _[query_metrics c10]_
- **e7** (changes, supports h1, verifier: INSUFFICIENT): The service graph shows payments depends on bank, and the latest release d-3b0 by r.iyer is a config change that tunes outbound timeouts for the bank dependency. _[get_alert c1]_
- **e8** (changes, contradicts h2, verifier: SUPPORTS): The service graph shows payments depends on bank, not its own database, and the latest release d-3b0 is a config change to bank timeouts rather than a database query change. _[get_alert c1]_
- **e9** (changes, contradicts h3, verifier: SUPPORTS): The latest release d-3b0 is a config change to bank outbound timeouts, not a change to local resource limits or memory. _[get_alert c1]_
- **e10** (changes, supports h1, verifier: IRRELEVANT): The list_deploys output shows the most recent payments release d-3b0 on 2026-10-10 01:14:05 is a config change by r.iyer that tunes outbound timeouts for bank. _[list_deploys c13]_
- **e11** (logs, supports h1, usable): The service graph shows payments depends on bank and is called by orders, consistent with a dependency_unavailable issue causing cascading errors to orders and gateway. _[get_service_graph c14]_
- **e12** (logs, supports h1, usable): The empty-query ERROR search in payments returned 10 matching lines in 2 patterns, with 6x timeout after 50ms calling bank and 4x POST /charge 500 101ms, which directly indicates bank dependency timeouts. _[search_logs c15]_
- **e13** (logs, supports h1, usable): The non-empty query search for 'bank' in payments returned 6 matching lines in 1 pattern, all showing timeout after 50ms calling bank, confirming the bank dependency was unavailable. _[search_logs c16]_
- **e14** (logs, supports h1, usable): The payments ERROR logs show 6x 'timeout after 50ms calling bank' from 01:14:15 to 01:15:15 and 4x 'POST /charge 500 101ms' from 01:14:30 to 01:15:10. _[search_logs c18]_
- **e15** (logs, supports h1, usable): The payments WARN logs show 1x 'GC pause 692ms' at 01:13:20, which is before the incident window and not on the call path to the alerting service. _[search_logs c19]_
- **e16** (logs, contradicts h2, verifier: INSUFFICIENT): There are no database performance warnings or errors in the payments logs during the incident window. _[search_logs c19]_
- **e17** (logs, contradicts h3, verifier: SUPPORTS): There is no resource exhaustion error pattern in the payments logs; the only pre-incident warning is a single GC pause at 01:13:20. _[search_logs c19]_
- **e18** (logs, supports h1, verifier: INSUFFICIENT): The service graph shows payments depends on bank and is called by orders, which is consistent with a bank dependency timeout propagating to orders and gateway. _[get_alert c1]_

## Summary
The payments service logs directly show repeated bank dependency timeouts and 500 errors starting at 01:14:15, which cascade to gateway and orders per the metrics in e3 and e4. The empty-query result in e2 is a false negative from an overly broad search and does not contradict the specific log evidence that confirms the root cause.

_Cost: 56322 tokens, 49 model calls, 19 tool calls, ₹0.7744, 37.7s_