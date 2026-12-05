# Preliminary investigation report: C0-sc-055-r1

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool (db_pool_in_use reached max 20 at 01:55:55), causing p95 latency to spike to 2.47s and error_rate to rise to 0.050 at 01:58:35.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 2.00, calibrated 0.80

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool (db_pool_in_use reached max 20 at 01:55:55), causing p95 latency to spike to 2.47s and error_rate to rise to 0.050 at 01:58:35.
2. code_change in orders (h2): The recent settings loader refactor in commit a369894282 at 19:53:00 may have introduced a connection leak or misconfiguration that led to pool exhaustion.
3. config_change in orders (h3): The settings loader refactor may have altered database connection pool parameters, reducing the effective pool size or increasing hold time.

## Evidence
- **e1** (single, supports h1, usable): orders db_pool_in_use went up at 01:55:55 to 20.00 (normal 3.31), and orders latency_p95 went up at 01:58:35 to 2.47 (normal 0.070). _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): orders logs show 'pool timeout: QueuePool limit of size 20 overflow 0 reached, connection timed out after 30s' at 01:58:35. _[search_logs c15]_
- **e3** (single, supports h2, usable): orders had a release d-fbb at 2026-10-14 19:53:00 (commit a369894282) refactoring the settings loader, which could have caused the pool exhaustion. _[list_deploys c13]_
- **e4** (single, supports h1, usable): orders db_query_p95 remained normal at 0.019 (normal 0.018), indicating the issue is not slow queries but connection pool exhaustion. _[query_metrics c5]_
- **e5** (single, contradicts h3, usable): inventory db_pool_in_use stayed normal at 3.88 (normal 3.30), and payments at 5.13 (normal 5.56), so the issue is isolated to orders. _[query_metrics c8]_

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 07:45:59 UTC, needs role `approver`

## Summary
The orders service experienced a database connection pool exhaustion event starting at 01:55:55 UTC, with db_pool_in_use maxing out at 20.00 and logs showing pool timeout errors at 01:58:35 UTC. This caused p95 latency to jump to 2.47s and error_rate to 0.050. The recent settings loader refactor in the orders service at 19:53:00 is a likely contributing factor. The gateway and other downstream services were affected as a symptom, not the root cause.

_Cost: 45029 tokens, 19 model calls, 16 tool calls, ₹0.5787, 12.2s_