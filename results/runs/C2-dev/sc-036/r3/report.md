# Preliminary investigation report: C2-sc-036-r3

**Root cause:** database performance in **orders**. orders' postgres queries slowed down before 12:13:25, causing cascading 5xx errors in gateway and its downstream call chain.

**Gate:** needs_review  |  confidence: stated 0.15, agreement 1.00, evidence margin 0.00, calibrated 0.33

## Hypotheses (ranked)
1. database_performance in orders (h1): orders' postgres queries slowed down before 12:13:25, causing cascading 5xx errors in gateway and its downstream call chain.
2. resource_exhaustion in orders (h2): orders exhausted a resource such as DB connections or memory, leading to timeouts that propagated to gateway.
3. dependency_unavailable in orders (h3): orders could not reach one of its dependencies (postgres, notifications/redis, or payments/bank), causing the gateway to see high error rates.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['12', '11', '00']): The get_service_graph call showed orders depends on postgres and is called by gateway, but no orders logs (WARN, ERROR, or ALL) were found between 12:11:00 and 12:14:46 UTC. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: INSUFFICIENT): search_logs for orders at WARN level returned no log lines for the 12:11:00..12:14:46 window. _[search_logs c5]_
- **e3** (logs, contradicts h1, verifier: IRRELEVANT): search_logs for orders at ERROR level returned no log lines for the 12:11:00..12:14:46 window. _[search_logs c6]_
- **e4** (logs, contradicts h1, verifier: INSUFFICIENT): search_logs for orders at ALL level returned no log lines for the 12:11:00..12:14:46 window. _[search_logs c7]_
- **e5** (logs, contradicts h1, verifier: IRRELEVANT): search_logs for gateway at WARN level returned no log lines for the 12:11:00..12:14:46 window. _[search_logs c8]_
- **e6** (metrics, contradicts h1, values not found in raw result: ['0.025', '0.016']): The earliest anomaly at 12:13:25 is gateway error_rate going up to 0.153, but orders db_query_p95 (c12) shows no sustained departure from normal with max 0.025 and min 0.016, contradicting the claim that orders database queries slowed down before 12:13:25. _[scan_anomalies c10]_
- **e7** (metrics, contradicts h2, values not found in raw result: ['0.004', '0.000']): orders error_rate (c13) shows no sustained departure from normal with max 0.004 and min 0.000, and no earlier resource metrics were retrieved to support resource exhaustion in orders before 12:13:25. _[scan_anomalies c10]_
- **e8** (metrics, contradicts h3, verifier: INSUFFICIENT): No dependency_up or dependency metrics were retrieved for orders' postgres, notifications/redis, or payments/bank dependencies, and no earlier departure was found in orders to support dependency unavailability before 12:13:25. _[scan_anomalies c10]_
- **e9** (changes, contradicts h1, values not found in raw result: ['2026', '10', '09']): The only orders release d-6a3 at 2026-10-09 07:11:00 (commit 6340324f51 by m.chen) is a small cart handler fix (+9 -2 in app/handlers/cart.py) with no database access pattern, connection handling, or dependency client code changes. _[get_commit_diff c16]_
- **e10** (changes, contradicts h2, verifier: IRRELEVANT): The only orders release in the last 72 hours is d-6a3 at 07:11:00, which is a minor cart fix and does not touch resource limits or connection pools. _[list_deploys c15]_
- **e11** (changes, contradicts h3, verifier: IRRELEVANT): The only orders release in the last 72 hours is d-6a3 at 07:11:00, which is a minor cart fix and does not modify dependency client code for postgres, notifications/redis, or payments/bank. _[list_deploys c15]_
- **e12** (metrics, supports h1, verifier: INSUFFICIENT): At 12:13:25 gateway error_rate departed from normal, going from 0.002 to 0.153, which is consistent with cascading 5xx errors from a downstream order. _[scan_anomalies c19]_
- **e13** (metrics, contradicts h1, verifier: INSUFFICIENT): scan_anomalies shows the earliest departure from normal is gateway error_rate at 12:13:25, with no earlier anomalies in any service or metric. _[scan_anomalies c22]_
- **e14** (metrics, contradicts h1, values not found in raw result: ['46']): orders db_query_p95 remained at normal 0.021 with max 0.025 and no sustained departure from normal in the 12:11:00 to 12:14:46 window. _[query_metrics c23]_
- **e15** (logs, contradicts h1, verifier: SUPPORTS): orders logs show no ERROR or slow-query indicators in the 12:11:00-12:14:46 window; only 1 WARN at 12:12:15 for cache miss ratio above 20%, 1 WARN at 12:12:35 for a slow health check at 492ms, and 1 WARN at 12:12:40 for a skipped config reload, with all other 46 lines being normal 200 responses. _[search_logs c25]_
- **e16** (logs, contradicts h2, verifier: INSUFFICIENT): no resource exhaustion signals such as out-of-memory, connection pool exhaustion, or high CPU appear in the orders ALL logs during the incident window. _[search_logs c25]_
- **e17** (logs, contradicts h3, verifier: INSUFFICIENT): no dependency unavailable errors (e.g., postgres connection failed, payments/bank unreachable, notifications/redis down) are present in the orders ALL logs. _[search_logs c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
All three hypotheses lack usable support and contain verified contradictions, with h1 being directly undermined by normal orders database query metrics and absent error logs before the gateway alert. I need specific pre-12:13:25 orders metrics and raw logs to either find a hidden root cause or rule out orders as the origin before accepting any hypothesis in the final round.

_Cost: 62827 tokens, 52 model calls, 25 tool calls, ₹0.8778, 31.2s_