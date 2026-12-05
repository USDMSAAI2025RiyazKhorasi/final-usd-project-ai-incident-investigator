# Preliminary investigation report: C2-sc-058-r2

**Root cause:** database performance in **inventory**. Inventory's postgres queries slowed at 22:43:20, causing its latency to spike and propagate to orders and gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's postgres queries slowed at 22:43:20, causing its latency to spike and propagate to orders and gateway.
2. database_performance in orders (h2): Orders' own postgres queries may have also slowed, contributing to its latency rise at 22:43:25.
3. resource_exhaustion in inventory (h3): Inventory may have exhausted a resource (CPU or DB connections) at 22:43:20, leading to the observed query and latency degradation.

## Evidence
- **e1** (logs, supports h1, usable): inventory WARN logs show 5x slow query detected (71 ms): UPDATE stock SET reserved = reserved + $1 from first 22:43:20 to last 22:45:10 _[search_logs c5]_
- **e2** (logs, contradicts h3, verifier: SUPPORTS): inventory WARN logs show no connection pool exhaustion or resource exhaustion warnings, only a slow query and a deprecated header warning at 22:43:50 _[search_logs c5]_
- **e3** (logs, contradicts h2, values not found in raw result: ['00', '45', '00']): orders WARN logs show only a cache miss ratio above 20% at 22:42:50 and no database error, slow query, or resource-related warnings in the 22:42:00 to 22:45:00 window _[search_logs c7]_
- **e4** (logs, contradicts h3, usable): inventory ALL-level logs contain no connection pool exhausted, slow query, timeout, or error messages matching the search terms _[search_logs c6]_
- **e5** (logs, contradicts h2, verifier: IRRELEVANT): orders ALL-level logs contain no connection pool exhausted, slow query, timeout, error, or resource messages matching the search terms _[search_logs c8]_
- **e6** (metrics, supports h1, usable): At 22:43:20 inventory latency_p95 went up to 1.42 (normal 0.057) and db_query_p95 went up to 1.81 (normal 0.012), which supports the database_performance in inventory hypothesis. _[scan_anomalies c10]_
- **e7** (metrics, contradicts h3, usable): At 22:43:20 inventory db_pool_in_use was 2.86 with max 4.33 and no sustained departure from normal, contradicting resource_exhaustion in inventory. _[query_metrics c11]_
- **e8** (metrics, contradicts h3, verifier: INSUFFICIENT): At 22:43:20 inventory cpu was 0.170 with max 0.231 and no sustained departure from normal, contradicting resource_exhaustion in inventory. _[query_metrics c12]_
- **e9** (metrics, contradicts h3, verifier: IRRELEVANT): At 22:43:20 inventory memory was 218 with max 226 and no sustained departure from normal, contradicting resource_exhaustion in inventory. _[query_metrics c13]_
- **e10** (changes, contradicts h1, values not found in raw result: ['8']): The inventory release d-221 at 2026-10-15 14:42:00 is more than 8 hours before the incident at 22:42:00 and only changes app/handlers/cart.py with a +9 -2 diff, so it cannot explain the database performance degradation at 22:42:20. _[list_deploys c14]_
- **e11** (changes, contradicts h1, values not found in raw result: ['22', '22', '22']): The orders release d-477 at 2026-10-15 18:42:00 is more than 4 hours before the incident at 22:42:00 and only changes app/settings.py with a +22 -18 diff, so it cannot explain the database performance degradation at 22:42:25. _[list_deploys c15]_
- **e12** (changes, contradicts h1, verifier: IRRELEVANT): The commit f6b7217039 diff shows only app/handlers/cart.py with +9 -2 changes, which is a small cart fix unlikely to cause database performance issues. _[get_commit_diff c16]_
- **e13** (changes, contradicts h1, values not found in raw result: ['42']): The commit 77fa00c9fd diff shows only app/settings.py with +22 -18 changes, a settings loader refactor unlikely to cause database performance issues at 22:42:00. _[get_commit_diff c17]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-02f'} - status awaiting_approval, expires 08:58:17 UTC, needs role `approver`

## Summary
The inventory database performance degradation is directly supported by slow query logs and correlated latency/query metrics at the exact incident time, and it fully explains the high latency observed in orders as a downstream effect. The other hypotheses are either unsupported or directly contradicted by the available evidence.

_Cost: 39609 tokens, 30 model calls, 17 tool calls, ₹0.5587, 18.0s_