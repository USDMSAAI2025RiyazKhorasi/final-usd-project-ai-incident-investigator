# Preliminary investigation report: C2-sc-056-r3

**Root cause:** resource exhaustion in **orders**. orders exhausted its database connection pool, causing its own latency and error rate to spike and subsequently propagating to gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders exhausted its database connection pool, causing its own latency and error rate to spike and subsequently propagating to gateway.
2. database_performance in orders (h2): orders' database queries slowed down, which filled the connection pool and led to the observed latency and error rate increases.
3. dependency_unavailable in orders (h3): orders could not reach a dependent service (payments, inventory, or notifications), causing it to hold database connections and time out.

## Evidence
- **e1** (logs, supports h1, values not found in raw result: ['could not acquire connection: pool timeout after 30000ms (size=20)', '6', '08']): orders service logs show 6x ERROR from 08:53:45 to 08:54:15: 'could not acquire connection: pool timeout after 30000ms (size=20)' _[get_service_graph c4]_
- **e2** (logs, supports h1, verifier: SUPPORTS): The same 6x ERROR pattern in orders at 08:53:45-08:54:15 shows direct database connection pool exhaustion with size=20 and 30000ms timeout _[search_logs c5]_
- **e3** (logs, contradicts h3, values not found in raw result: ['08', '53', '00']): No WARN+ log lines for orders matching 'payment inventory notification timeout error' around 08:53:00, so there is no evidence of calls to payments, inventory, or notifications timing out or erroring _[search_logs c6]_
- **e4** (logs, contradicts h2, values not found in raw result: ['08', '53', '00']): No WARN+ log lines for orders matching 'slow query' around 08:53:00, so there is no evidence of slow database queries in orders _[search_logs c7]_
- **e5** (logs, supports h1, verifier: SUPPORTS): The repeated 'could not acquire connection: pool timeout after 30000ms (size=20)' errors confirm orders exhausted its database connection pool _[search_logs c8]_
- **e6** (metrics, supports h1, usable): At 08:53:00 orders db_pool_in_use went up to 20.00 (normal 4.39), and at 08:53:45 orders error_rate went up to 0.131 (normal 0.002) and latency_p95 to 3.98 (normal 0.081), with gateway following at the same time. _[scan_anomalies c10]_
- **e7** (metrics, supports h1, usable): orders db_pool_in_use departed from normal (up) at 08:53:00 with value 20.00, max 20.00, min 2.95. _[query_metrics c11]_
- **e8** (metrics, contradicts h3, verifier: IRRELEVANT): payments dependency_up is normal at 1.00 with no sustained departure from normal. _[query_metrics c12]_
- **e9** (metrics, contradicts h3, verifier: IRRELEVANT): inventory dependency_up is normal at 1.00 with no sustained departure from normal. _[query_metrics c13]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The orders release d-f30 (commit 9431a6beac) only added 9 lines and removed 2 lines in app/handlers/cart.py to handle empty cart, with no database or connection pool changes. _[get_commit_diff c16]_
- **e11** (changes, contradicts h1, verifier: IRRELEVANT): The inventory release d-f2e (commit 5565be618d) only refactored app/settings.py with a settings loader change, with no database query or connection pool modifications. _[get_commit_diff c17]_
- **e12** (changes, contradicts h1, verifier: IRRELEVANT): The only releases in the last 72 hours are orders d-f30 at 2026-10-15 01:51:00, inventory d-f2e at 2026-10-15 01:51:00, notifications d-dd5 at 2026-10-15 01:51:00, gateway d-9b6 at 2026-10-15 06:51:00, payments d-d6d at 2026-10-15 06:51:00, and inventory d-0e3 at 2026-10-17 08:49:47, none of which show obvious database load or connection pool changes in the diffs reviewed. _[list_deploys c15]_
- **e13** (changes, contradicts h1, values not found in raw result: ['08', '53']): The only orders release in the last 72 hours is d-f30 at 2026-10-15 01:51:00, which is well before the 08:53:00 incident time and its diff only changes app/handlers/cart.py with a +9/-2 'fix: handle empty cart', showing no reduction in database connection pool size or increase in query concurrency. _[list_deploys c18]_
- **e14** (changes, contradicts h1, verifier: IRRELEVANT): Commit 9431a6beac by s.okafor on orders only touches app/handlers/cart.py with a +9/-2 change to handle empty cart, which does not affect database connection pool configuration or query concurrency. _[get_commit_diff c19]_
- **e15** (changes, contradicts h1, verifier: IRRELEVANT): No other orders releases occurred in the last 72 hours before d-f30, and the other service releases (inventory d-f2e, notifications d-dd5, gateway d-9b6, payments d-d6d, inventory d-0e3) are unrelated to orders connection pool settings. _[list_deploys c20]_
- **e16** (metrics, contradicts h1, verifier: IRRELEVANT): orders db_query_p95 was normal (0.017-0.028s, normal 0.024s) in the 10 minutes preceding 08:53:00, so the connection pool exhaustion was not caused by slow database queries. _[query_metrics c23]_
- **e17** (metrics, supports h1, usable): At 08:53:00 orders db_pool_in_use jumped to 20.00 (normal 4.39), and at 08:53:45 gateway and orders error_rate and latency_p95 spiked, consistent with h1's propagation pattern. _[scan_anomalies c22]_
- **e18** (metrics, contradicts h2, verifier: SUPPORTS): db_query_p95 never departed from normal before 08:53:00, contradicting h2 that orders' database queries slowed down and filled the connection pool. _[scan_anomalies c22]_
- **e19** (metrics, contradicts h3, verifier: SUPPORTS): No dependency_up anomaly is reported for payments, inventory, or notifications before 08:53:00, and orders' own db_pool_in_use spike preceded any gateway symptoms, making h3 unlikely. _[scan_anomalies c22]_

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 08:56:16 UTC, needs role `approver`

## Summary
The metrics show orders db_pool_in_use hit the ceiling of 20 at 08:53:00 before any gateway symptoms, and the error and latency spikes propagated from orders to gateway exactly as h1 predicts. h2 and h3 are contradicted by the lack of slow query warnings and the absence of any dependency_up anomalies.

_Cost: 56735 tokens, 45 model calls, 23 tool calls, ₹0.7930, 26.4s_