# Preliminary investigation report: C0-sc-056-r3

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool (size 20), causing p95 latency to spike and connection acquisition timeouts.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 5.00, calibrated 0.85

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool (size 20), causing p95 latency to spike and connection acquisition timeouts.
2. code_change in orders (h2): The recent 'fix: handle empty cart' commit (9431a6beac) introduced a connection leak in cart.py.
3. database_performance in orders (h3): Slow database queries in orders caused the connection pool to back up and time out.

## Evidence
- **e1** (single, supports h1, usable): At 08:53:00, orders db_pool_in_use departed from normal (4.39 to 20.00), the earliest anomaly. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): orders db_pool_in_use is now 20.00 with max 20.00, confirming the pool is fully saturated. _[query_metrics c4]_
- **e3** (single, supports h1, usable): orders db_query_p95 is normal (0.020), ruling out slow database queries as the cause. _[query_metrics c5]_
- **e4** (single, supports h1, usable): orders logs show ERROR 'could not acquire connection: pool timeout after 30000ms (size=20)' at 08:53:45. _[search_logs c8]_
- **e5** (single, supports h1, usable): The HighLatency alert on orders fired at 08:53:57 UTC with p95 latency above 1s for 30s. _[get_alert c1]_

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 07:46:49 UTC, needs role `approver`

## Summary
The orders service experienced a database connection pool exhaustion (size 20) starting at 08:53:00 UTC, as shown by the db_pool_in_use spike to 20.00 and log errors about pool timeout after 30000ms. db_query_p95 remained normal, ruling out slow queries. The gateway latency and error rate spikes at 08:53:45 are downstream symptoms. A recent minor code change in cart.py is unlikely to be the direct cause.

_Cost: 17955 tokens, 11 model calls, 9 tool calls, ₹0.2383, 5.1s_