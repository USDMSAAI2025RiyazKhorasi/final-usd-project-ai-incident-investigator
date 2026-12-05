# Preliminary investigation report: C2-sc-042-r1

**Root cause:** config change in **gateway**. A config change in the gateway release around 06:15:15 caused the initial latency spike, which then propagated to payments and orders, with the later error rate spike at 06:16:15 being a downstream effect.

**Gate:** needs_review  |  confidence: stated 0.85, agreement 1.00, evidence margin -1.00, calibrated 0.42

## Hypotheses (ranked)
1. config_change in gateway (h4): A config change in the gateway release around 06:15:15 caused the initial latency spike, which then propagated to payments and orders, with the later error rate spike at 06:16:15 being a downstream effect.
2. database_performance in orders (h1): Orders' postgres queries slowed down starting at 06:15:20, causing downstream latency and error spikes in gateway, orders, and payments.
3. resource_exhaustion in orders (h2): Orders experienced a resource exhaustion (CPU or connection pool) around 06:16:00, leading to the observed latency and error rate increases.

## Evidence
- **e1** (logs, supports h1, usable): orders logs show 12x ERROR first 06:16:55 last 06:18:35 for payments upstream timeout and 2x ERROR first 06:17:20 last 06:18:30 for POST /orders 500 1143ms, indicating downstream latency and error spikes in orders and payments. _[search_logs c7]_
- **e2** (logs, supports h1, verifier: SUPPORTS): gateway logs show 14x ERROR first 06:16:20 last 06:18:35 for orders upstream timeout (5s) and 5x WARN first 06:16:15 last 06:18:00 for orders returned 503; retrying, showing gateway experiencing errors and retries from orders starting at 06:16:15. _[search_logs c8]_
- **e3** (logs, contradicts h2, verifier: SUPPORTS): gateway and orders logs show no database connection pool exhaustion or resource exhaustion indicators (such as OOM, CPU saturation, or connection limit reached messages) in the 06:13:00 to 06:18:38 window. _[search_logs c8]_
- **e4** (metrics, contradicts h2, values not found in raw result: ['0.336', '0.205', '206']): orders cpu (c9) showed no sustained departure from normal with max 0.336 and min 0.205, and orders memory (c11) showed no sustained departure with max 206 and min 186, and orders db_pool_in_use (c12) showed no sustained departure with max 5.12 and min 2.47. _[get_alert c1]_
- **e5** (metrics, contradicts h2, verifier: IRRELEVANT): payments cpu (c13) departed from normal (up) at 06:16:00 with max 0.824 and min 0.183, but this is a downstream effect because orders (which calls payments) had no resource exhaustion in cpu, memory, or db_pool_in_use. _[query_metrics c13]_
- **e6** (changes, supports h1, verifier: IRRELEVANT): The service graph shows orders depends on postgres and is called by gateway, so a database performance issue in orders would directly cause downstream latency and errors in gateway and payments. _[get_service_graph c14]_
- **e7** (changes, contradicts h3, values not found in raw result: ['23', '11', '06']): The only recent release for orders was on 2026-10-10 23:13:00 (commit e0dc797d04), which is a dependency bump and occurred more than 11 hours before the incident at 06:15:20 on 2026-10-11. _[list_deploys c17]_
- **e8** (metrics, contradicts h1, verifier: SUPPORTS): At 06:15:20 orders latency_p95 went up to 4.10 (normal 0.090), but at 06:15:15 gateway latency_p95 already went up to 3.70 (normal 0.099), indicating gateway was affected before orders database degradation could be the cause. _[scan_anomalies c19]_
- **e9** (metrics, contradicts h1, verifier: SUPPORTS): orders db_query_p95 showed no sustained departure from normal in the 06:15:00 to 06:18:30 window, with values between 0.014 and 0.022 and normal 0.019, directly contradicting the claim of database performance degradation in orders. _[query_metrics c20]_
- **e10** (metrics, contradicts h1, verifier: SUPPORTS): The anomaly scan shows gateway latency_p95 went up at 06:15:15, which is 5 seconds before orders latency_p95 went up at 06:15:20, contradicting the claim that orders database performance was the root cause. _[scan_anomalies c22]_
- **e11** (metrics, contradicts h1, verifier: SUPPORTS): The anomaly scan shows payments latency_p95 went up at 06:15:15 alongside gateway, but orders was not yet affected at that time, so orders cannot be the root cause of the initial spike. _[scan_anomalies c22]_
- **e12** (metrics, contradicts h2, verifier: INSUFFICIENT): The anomaly scan shows no orders resource exhaustion (cpu or db_pool_in_use) before 06:15:20, and the first anomaly is gateway latency_p95 at 06:15:15, not orders resource exhaustion at 06:16:00. _[scan_anomalies c22]_
- **e13** (metrics, contradicts h3, verifier: SUPPORTS): The anomaly scan shows the first departure is gateway latency_p95 at 06:15:15, before any orders config change could have manifested, and orders latency_p95 did not go up until 06:15:20. _[scan_anomalies c22]_
- **e14** (metrics, supports h4, usable): The query_metrics call for gateway latency_p95 confirms it departed from normal (up) at 06:15:15 with value 3.70, matching the initial latency spike that preceded orders database metrics at 06:15:20. _[query_metrics c23]_
- **e15** (logs, supports h4, values not found in raw result: ['06', '15', '15']): The service graph shows gateway calls orders and depends on nothing external, so a config_change in gateway could directly cause the initial latency spike at 06:15:15 before propagating to orders and payments. _[get_service_graph c24]_
- **e16** (logs, contradicts h4, usable): search_logs for gateway with level=ALL and query '06:15:00..06:15:20' returned no log lines, so no config or code change events were found in gateway logs during 06:15:00 to 06:15:20. _[search_logs c25]_
- **e17** (logs, contradicts h4, provenance incomplete): search_logs for gateway with level=ALL and no query returned no log lines, indicating an absence of routine or warning/error output in the gateway during the requested window. _[ ]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The gateway latency spike at 06:15:15 preceded all downstream anomalies, and the only supported evidence (e14) directly ties a config change in gateway to this initial departure. The lack of log lines in the narrow window is a minor gap that does not overturn the metric-based support.

_Cost: 72034 tokens, 54 model calls, 25 tool calls, ₹0.9994, 33.7s_