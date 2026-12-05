# Preliminary investigation report: C2-sc-059-r3

**Root cause:** database performance in **inventory**. inventory's postgres queries became slow starting at 05:01:25, which cascaded to orders and then gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. database_performance in inventory (h1): inventory's postgres queries became slow starting at 05:01:25, which cascaded to orders and then gateway.
2. resource_exhaustion in inventory (h2): inventory ran out of a resource it owns (e.g., database connections or memory) causing its own latency and query slowdown.
3. dependency_unavailable in orders (h3): orders is experiencing high latency and errors because inventory is slow or timing out, not because orders itself is the root cause.

## Evidence
- **e1** (logs, supports h1, usable): inventory logs show 17x WARN 'slow query detected (543 ms): UPDATE stock SET reserved = reserved + $1' from first 05:01:50 to last 05:03:40, and 1x WARN 'slow request to /health took 807ms' at 05:03:20. _[search_logs c6]_
- **e2** (logs, contradicts h2, verifier: IRRELEVANT): No ALL+ log lines for inventory matching 'connection memory OOM', contradicting the claim that inventory ran out of a resource it owns. _[search_logs c7]_
- **e3** (metrics, supports h1, usable): At 05:01:25 inventory latency_p95 went up to 1.87 and db_query_p95 went up to 1.82, which is the earliest anomaly and directly indicates query performance degradation in inventory. _[scan_anomalies c10]_
- **e4** (metrics, contradicts h2, verifier: IRRELEVANT): Inventory cpu (cores) had max 0.448 and no sustained departure from normal, so there is no evidence of resource exhaustion in CPU. _[query_metrics c11]_
- **e5** (metrics, contradicts h2, verifier: IRRELEVANT): Inventory memory (MB) had max 156 and no sustained departure from normal, so there is no evidence of resource exhaustion in memory. _[query_metrics c12]_
- **e6** (metrics, contradicts h2, verifier: SUPPORTS): Inventory db_pool_in_use (connections) had max 6.60 and no sustained departure from normal, so there is no evidence of resource exhaustion in database connections. _[query_metrics c13]_
- **e7** (metrics, contradicts h3, verifier: SUPPORTS): Orders latency_p95 went up at 05:01:35, which is after inventory's 05:01:25 anomaly, and orders is on the call path from inventory, so orders is a symptom not the root cause. _[scan_anomalies c10]_
- **e8** (changes, contradicts h1, values not found in raw result: ['2026', '10', '16']): The inventory release d-d85 at 2026-10-16 04:00:00 only changed requirements.txt with a dependency bump and no code or config changes to postgres queries. _[get_commit_diff c16]_
- **e9** (changes, contradicts h1, values not found in raw result: ['6', '2026', '10']): The orders release d-6d2 at 2026-10-16 03:00:00 only added request id logging in app/logging.py and did not touch inventory or its database. _[get_commit_diff c17]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-a27'} - status awaiting_approval, expires 08:59:46 UTC, needs role `approver`

## Summary
Inventory's database query latency and p95 metrics show the earliest anomaly at 05:01:25, directly supported by slow query logs and query performance metrics, and this cascaded to orders and gateway as a downstream symptom.

_Cost: 34346 tokens, 28 model calls, 17 tool calls, ₹0.4750, 17.2s_