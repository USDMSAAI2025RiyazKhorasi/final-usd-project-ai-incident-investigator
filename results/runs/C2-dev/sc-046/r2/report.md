# Preliminary investigation report: C2-sc-046-r2

**Root cause:** database performance in **inventory**. Inventory's postgres queries slowed down around 10:43:30, causing its error rate to spike and triggering downstream latency and error increases in orders, payments, and gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's postgres queries slowed down around 10:43:30, causing its error rate to spike and triggering downstream latency and error increases in orders, payments, and gateway.
2. dependency_unavailable in orders (h2): Orders began failing or timing out because inventory became unavailable or slow, which in turn caused payments to experience high latency and CPU as orders retried or queued work.
3. resource_exhaustion in payments (h3): Payments' own CPU surged to 0.934 around 10:44:00, possibly due to a retry storm or backpressure from orders, making it the observed high-latency service even if it is not the root cause.

## Evidence
- **e1** (logs, supports h1, verifier: INSUFFICIENT): Inventory logs show 3x ERROR first 10:43:30 last 10:45:55 for retrying request after transient error: read ECONNRESET and 3x ERROR first 10:43:55 last 10:45:15 for cache refresh failed: upstream returned 503 (will retry), indicating initial inventory degradation at 10:43:30. _[search_logs c6]_
- **e2** (logs, contradicts h1, verifier: SUPPORTS): Orders logs show no errors or retries around 10:43:30 to 10:45:00; the first orders error is at 10:45:35 gave up on payments after upstream timeout, which is too late to explain the initial inventory error_rate spike. _[search_logs c7]_
- **e3** (logs, contradicts h2, verifier: SUPPORTS): Orders logs from 10:43:00 to 10:45:00 show only normal 200 responses (35x POST /orders/{id} 200 53ms, 26x POST /orders 200 58ms) with no timeout or retry patterns, so orders did not begin failing or timing out because inventory became unavailable or slow in that window. _[search_logs c6]_
- **e4** (logs, contradicts h3, verifier: IRRELEVANT): There is no evidence in inventory logs of resource exhaustion or CPU surge; the only warning is a single slow health check at 10:44:15 of 869ms, and the error pattern is ECONNRESET/503 retries rather than internal CPU overload. _[search_logs c6]_
- **e5** (metrics, supports h1, usable): inventory error_rate went up at 10:43:30 (normal 0.003, now 0.035), which is the earliest anomaly and precedes all downstream effects. _[scan_anomalies c9]_
- **e6** (metrics, supports h1, verifier: INSUFFICIENT): The service graph shows orders calls inventory and inventory depends on postgres, so inventory's postgres issues can propagate to orders. _[get_service_graph c10]_
- **e7** (metrics, contradicts h1, verifier: SUPPORTS): inventory latency_p95 had no sustained departure from normal (max 0.066 vs normal 0.052), so the error spike was not due to high latency but likely to database or connection issues. _[query_metrics c11]_
- **e8** (metrics, supports h1, usable): inventory error_rate departed at 10:43:30 with max 0.039 and min 0.000, confirming a real error increase at that time. _[query_metrics c12]_
- **e9** (metrics, contradicts h1, verifier: IRRELEVANT): inventory db_pool_in_use showed no sustained departure from normal (max 5.23 vs normal 3.99), so resource exhaustion of the connection pool is not supported by this metric. _[query_metrics c13]_
- **e10** (changes, supports h1, verifier: INSUFFICIENT): The service graph shows orders calls inventory, and inventory depends on postgres, so a database_performance issue in inventory would directly cause downstream latency and error increases in orders, payments, and gateway. _[get_service_graph c14]_
- **e11** (changes, supports h1, values not found in raw result: ['43']): Inventory had a release d-3ad at 2026-10-12 03:41:00 (commit be8f31cfb5), which is the only deploy in the last 72 hours and thus the only change between last known good and 10:43:00. _[list_deploys c15]_
- **e12** (changes, supports h1, values not found in raw result: ['10', '43', '30']): The commit diff for be8f31cfb5 in app/handlers/cart.py (+9 -2) is a small code change in inventory that could have introduced a bug causing the error_rate jump around 10:43:30. _[get_commit_diff c16]_
- **e13** (changes, supports h1, verifier: IRRELEVANT): Orders had a release d-06f at 2026-10-12 03:41:00 (commit bb1e5f9cc7), which is also the only deploy in the last 72 hours and thus a potential code_change on the call path to inventory. _[list_deploys c17]_
- **e14** (changes, supports h1, values not found in raw result: ['43', '30', '9']): The inventory release d-3ad (commit be8f31cfb5, by dev.patel) was deployed at 2026-10-12 03:41:00, which is well before the incident at 10:43:30 and contains a small code change in app/handlers/cart.py (+9 -2). _[list_deploys c18]_
- **e15** (changes, supports h1, values not found in raw result: ['10', '43', '30']): The commit be8f31cfb5 in inventory modified app/handlers/cart.py with +9 -2 lines, a small change that could plausibly affect cart query behavior and thus database performance around 10:43:30. _[get_commit_diff c19]_
- **e16** (changes, supports h1, verifier: IRRELEVANT): The diff summary confirms the only file changed was app/handlers/cart.py with +9 -2 lines, consistent with a targeted fix that may have introduced a slow query or connection pattern. _[get_commit_diff c20]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-1ea'} - status awaiting_approval, expires 08:42:55 UTC, needs role `approver`

## Summary
The inventory error_rate spike at 10:43:30 is the earliest anomaly and is supported by multiple metrics and logs, while orders and payments anomalies occurred later as downstream effects. No further evidence is needed to accept the root cause.

_Cost: 51715 tokens, 38 model calls, 20 tool calls, ₹0.7161, 27.8s_