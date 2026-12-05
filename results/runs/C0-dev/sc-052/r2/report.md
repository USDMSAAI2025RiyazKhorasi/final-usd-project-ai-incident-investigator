# Preliminary investigation report: C0-sc-052-r2

**Root cause:** code change in **orders**. The orders service memory spiked to 502 MB at 04:19:45 following a code deploy at 03:17:00 (commit c270d104d7 by m.chen) that modified app/logging.py to add request id to logs, likely causing a memory leak or unbounded log growth.

**Gate:** pass  |  confidence: stated 0.75, agreement n/a, evidence margin 8.00, calibrated 0.80

## Hypotheses (ranked)
1. code_change in orders (h1): The orders service memory spiked to 502 MB at 04:19:45 following a code deploy at 03:17:00 (commit c270d104d7 by m.chen) that modified app/logging.py to add request id to logs, likely causing a memory leak or unbounded log growth.
2. resource_exhaustion in orders (h2): Orders memory is high due to an unrelated memory leak or resource exhaustion not tied to the recent logging code change.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed orders memory went up at 04:19:45 (normal 227, now 502) and orders latency_p95 went up at 04:19:50 (normal 0.081, now 0.179), before gateway latency at 04:22:55. _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): list_deploys showed orders release d-48f at 2026-10-14 03:17:00 (commit c270d104d7, by m.chen) is the most recent orders deploy, about 1 hour before the memory spike. _[list_deploys c2]_
- **e3** (single, supports h1, usable): get_commit_diff for c270d104d7 showed only app/logging.py was changed (+14 -3) with the message 'feat: add request id to logs'. _[get_commit_diff c3]_
- **e4** (single, supports h1, usable): query_metrics for orders memory showed normal 227, now 502, max 502, min 221, departed at 04:19:45. _[query_metrics c4]_
- **e5** (single, supports h1, usable): get_service_graph showed orders depends on postgres and is called by gateway, with no external dependencies that could explain the isolated memory spike. _[get_service_graph c5]_
- **e6** (single, contradicts h2, usable): query_metrics for orders db_pool_in_use showed normal 5.64, now 5.99, max 7.17, min 3.50 with no sustained departure, ruling out database connection exhaustion. _[query_metrics c6]_
- **e7** (single, contradicts h2, usable): query_metrics for orders cpu showed normal 0.341, now 0.396, max 0.410, min 0.267 with no sustained departure, ruling out CPU exhaustion. _[query_metrics c7]_
- **e8** (single, supports h1, usable): get_alert showed HighMemory fired on orders at 04:22:35 UTC with orders memory above 85% of limit, and data before 04:17:00 is unavailable. _[search_logs c12]_

## Proposed action
rollback **orders** {'to_deploy': 'd-fc5'} - status awaiting_approval, expires 07:43:55 UTC, needs role `approver`

## Summary
The orders service experienced a memory spike to 502 MB starting at 04:19:45, approximately one hour after the most recent code deploy (d-48f at 03:17:00) that modified app/logging.py to add request id to logs. No other resources (CPU, db connections, request rate) are significantly elevated, and no error logs are present, pointing to a code change-induced memory issue in orders as the root cause.

_Cost: 50717 tokens, 19 model calls, 15 tool calls, ₹0.6740, 17.1s_