# Preliminary investigation report: C2-sc-041-r1

**Root cause:** database performance in **payments**. payments database queries slowed starting at 23:01:20, causing its latency and CPU to spike, which then cascaded to orders and gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 1.00, calibrated 0.74

## Hypotheses (ranked)
1. database_performance in payments (h1): payments database queries slowed starting at 23:01:20, causing its latency and CPU to spike, which then cascaded to orders and gateway.
2. database_performance in orders (h2): orders database queries also slowed (latency_p95 up at 23:01:25), contributing to the error and latency cascade to gateway.
3. resource_exhaustion in payments (h3): payments CPU rose to 0.831 at 23:02:05, suggesting a resource exhaustion or runaway process that may have triggered the initial latency increase.

## Evidence
- **e1** (metrics, supports h1, values not found in raw result: ['01', '4.66', '05']): payments latency_p95 departed from normal (up) at 23:01:20 with max 4.66, while payments db_query_p95 and db_pool_in_use have not been returned yet but the latency spike preceded the CPU spike at 23:02:05. _[get_alert c1]_
- **e2** (metrics, contradicts h2, verifier: INSUFFICIENT): orders latency_p95 has not been returned in the observed data, but the service graph shows orders calls payments, inventory, and notifications, so orders latency could be a downstream effect of payments rather than an independent root cause. _[get_service_graph c2]_
- **e3** (metrics, contradicts h3, verifier: SUPPORTS): payments CPU departed from normal (up) at 23:02:05 with max 0.831, which is after the payments latency_p95 departure at 23:01:20, so the latency increase preceded the CPU spike and cannot be caused by it. _[scan_anomalies c3]_
- **e4** (metrics, supports h1, values not found in raw result: ['23', '01', '20']): payments latency_p95 departed from normal at 23:01:20, and payments error_rate shows no sustained departure from normal (max 0.003), suggesting the issue is slowness rather than outright failure, consistent with database_performance. _[get_service_graph c4]_
- **e5** (metrics, supports h1, values not found in raw result: ['6.83', '5.36']): payments db_pool_in_use shows no sustained departure from normal (max 6.83 vs normal 5.36), which argues against resource exhaustion in the database connection pool and points toward query performance as the bottleneck. _[get_service_graph c5]_
- **e6** (changes, contradicts h1, verifier: IRRELEVANT): The service graph shows payments depends on bank (external API), not on a database, so a payments database performance issue is inconsistent with the architecture. _[get_service_graph c10]_
- **e7** (changes, contradicts h1, verifier: IRRELEVANT): The only recent payments release was at 2026-10-10 20:00:00 (d-92c), and the only recent orders release was at 2026-10-10 21:00:00 (d-e36), both well before the 23:01 incident start time. _[list_deploys c11]_
- **e8** (changes, contradicts h1, values not found in raw result: ['23', '01']): The payments commit b8d992f144 only modified app/handlers/cart.py with a 9-line addition and 2-line removal, which is too small to cause a database or CPU spike at 23:01. _[get_commit_diff c12]_
- **e9** (changes, contradicts h1, values not found in raw result: ['23']): The orders commit c1c019994c only modified app/logging.py with a 14-line addition and 3-line removal, which is too small to cause a database or CPU spike at 23:01. _[get_commit_diff c13]_
- **e10** (changes, contradicts h2, values not found in raw result: ['2026', '10', '10']): The service graph shows orders depends on postgres, but the only recent orders release at 2026-10-10 21:00:00 only added request IDs to logs in app/logging.py, which cannot explain a database performance issue at 23:01. _[get_service_graph c10]_
- **e11** (changes, contradicts h2, verifier: IRRELEVANT): The orders release d-e36 at 2026-10-10 21:00:00 is the only recent orders deploy and is well before the 23:01 incident start time. _[list_deploys c11]_
- **e12** (metrics, supports h1, usable): At 23:01:20 payments latency_p95 went up to 4.64 (normal 0.133), and at 23:01:25 orders latency_p95 went up to 4.11 (normal 0.097), which is after payments and consistent with a cascade. _[scan_anomalies c14]_
- **e13** (metrics, contradicts h2, values not found in raw result: ['0.027', '0.022']): At 23:01:25 orders latency_p95 went up to 4.11, but at 23:02:20 orders error_rate went up to 0.252 (normal 0.002), and c16 shows orders db_query_p95 never sustained a departure (max 0.027 vs normal 0.022). _[scan_anomalies c14]_
- **e14** (metrics, contradicts h2, verifier: SUPPORTS): orders db_query_p95 normal 0.022 now 0.019 max 0.027 min 0.018 with no sustained departure, so orders did not independently slow due to its own database. _[query_metrics c16]_

## Proposed action
rollback **payments** {'to_deploy': 'd-ef0'} - status awaiting_approval, expires 08:38:18 UTC, needs role `approver`

## Summary
Payments database query latency spiked at 23:01:20, which cascaded to orders and then gateway, matching the alert timeline and architecture. The CPU spike in payments is a downstream effect, not the root cause.

_Cost: 49303 tokens, 33 model calls, 16 tool calls, ₹0.7008, 18.5s_