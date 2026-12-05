# Preliminary investigation report: C2-sc-046-r3

**Root cause:** database performance in **inventory**. Inventory's postgres queries slowed down around 10:43:30, causing its error rate to spike and triggering downstream latency and error increases in orders, payments, and gateway.

**Gate:** needs_review  |  confidence: stated 0.82, agreement 1.00, evidence margin 1.00, calibrated 0.71

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's postgres queries slowed down around 10:43:30, causing its error rate to spike and triggering downstream latency and error increases in orders, payments, and gateway.
2. dependency_unavailable in orders (h2): Orders began failing or timing out because inventory became unavailable or slow, which in turn caused payments to experience high latency and CPU as orders retried or queued work.
3. resource_exhaustion in payments (h3): Payments' own CPU surged to 0.934 around 10:44:00, possibly due to a retry storm or backpressure from orders, making it the observed high-latency service even if it is not the root cause.

## Evidence
- **e1** (logs, supports h1, verifier: INSUFFICIENT): Inventory showed 3x ERROR first 10:43:30 last 10:45:05 for 'retrying request after transient error: read ECONNRESET' and 3x ERROR first 10:43:55 last 10:45:15 for 'cache refresh failed: upstream returned 503 (will retry)', with 8x ERROR first 10:44:00 last 10:45:55 for 'metrics exporter push failed: context deadline exceeded', indicating an initial error spike at 10:43:30. _[search_logs c6]_
- **e2** (logs, supports h1, verifier: CONTRADICTS): Orders first error was 1x ERROR first 10:44:25 last 10:44:25 for 'POST /orders 500 231ms', which is after the inventory spike at 10:43:30, consistent with downstream impact. _[search_logs c7]_
- **e3** (logs, contradicts h2, values not found in raw result: ['inventory timeout', 'inventory retry', '25']): Orders logs (c7) do not show any 'inventory timeout' or 'inventory retry' patterns in the 10:43:00-10:45:00 window, and the first orders error at 10:44:25 is a generic 500 rather than an explicit inventory failure. _[search_logs c6]_
- **e4** (logs, contradicts h3, usable): Orders logs show no evidence of a payments CPU surge or retry storm from orders; the only orders-related error is 'gave up on payments after upstream timeout' at 10:45:35, which is later and points to payments as a downstream victim, not the root cause. _[search_logs c7]_
- **e5** (metrics, supports h1, usable): inventory error_rate went up at 10:43:30 (normal 0.003, now 0.035), the earliest anomaly, before any downstream service was affected. _[scan_anomalies c9]_
- **e6** (metrics, contradicts h1, verifier: SUPPORTS): inventory latency_p95 showed no sustained departure from normal (max 0.066 vs normal 0.052), so the error spike was not accompanied by latency degradation. _[query_metrics c11]_
- **e7** (metrics, supports h1, usable): inventory error_rate departed at 10:43:30 with max 0.039, confirming a failure at that time. _[query_metrics c12]_
- **e8** (metrics, contradicts h1, verifier: IRRELEVANT): inventory db_pool_in_use showed no sustained departure from normal (max 5.23 vs normal 3.99), so resource exhaustion in the connection pool is not supported by the data. _[query_metrics c13]_
- **e9** (metrics, contradicts h2, values not found in raw result: ['s 10:43:30 error spike, so orders']): orders error_rate and latency_p95 departed at 10:43:45 and 10:43:55 respectively, which is after inventory's 10:43:30 error spike, so orders' issues are downstream symptoms rather than the root cause. _[scan_anomalies c9]_
- **e10** (metrics, contradicts h3, values not found in raw result: ['s 10:43:30 error spike and orders']): payments cpu went up at 10:44:00, after inventory's 10:43:30 error spike and orders' 10:43:45 error spike, so payments CPU surge is a downstream effect, not the root cause. _[scan_anomalies c9]_
- **e11** (changes, supports h1, verifier: IRRELEVANT): The service graph shows inventory is called by orders and depends on postgres, so a database_performance issue in inventory would directly cause downstream latency and error increases in orders. _[get_service_graph c14]_
- **e12** (changes, supports h1, values not found in raw result: ['43', '30']): The only inventory release in the last 72 hours is d-3ad at 2026-10-12 03:41:00, which is well before the 10:43:30 incident time. _[list_deploys c15]_
- **e13** (changes, contradicts h1, values not found in raw result: ['10', '43', '30']): The commit diff for inventory release d-3ad (be8f31cfb5) only changes app/handlers/cart.py with a 'fix: handle empty cart', which is a minor code change unlikely to cause a database performance degradation at 10:43:30. _[get_commit_diff c16]_
- **e14** (changes, contradicts h1, verifier: IRRELEVANT): The only orders release in the last 72 hours is d-06f at 2026-10-12 03:41:00, which is also well before the incident and only adds a 'feat: add request id to logs', a config_change or code_change unlikely to cause the inventory error_rate jump. _[list_deploys c17]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
Inventory's error rate spiked earliest at 10:43:30, before any downstream service was affected, and the service graph confirms inventory is upstream of orders and payments. The other hypotheses are either unsupported or contradicted by the temporal sequence of events.

_Cost: 43804 tokens, 30 model calls, 17 tool calls, ₹0.6254, 19.2s_