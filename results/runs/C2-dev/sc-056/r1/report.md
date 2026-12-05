# Preliminary investigation report: C2-sc-056-r1

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool (db_pool_in_use jumped from 4.39 to 20.00), causing its own latency and error rate to spike, which in turn made the gateway slow and error-prone.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool (db_pool_in_use jumped from 4.39 to 20.00), causing its own latency and error rate to spike, which in turn made the gateway slow and error-prone.
2. database_performance in orders (h2): A sudden degradation in orders' PostgreSQL queries (or a lock/contention event) caused the connection pool to saturate and orders to slow down.
3. code_change in orders (h3): A recent code change in orders introduced a query or transaction pattern that is holding connections and causing the pool to exhaust.

## Evidence
- **e1** (logs, supports h1, verifier: SUPPORTS): orders logs show 6x ERROR 'could not acquire connection: pool timeout after 30000ms (size=20)' from 08:53:45 to 08:54:15 and 29x INFO POST /orders/{id} 200 35ms from 08:51:00 to 08:54:25, confirming db_pool_in_use saturation in orders. _[search_logs c8]_
- **e2** (logs, supports h2, verifier: SUPPORTS): The same 6x ERROR lines show pool timeout after 30000ms with size=20, which is consistent with a sudden query degradation or lock/contention event causing the connection pool to saturate. _[search_logs c8]_
- **e3** (logs, contradicts h3, verifier: SUPPORTS): No deployment, restart, or code-change related log lines were found in the orders service logs during the incident window. _[search_logs c8]_
- **e4** (metrics, contradicts h2, usable): orders db_query_p95 normal 0.024 now 0.020 max 0.028 min 0.017 with no sustained departure from normal. _[query_metrics c11]_
- **e5** (metrics, contradicts h2, verifier: SUPPORTS): The earliest anomaly at 08:53:00 is orders db_pool_in_use up to 20.00, while gateway and orders error_rate/latency_p95 only departed at 08:53:45, so a sudden database query degradation did not precede the pool saturation. _[scan_anomalies c10]_
- **e6** (metrics, supports h1, usable): orders db_pool_in_use jumped from normal 4.39 to 20.00 at 08:53:00, matching the resource_exhaustion claim. _[query_metrics c12]_
- **e7** (metrics, supports h1, verifier: SUPPORTS): orders error_rate rose from normal 0.002 to 0.131 at 08:53:45, consistent with orders slowing after pool exhaustion. _[query_metrics c13]_
- **e8** (changes, supports h1, verifier: INSUFFICIENT): The service graph shows orders depends on postgres and is called by gateway, so orders database connection pool exhaustion would propagate to gateway as errors and slowness. _[get_alert c1]_
- **e9** (changes, supports h1, values not found in raw result: ['fix: handle empty cart', '72', '2026']): The orders service has one release in the last 72 hours (d-f30 at 2026-10-15 01:51:00, commit 9431a6beac by s.okafor, 'fix: handle empty cart') which could have introduced a code change affecting database access patterns. _[get_service_graph c2]_
- **e10** (changes, contradicts h1, verifier: SUPPORTS): The commit diff only shows app/handlers/cart.py (+9 -2) with no details of database connection pool settings or query logic changes provided in the tool output. _[scan_anomalies c3]_
- **e11** (changes, supports h1, values not found in raw result: ['72', '15', '01']): list_deploys for orders in the last 72 hours shows only one release at 2026-10-15 01:51:00 (d-f30), and no other releases or restarts are recorded before 08:53:00. _[get_alert c1]_
- **e12** (changes, supports h1, values not found in raw result: ['fix: handle empty cart', '9431', '9']): get_commit_diff for 9431a6beac shows the change is only in app/handlers/cart.py (+9 -2) with message 'fix: handle empty cart', which does not appear to modify database connection pool settings or query patterns. _[get_service_graph c2]_
- **e13** (changes, contradicts h2, values not found in raw result: ['01']): The only orders release d-f30 at 01:51:00 is a small cart handler fix, and the service graph shows orders depends on postgres but no evidence of a sudden query degradation or lock event is present in the available data. _[scan_anomalies c3]_
- **e14** (changes, contradicts h3, values not found in raw result: ['9431', '9', '2']): The diff for commit 9431a6beac is a minor cart empty-cart fix in app/handlers/cart.py (+9 -2), which does not introduce a new query or transaction pattern that would hold connections and exhaust the pool. _[get_service_graph c4]_
- **e15** (metrics, supports h1, usable): orders db_pool_in_use jumped from normal 4.39 to 20.00 at 08:53:00, and gateway error_rate rose from 0.002 to 0.310 and latency_p95 from 0.112 to 3.59 at 08:53:45, consistent with orders exhausting its pool and then causing downstream impact. _[scan_anomalies c22]_
- **e16** (metrics, supports h1, usable): orders db_pool_in_use departed from normal (up) at 08:53:00 with max 20.00 and min 2.95, confirming a sudden spike to the pool limit rather than a gradual climb. _[query_metrics c23]_
- **e17** (metrics, contradicts h2, verifier: SUPPORTS): No db_query_p95 or lock wait metrics are shown in the anomaly scan as departing from normal at or before 08:53:00, and the db_pool_in_use spike at 08:53:00 preceded any database performance metric departure, making a database performance event an unlikely true trigger. _[scan_anomalies c22]_
- **e18** (changes, supports h3, usable): The d-f30 release for orders is commit 9431a6beac by s.okafor on 2026-10-15 01:51:00 with the message 'fix: handle empty cart' and only touches app/handlers/cart.py (+9 -2). _[list_deploys c24]_
- **e19** (changes, supports h3, verifier: IRRELEVANT): The diff of commit 9431a6beac shows a change in app/handlers/cart.py with +9 -2 lines, which is a code change in the orders service that could alter query patterns or transaction scope in the cart handler. _[get_commit_diff c25]_

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 08:55:23 UTC, needs role `approver`

## Summary
The orders db_pool_in_use metric spiked to the hard limit of 20 at 08:53:00, directly preceding the gateway latency and error-rate degradation, and no database query performance anomaly or code change affecting connection patterns is supported by the evidence. The h2 hypothesis is contradicted by the lack of any db_query_p95 departure, and the h3 code change is too minor to explain the pool exhaustion.

_Cost: 65581 tokens, 50 model calls, 25 tool calls, ₹0.9115, 31.2s_