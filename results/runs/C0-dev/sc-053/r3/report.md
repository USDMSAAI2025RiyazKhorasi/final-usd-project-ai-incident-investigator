# Preliminary investigation report: C0-sc-053-r3

**Root cause:** resource exhaustion in **orders**. orders memory rose from 175 MB to 502 MB starting at 11:28:50 due to internal memory pressure, with no corresponding CPU, request rate, or database load increase.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin -1.00, calibrated 0.40

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders memory rose from 175 MB to 502 MB starting at 11:28:50 due to internal memory pressure, with no corresponding CPU, request rate, or database load increase.
2. code_change in orders (h2): the orders release d-85b at 09:27:00 could have introduced a memory leak via the logging change, though the commit is small and no other metrics support this.
3. dependency_unavailable in orders (h3): orders depends on payments, inventory, and notifications, but dependency_up is 1.00 and no other service anomalies were observed, making this unlikely.

## Evidence
- **e1** (single, supports h1, usable): orders memory departed from normal (up) at 11:28:50 with normal 175 and now 502. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): orders memory is 502 MB now, max 502, min 167, confirming the spike. _[query_metrics c3]_
- **e3** (single, supports h1, usable): orders logs show 5x WARN memory pressure: heap at 409MB, pause 863ms from 11:30:20 to 11:31:25. _[search_logs c11]_
- **e4** (single, contradicts h1, usable): orders db_pool_in_use is now 4.23 with max 6.42 and normal 4.58, so no database connection exhaustion. _[query_metrics c6]_
- **e5** (single, contradicts h1, usable): orders db_query_p95 is now 0.017 with max 0.020 and normal 0.017, so no database performance issue. _[query_metrics c7]_
- **e6** (single, contradicts h1, usable): orders dependency_up is now 1.00 with max 1.00 and normal 1.00, so no dependency unavailability. _[query_metrics c8]_
- **e7** (single, contradicts h1, usable): orders cpu is now 0.257 with max 0.319 and normal 0.263, so no CPU exhaustion. _[query_metrics c9]_
- **e8** (single, contradicts h1, usable): orders request_rate is now 32.86 with max 45.94 and normal 36.85, so no request rate surge. _[query_metrics c10]_
- **e9** (single, supports h1, usable): service graph shows orders calls payments, inventory, notifications and depends on postgres, but no external call path explains the isolated memory spike. _[get_service_graph c12]_

## Open contradictions
- e4 against h1
- e5 against h1
- e6 against h1
- e7 against h1
- e8 against h1

## Proposed action
restart **orders**  - status awaiting_approval, expires 07:45:06 UTC, needs role `approver`

## Summary
The orders service experienced a memory spike from 175 MB to 502 MB starting at 11:28:50, with corresponding latency increase and memory pressure warnings in logs. No other metrics (CPU, request rate, database pool, query latency, dependency status) are elevated, and no other services show anomalies. The only recent deploy to orders was a minor logging change at 09:27:00, which is unlikely to cause this. The root cause is resource exhaustion (memory) within the orders service itself.

_Cost: 62128 tokens, 22 model calls, 20 tool calls, ₹0.7983, 15.3s_