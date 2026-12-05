# Preliminary investigation report: C0-sc-052-r3

**Root cause:** code change in **orders**. The commit c270d104d7 in orders (feat: add request id to logs) introduced a memory leak in app/logging.py that caused memory to climb from 227MB to 502MB starting at 04:19:45.

**Gate:** pass  |  confidence: stated 0.75, agreement n/a, evidence margin 4.00, calibrated 0.79

## Hypotheses (ranked)
1. code_change in orders (h1): The commit c270d104d7 in orders (feat: add request id to logs) introduced a memory leak in app/logging.py that caused memory to climb from 227MB to 502MB starting at 04:19:45.
2. resource_exhaustion in orders (h2): An independent memory leak or heap growth unrelated to the code change caused orders memory to exceed 85% of its limit.
3. dependency_unavailable in orders (h3): A failure in the postgres dependency caused orders to buffer data in memory and exhaust resources.

## Evidence
- **e1** (single, supports h1, usable): orders memory departed from normal (227 to 502) at 04:19:45, the earliest anomaly. _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): The only recent orders release is d-48f at 2026-10-14 03:17:00 (commit c270d104d7) by m.chen. _[list_deploys c3]_
- **e3** (single, supports h1, usable): Commit c270d104d7 changed app/logging.py (+14 -3) to add request id to logs. _[get_commit_diff c4]_
- **e4** (single, supports h1, usable): orders memory is now 502MB (max 502), departed from normal (227) at 04:19:45. _[query_metrics c5]_
- **e5** (single, contradicts h1, usable): orders db_pool_in_use is normal (max 7.17, no sustained departure), ruling out database connection exhaustion. _[query_metrics c6]_
- **e6** (single, contradicts h1, usable): orders cpu is normal (max 0.410, no sustained departure), ruling out CPU exhaustion as primary cause. _[query_metrics c8]_
- **e7** (single, contradicts h1, usable): orders has no disk_free metric, so disk exhaustion is not indicated. _[query_metrics c11]_
- **e8** (single, supports h1, usable): gateway (224->227), payments (173->171), inventory (153->156), and notifications (198->198) all show no sustained memory departure, confirming orders is the only affected service. _[query_metrics c15]_
- **e9** (single, supports h1, usable): WARN logs show gc pause 900ms with heap_used=437MB at 04:21:55, consistent with memory pressure from a leak. _[search_logs c7]_
- **e10** (single, supports h1, usable): 2x ERROR POST /orders 500 148ms at 04:22:40-04:22:50 likely caused by memory pressure. _[search_logs c21]_

## Open contradictions
- e5 against h1
- e6 against h1
- e7 against h1

## Proposed action
rollback **orders** {'to_deploy': 'd-fc5'} - status awaiting_approval, expires 07:44:17 UTC, needs role `approver`

## Summary
The HighMemory alert on orders fired at 04:22:35 because orders memory climbed from 227MB to 502MB starting at 04:19:45. The only recent change to orders is commit c270d104d7 at 03:17:00, which modified app/logging.py to add request id to logs. No other service shows memory issues, and database, CPU, and disk metrics are normal. The runbook points to a memory leak, and the post-incident logs show gc pauses and heap usage consistent with memory pressure. Therefore, the root cause is a code change that introduced a memory leak in orders.

_Cost: 88810 tokens, 26 model calls, 21 tool calls, ₹1.1329, 21.5s_