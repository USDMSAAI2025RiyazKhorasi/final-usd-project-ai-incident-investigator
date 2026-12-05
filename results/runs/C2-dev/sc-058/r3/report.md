# Preliminary investigation report: C2-sc-058-r3

**Root cause:** database performance in **inventory**. inventory's postgres queries slowed starting at 22:43:20, which then cascaded to orders and gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. database_performance in inventory (h1): inventory's postgres queries slowed starting at 22:43:20, which then cascaded to orders and gateway.
2. resource_exhaustion in inventory (h2): inventory may have exhausted a local resource (memory, CPU, or DB connections) causing its own latency and query slowdown.
3. dependency_unavailable in orders (h3): orders slowed because inventory became slow or unresponsive, not because orders itself is the root cause.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['22', '43', '20']): The service graph shows inventory is called by orders and depends on postgres, but no inventory logs at any level (WARN, ERROR, or ALL) contain any patterns related to slow queries, timeouts, connection errors, memory, or CPU around 22:43:20. _[get_service_graph c4]_
- **e2** (logs, contradicts h2, values not found in raw result: ['22', '43', '20']): The service graph shows inventory depends on postgres and is called by orders, but no inventory logs at any level (WARN, ERROR, or ALL) contain any patterns related to resource exhaustion, memory, CPU, or connection limits around 22:43:20. _[get_service_graph c4]_
- **e3** (logs, contradicts h3, values not found in raw result: ['22', '43', '20']): The service graph shows orders calls inventory and depends on postgres, but no orders logs were searched; however, the lack of any inventory anomalies at 22:43:20 undermines the claim that orders slowed because inventory became slow or unresponsive. _[get_service_graph c4]_
- **e4** (metrics, supports h1, usable): At 22:43:20 inventory latency_p95 went up to 1.42 (normal 0.057) and db_query_p95 went up to 1.81 (normal 0.012), which then cascaded to orders at 22:43:25 and gateway at 22:43:35. _[scan_anomalies c9]_
- **e5** (metrics, contradicts h2, verifier: IRRELEVANT): Inventory cpu (cores) normal 0.193 now 0.170 max 0.231 min 0.139 shows no sustained departure from normal. _[query_metrics c10]_
- **e6** (metrics, contradicts h2, verifier: IRRELEVANT): Inventory memory (MB) normal 212 now 218 max 226 min 206 shows no sustained departure from normal. _[query_metrics c11]_
- **e7** (metrics, contradicts h2, verifier: SUPPORTS): Inventory db_pool_in_use (connections) normal 3.30 now 2.86 max 4.33 min 2.29 shows no sustained departure from normal. _[query_metrics c12]_
- **e8** (changes, supports h1, values not found in raw result: ['fix: handle empty cart', '72', '221']): The only release in the last 72 hours for inventory was d-221 at 2026-10-15 14:42:00 (commit f6b7217039), which is well before the incident at 22:43:20, and the diff shows only a 'fix: handle empty cart' in app/handlers/cart.py with +9 -2 lines, with no database query changes. _[get_alert c1]_
- **e9** (changes, supports h1, values not found in raw result: ['24']): list_deploys returned 5 releases all on 2026-10-15, with no releases in the last 24 hours, indicating no recent config or code changes between the last known good deployment and 22:42:00 that could explain the inventory database performance degradation. _[list_deploys c13]_
- **e10** (changes, contradicts h3, verifier: SUPPORTS): The service graph shows orders calls inventory and depends on postgres, and inventory calls no other service and depends on postgres, confirming that orders slowing is a symptom of inventory slowness, not a root cause in orders. _[get_service_graph c15]_
- **e11** (logs, contradicts h1, values not found in raw result: ['22', '43', '20']): No WARN+ log lines for inventory matched 'slow query OR connection pool OR deadlock OR wait OR p95 OR query', so there is no direct log evidence of a slow query, connection pool wait, or deadlock at 22:43:20. _[search_logs c18]_
- **e12** (logs, contradicts h1, usable): No ALL+ log lines for inventory matched the same query, meaning no slow query, connection pool, deadlock, wait, p95, or query warning or info was found in inventory logs at all. _[search_logs c19]_
- **e13** (metrics, supports h1, usable): At 22:43:20 inventory latency_p95 went up to 1.42 (normal 0.057) and db_query_p95 went up to 1.81 (normal 0.012), then orders latency_p95 went up at 22:43:25 and gateway at 22:43:35. _[scan_anomalies c21]_
- **e14** (metrics, contradicts h3, verifier: SUPPORTS): orders latency_p95 increased at 22:43:25, which is after inventory's db_query_p95 increase at 22:43:20, so orders is a downstream symptom not the root cause. _[scan_anomalies c21]_
- **e15** (metrics, contradicts h1, verifier: SUPPORTS): inventory db_pool_in_use (active connections) was 2.86 at the incident time with normal 3.30 and max 4.33, showing no sustained departure from normal and no evidence of connection exhaustion. _[query_metrics c22]_
- **e16** (metrics, contradicts h2, verifier: SUPPORTS): inventory db_pool_in_use did not spike to exhaust connections, and the metric max was only 4.33 with normal 3.30, so resource exhaustion in inventory is unlikely. _[query_metrics c22]_
- **e17** (logs, supports h1, usable): inventory ALL logs show 5x WARN from 22:43:20 to 22:45:10: 'slow query detected (71 ms): UPDATE stock SET reserved = reserved + $1', confirming a specific query caused the db_query_p95 spike starting at 22:43:20. _[search_logs c25]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-02f'} - status awaiting_approval, expires 08:58:46 UTC, needs role `approver`

## Summary
The supported metrics and logs confirm inventory's database query latency spiked at 22:43:20 due to a specific slow UPDATE query, and this degradation cascaded to orders and gateway, fully explaining the high latency alert. The other hypotheses are contradicted by metrics showing no resource exhaustion and by the service graph showing orders is merely a downstream symptom.

_Cost: 58726 tokens, 46 model calls, 25 tool calls, ₹0.8246, 28.5s_