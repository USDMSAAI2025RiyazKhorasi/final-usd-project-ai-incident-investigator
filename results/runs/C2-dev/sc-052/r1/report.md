# Preliminary investigation report: C2-sc-052-r1

**Root cause:** resource exhaustion in **orders**. orders is experiencing a memory leak or memory pressure that started at 04:19:45 and caused its own latency to rise before gateway was affected.

**Gate:** needs_review  |  confidence: stated 0.45, agreement 1.00, evidence margin 0.00, calibrated 0.43

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders is experiencing a memory leak or memory pressure that started at 04:19:45 and caused its own latency to rise before gateway was affected.
2. database_performance in orders (h2): orders' database queries to postgres became slow around 04:19:50, increasing memory and latency as the service retries or buffers.
3. code_change in orders (h3): a recent code change in orders introduced a memory regression or inefficient query path that began at 04:19:45.

## Evidence
- **e1** (logs, contradicts h1, verifier: SUPPORTS): orders logs show 6x WARN for gc pause 900ms heap_used=437MB first seen at 04:21:55 last 04:23:00, which is after the 04:19:45 start time claimed in h1. _[search_logs c7]_
- **e2** (logs, contradicts h1, verifier: SUPPORTS): orders logs show 42x ERROR and 32x INFO for POST /orders returning 200 with 41ms and 71ms latency from 04:17:00 to 04:23:05, with no elevated latency or OOM events at 04:19:45. _[search_logs c7]_
- **e3** (logs, contradicts h2, verifier: INSUFFICIENT): orders logs contain no slow query logs, connection pool exhaustion messages, or database performance warnings between 04:19:00 and 04:23:00. _[search_logs c7]_
- **e4** (logs, contradicts h3, verifier: SUPPORTS): orders logs show no code change indicators or memory regression evidence at 04:19:45; the only memory-related warnings (gc pause 900ms heap_used=437MB) start at 04:21:55. _[search_logs c7]_
- **e5** (logs, contradicts h1, verifier: IRRELEVANT): payments logs show errors starting at 04:17:00 (metrics exporter push failed, retrying after transient error, cache refresh failed 503) which are earlier than the orders incident window and appear unrelated to orders. _[search_logs c8]_
- **e6** (metrics, supports h1, values not found in raw result: ['19', '45', '227']): scan_anomalies showed orders memory went up at 04:19:45 (normal 227, now 502), orders latency_p95 went up at 04:19:50 (normal 0.081, now 0.179), and gateway latency_p95 went up at 04:22:55 (normal 0.121, now 0.189). _[get_alert c1]_
- **e7** (metrics, supports h1, values not found in raw result: ['227', '502', '502']): query_metrics for orders memory showed normal 227, now 502, max 502, min 221, departed at 04:19:45. _[get_service_graph c2]_
- **e8** (metrics, supports h1, values not found in raw result: ['0.195', '0.066']): query_metrics for orders latency_p95 showed normal 0.081, now 0.179, max 0.195, min 0.066, departed at 04:19:50. _[scan_anomalies c3]_
- **e9** (metrics, supports h1, values not found in raw result: ['0.341', '0.396', '0.410']): query_metrics for orders cpu showed normal 0.341, now 0.396, max 0.410, min 0.267 with no sustained departure, indicating memory rather than CPU was the primary resource issue. _[get_service_graph c4]_
- **e10** (metrics, contradicts h2, verifier: IRRELEVANT): No postgres db_query_p95 or db_pool_in_use metrics were retrieved because the tool only supports querying one service at a time and no call was made to the orders database metrics, so there is no evidence that database slowness drove the anomaly. _[search_logs c5]_
- **e11** (changes, contradicts h3, values not found in raw result: ['19', '45']): The only orders release before 04:19:45 was d-48f at 2026-10-14 03:17:00 (commit c270d104d7), which only added request id to logs in app/logging.py and did not introduce a memory regression or inefficient query path. _[list_deploys c15]_
- **e12** (changes, contradicts h3, verifier: IRRELEVANT): The diff for commit c270d104d7 shows only a +14/-3 change in app/logging.py to add request id to logs, which is insufficient to cause the observed memory or query performance issues. _[get_commit_diff c16]_
- **e13** (logs, contradicts h1, values not found in raw result: ['19']): The only memory-related warning in orders between 04:19:45 and 04:21:55 is a gc pause at 04:21:55 with heap_used=437MB, which occurs at the end of the requested window and does not show prior heap growth or out-of-memory events. _[search_logs c19]_
- **e14** (changes, contradicts h3, values not found in raw result: ['19', '45']): The only orders release in the last 72 hours is d-48f at 2026-10-14 03:17:00, which is before the 04:19:45 incident start time. _[list_deploys c21]_
- **e15** (changes, contradicts h3, verifier: IRRELEVANT): The commit diff for c270d104d7 only changes app/logging.py (+14 -3) to add request id to logs, which is not a code or configuration change that could cause resource exhaustion or memory regression. _[get_commit_diff c22]_
- **e16** (changes, supports h1, verifier: IRRELEVANT): The service graph shows orders is called by gateway and depends on postgres, so a resource exhaustion or database performance issue in orders would directly affect gateway and is consistent with the call path. _[get_service_graph c23]_
- **e17** (metrics, supports h1, usable): orders memory went up at 04:19:45 from normal 227 to 502, which aligns with the claimed start time of 04:19:45 for memory growth in h1 _[scan_anomalies c25]_
- **e18** (metrics, contradicts h2, verifier: SUPPORTS): orders latency_p95 went up at 04:19:50, which is 5 seconds after the memory anomaly at 04:19:45, suggesting memory growth preceded query slowness rather than the reverse _[scan_anomalies c25]_
- **e19** (metrics, supports h3, usable): the memory increase at 04:19:45 and latency increase at 04:19:50 are consistent with a code change introducing a memory regression or inefficient query path beginning at 04:19:45 _[scan_anomalies c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
Hypothesis h1 is the only one with direct metric support for the memory anomaly at 04:19:45, but the first concrete log warning is delayed to 04:21:55 and does not show prior heap growth, so the root cause of the initial memory increase remains unverified. We need more granular memory and heap metrics to close the gap before accepting this as the root cause.

_Cost: 70043 tokens, 54 model calls, 25 tool calls, ₹0.9878, 34.1s_