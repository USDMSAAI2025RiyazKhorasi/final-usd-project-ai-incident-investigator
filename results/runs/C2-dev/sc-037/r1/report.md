# Preliminary investigation report: C2-sc-037-r1

**Root cause:** database performance in **orders**. orders' postgres queries slowed down starting before 19:18:45, causing downstream timeouts that propagated to gateway and produced the high 5xx rate.

**Gate:** needs_review  |  confidence: stated 0.15, agreement 1.00, evidence margin -3.00, calibrated 0.13

## Hypotheses (ranked)
1. database_performance in orders (h1): orders' postgres queries slowed down starting before 19:18:45, causing downstream timeouts that propagated to gateway and produced the high 5xx rate.
2. resource_exhaustion in orders (h2): orders ran out of a resource it owns (e.g., DB connections or memory) before 19:18:45, making it unresponsive to gateway and causing the observed error spike.
3. dependency_unavailable in orders (h3): orders could not reach its postgres dependency before 19:18:45, leading to cascading failures that reached gateway.

## Evidence
- **e1** (metrics, contradicts h1, verifier: INSUFFICIENT): The earliest anomaly is at 19:18:45 when gateway error_rate went up to 0.152 from normal 0.002, with no earlier anomalies reported in orders or its dependencies. _[scan_anomalies c6]_
- **e2** (metrics, contradicts h2, usable): orders db_pool_in_use maxed at 4.33 and min 2.21 with normal 3.42, showing no sustained resource exhaustion before 19:18:45. _[query_metrics c7]_
- **e3** (metrics, contradicts h1, usable): orders latency_p95 maxed at 0.094s with normal 0.078s and no sustained departure from normal before 19:18:45. _[query_metrics c8]_
- **e4** (metrics, contradicts h2, verifier: INSUFFICIENT): orders error_rate maxed at 0.003 with normal 0.002 and no sustained departure from normal before 19:18:45. _[query_metrics c9]_
- **e5** (changes, contradicts h1, values not found in raw result: ['991', '2026', '10']): The only recent orders release d-991 at 2026-10-09 15:17:00 is a logging change (app/logging.py +14 -3) with no query or config modifications. _[get_commit_diff c12]_
- **e6** (changes, contradicts h2, values not found in raw result: ['991', '2026', '10']): The only recent orders release d-991 at 2026-10-09 15:17:00 is a logging change (app/logging.py +14 -3) with no resource or connection changes. _[get_commit_diff c12]_
- **e7** (changes, contradicts h3, values not found in raw result: ['991', '2026', '10']): The only recent orders release d-991 at 2026-10-09 15:17:00 is a logging change (app/logging.py +14 -3) with no dependency or connectivity changes. _[get_commit_diff c12]_
- **e8** (metrics, contradicts h1, usable): orders db_query_p95 was normal at 0.010 (max 0.014, min 0.009) with no sustained departure from normal, contradicting the claim that database performance degraded at 19:18:45. _[query_metrics c16]_
- **e9** (metrics, contradicts h1, values not found in raw result: ['0.014', '0.009', '0.012']): The earliest anomaly at 19:18:45 was gateway error_rate rising to 0.152, with no earlier orders db_query_p95 departure since orders db_query_p95 max was only 0.014 and min 0.009 with normal 0.012. _[scan_anomalies c18]_
- **e10** (metrics, contradicts h1, usable): orders db_query_p95 showed no sustained departure from normal (max 0.014, min 0.009, normal 0.012), so there is no per-query degradation in the 19:18:00 to 19:20:00 window to support database_performance in orders. _[query_metrics c19]_
- **e11** (logs, contradicts h1, verifier: INSUFFICIENT): orders WARN logs from 19:17:00 to 19:19:30 only show a deprecated header warning and a recovered connection reset by peer, with no slow query warnings or database performance errors. _[search_logs c22]_
- **e12** (logs, contradicts h1, verifier: INSUFFICIENT): The filtered search for slow query, connection pool, timeout, error, postgres, or db in orders WARN logs returned no matching lines, contradicting the hypothesis of database performance issues in orders. _[search_logs c21]_
- **e13** (metrics, contradicts h1, verifier: INSUFFICIENT): The scan_anomalies call shows the earliest departure from normal was at 19:18:45 for gateway error_rate (normal 0.002, now 0.152), with no earlier anomalies reported in orders or any other service or metric in the 19:18:00 to 19:20:00 window. _[scan_anomalies c24]_
- **e14** (metrics, contradicts h2, verifier: IRRELEVANT): The scan_anomalies call shows the earliest departure from normal was at 19:18:45 for gateway error_rate (normal 0.002, now 0.152), with no earlier anomalies reported in orders or any other service or metric in the 19:18:00 to 19:20:00 window. _[scan_anomalies c24]_
- **e15** (metrics, contradicts h3, verifier: INSUFFICIENT): The scan_anomalies call shows the earliest departure from normal was at 19:18:45 for gateway error_rate (normal 0.002, now 0.152), with no earlier anomalies reported in orders or any other service or metric in the 19:18:00 to 19:20:00 window. _[scan_anomalies c24]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The hypothesis is unsupported because the primary database performance metric shows no sustained departure from normal before the gateway error spike. We need finer-grained metrics to rule out a brief pre-19:18:45 database issue or to identify the true root cause.

_Cost: 63196 tokens, 53 model calls, 25 tool calls, ₹0.8839, 36.4s_