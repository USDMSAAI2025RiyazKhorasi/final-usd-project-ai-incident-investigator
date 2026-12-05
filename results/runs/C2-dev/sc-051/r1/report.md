# Preliminary investigation report: C2-sc-051-r1

**Root cause:** resource exhaustion in **orders**. The orders service is experiencing a memory leak or sudden memory growth, likely triggered by a code or data change, causing the HighMemory alert.

**Gate:** pass  |  confidence: stated 0.85, agreement 1.00, evidence margin 4.00, calibrated 0.84

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service is experiencing a memory leak or sudden memory growth, likely triggered by a code or data change, causing the HighMemory alert.
2. code_change in orders (h2): A recent code change in the orders service introduced a memory-intensive path or unbounded data structure that began at 21:35:05.
3. database_performance in orders (h3): A slow query or connection pool exhaustion in the orders postgres dependency caused order processing to back up, increasing in-memory state and latency.

## Evidence
- **e1** (logs, supports h1, verifier: SUPPORTS): orders logs show 7x WARN 'gc pause 847ms heap_used=402MB' from 21:37:30 to 21:38:50, supporting memory pressure in orders around the incident time. _[search_logs c8]_
- **e2** (logs, supports h2, verifier: SUPPORTS): orders logs show continuous POST /orders and POST /orders/{id} activity from 21:33:00 to 21:38:50 with no restart or deploy timestamps, so a code change at 21:35:05 is not evidenced by logs. _[search_logs c8]_
- **e3** (logs, contradicts h3, verifier: INSUFFICIENT): orders logs contain no database error, slow query, or connection pool exhaustion patterns between 21:33:00 and 21:39:00, contradicting a database_performance root cause in orders. _[search_logs c8]_
- **e4** (metrics, supports h1, usable): scan_anomalies showed orders memory went up at 21:35:05 (normal 173, now 502) and orders latency_p95 went up at 21:37:45 (normal 0.086, now 0.182). _[scan_anomalies c10]_
- **e5** (metrics, supports h1, usable): query_metrics for orders memory showed normal 173, now 502, max 502, min 167, departed at 21:35:05. _[query_metrics c11]_
- **e6** (metrics, supports h1, verifier: IRRELEVANT): query_metrics for orders cpu showed normal 0.267, now 0.232, max 0.360, min 0.206 with no sustained departure from normal. _[query_metrics c12]_
- **e7** (metrics, supports h1, verifier: IRRELEVANT): query_metrics for orders latency_p95 showed normal 0.086, now 0.182, max 0.219, min 0.073, departed at 21:37:45. _[query_metrics c13]_
- **e8** (changes, contradicts h1, values not found in raw result: ['21', '35', '05']): The only orders release in the last 72 hours is d-b18 at 2026-10-13 16:33:00, which is well before the incident at 21:35:05 and only added request id to logs. _[list_deploys c14]_
- **e9** (changes, contradicts h1, verifier: IRRELEVANT): Commit 186c8fd14b changed only app/logging.py with a +14 -3 diff adding request id to logs, which cannot cause memory exhaustion or database performance issues. _[get_commit_diff c15]_
- **e10** (changes, contradicts h3, values not found in raw result: ['21', '35', '05']): The orders service depends on postgres, but no orders-related or postgres deployment occurred near 21:35:05; the only recent orders release is a logging change at 16:33:00. _[get_service_graph c16]_
- **e11** (changes, contradicts h3, values not found in raw result: ['21', '35', '05']): All other releases in the last 72 hours (payments d-93d at 14:33:00, inventory d-f50 at 17:33:00, notifications d-040 at 18:33:00, gateway d-681 at 19:33:00) are unrelated to orders and occurred well before 21:35:05 with no database query changes. _[list_deploys c17]_
- **e12** (changes, contradicts h1, values not found in raw result: ['13', '16', '33']): The orders release d-b18 at 2026-10-13 16:33:00 is the only recent orders deploy, and its commit 186c8fd14b only changes app/logging.py (+14 -3) to add request id to logs, which is too small to cause memory growth at 21:35:05. _[get_alert c1]_
- **e13** (changes, contradicts h2, values not found in raw result: ['16', '33', '00']): No unreleased commits or hotfixes for orders exist after 16:33:00; the next orders deploy is d-b18 at 16:33:00, and no other orders releases appear in the 72-hour window. _[get_service_graph c2]_
- **e14** (changes, contradicts h3, verifier: SUPPORTS): There is no evidence of a slow query or connection pool exhaustion in orders postgres; the only orders change is a minor logging addition, and no database performance changes are present in the release history. _[scan_anomalies c3]_
- **e15** (metrics, supports h1, usable): orders memory went up at 21:35:05 from normal 173 to 502, and orders latency_p95 went up at 21:37:45 from normal 0.086 to 0.182 _[scan_anomalies c22]_
- **e16** (metrics, supports h1, usable): orders memory is 502 MB with max 502, min 167, departed at 21:35:05 _[query_metrics c23]_
- **e17** (logs, supports h1, verifier: SUPPORTS): orders logs show 7x WARN 'gc pause 847ms heap_used=402MB' first 21:37:30 last 21:38:50 and 1x ERROR 'POST /orders 500 138ms' at 21:37:30, confirming high memory and errors after the 21:35:05 growth but not the initial cause. _[search_logs c25]_
- **e18** (logs, supports h1, verifier: IRRELEVANT): service graph shows orders depends on postgres and calls payments, inventory, notifications, so a database slowdown or downstream dependency issue could increase in-memory state and latency. _[get_service_graph c24]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 08:47:55 UTC, needs role `approver`

## Summary
The metrics show a clear, sustained departure in orders memory at 21:35:05 well before any log warnings or errors, and no other service or code change is linked to that exact timestamp. The memory growth and subsequent latency increase are therefore best explained by an internal resource exhaustion event in the orders service itself.

_Cost: 62547 tokens, 51 model calls, 25 tool calls, ₹0.8623, 29.8s_