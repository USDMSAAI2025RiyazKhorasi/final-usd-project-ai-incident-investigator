# Preliminary investigation report: C0-sc-052-r1

**Root cause:** resource exhaustion in **orders**. orders memory grew from 227MB to 502MB starting at 04:19:45, with subsequent GC pauses and heap_used=437MB, indicating internal memory pressure with no external dependency or code change explaining the spike.

**Gate:** pass  |  confidence: stated 0.75, agreement n/a, evidence margin -3.00, calibrated 0.23

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders memory grew from 227MB to 502MB starting at 04:19:45, with subsequent GC pauses and heap_used=437MB, indicating internal memory pressure with no external dependency or code change explaining the spike.
2. code_change in orders (h2): The only recent deploy (03:17:00) added request id to logs, which could theoretically increase memory if logging is unbounded, but the change is too small to explain a 2x memory increase.
3. dependency_unavailable in orders (h3): A slow or failing downstream dependency could cause request accumulation in orders, but all dependent services (inventory, notifications, payments) show normal memory and latency.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed orders memory departed at 04:19:45 (normal 227, now 502), the earliest anomaly in the system. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): query_metrics for orders memory showed normal 227, now 502, max 502, min 221, departed at 04:19:45. _[query_metrics c3]_
- **e3** (single, supports h1, usable): search_logs for orders at level ALL found 6x WARN first 04:21:55 last 04:23:00: gc pause 900ms heap_used=437MB. _[search_logs c10]_
- **e4** (single, contradicts h1, usable): query_metrics for orders error_rate showed normal 0.013, no sustained departure, contradicting a dependency failure or error storm as the cause. _[query_metrics c12]_
- **e5** (single, contradicts h1, usable): query_metrics for inventory memory showed normal 153, now 156, no sustained departure, contradicting a downstream memory issue. _[query_metrics c13]_
- **e6** (single, contradicts h1, usable): query_metrics for payments memory showed normal 173, now 171, no sustained departure, contradicting a downstream memory issue. _[query_metrics c15]_
- **e7** (single, contradicts h1, usable): query_metrics for inventory latency_p95 showed normal 0.064, now 0.069, no sustained departure, contradicting a downstream latency issue. _[query_metrics c16]_
- **e8** (single, contradicts h1, usable): query_metrics for notifications latency_p95 showed normal 0.041, now 0.035, no sustained departure, contradicting a downstream latency issue. _[query_metrics c18]_
- **e9** (single, contradicts h1, usable): query_metrics for payments latency_p95 showed normal 0.148, now 0.160, no sustained departure, contradicting a downstream latency issue. _[query_metrics c19]_
- **e10** (single, contradicts h2, usable): get_commit_diff for c270d104d7 showed only app/logging.py (+14 -3), a minimal log change unlikely to cause a 2x memory increase. _[get_commit_diff c20]_

## Open contradictions
- e4 against h1
- e5 against h1
- e6 against h1
- e7 against h1
- e8 against h1
- e9 against h1

## Proposed action
restart **orders**  - status awaiting_approval, expires 07:43:38 UTC, needs role `approver`

## Summary
The orders service experienced a memory spike from 227MB to 502MB starting at 04:19:45, with subsequent GC pauses and heap_used=437MB. All dependent services (inventory, notifications, payments) show normal memory and latency, and the only recent deploy is a minimal log change. This points to an internal resource exhaustion in orders, though the exact trigger (e.g., a memory leak or unbounded growth) is not fully identified by available metrics.

_Cost: 79700 tokens, 26 model calls, 24 tool calls, ₹1.0260, 28.2s_