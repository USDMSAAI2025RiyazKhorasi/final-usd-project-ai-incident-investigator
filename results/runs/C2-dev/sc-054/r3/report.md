# Preliminary investigation report: C2-sc-054-r3

**Root cause:** resource exhaustion in **orders**. orders is experiencing a memory leak or sudden memory growth that started at 18:19:05 UTC, causing high memory and elevated p95 latency by 18:21:00 UTC.

**Gate:** needs_review  |  confidence: stated 0.35, agreement 0.67, evidence margin 0.00, calibrated 0.35

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders is experiencing a memory leak or sudden memory growth that started at 18:19:05 UTC, causing high memory and elevated p95 latency by 18:21:00 UTC.
2. config_change in orders (h4): A configuration change in orders (e.g., cache settings or header handling) at 18:19:05 caused a cache miss ratio above 20% by 18:19:50 and subsequent memory pressure by 18:22:05, rather than a code change or resource exhaustion.
3. database_performance in orders (h2): orders' postgres queries slowed down, causing increased memory pressure and latency as the service holds more data or retries.

## Evidence
- **e1** (logs, supports h1, values not found in raw result: ['21']): orders logs show 'memory pressure: heap at 422MB, pause 854ms' first seen at 18:22:05 and last at 18:23:50, which is after the reported memory rise at 18:19:05 and latency rise at 18:21:00. _[search_logs c6]_
- **e2** (logs, contradicts h1, values not found in raw result: ['out of memory', '51']): No OOM or 'out of memory' log lines were found in orders between 18:15:00 and 18:23:51 UTC, contradicting the claim of a memory leak or sudden memory growth starting at 18:19:05. _[search_logs c6]_
- **e3** (logs, contradicts h2, verifier: SUPPORTS): No slow query or database performance related log lines were found in orders, contradicting the hypothesis that postgres queries slowed down and caused increased memory pressure and latency. _[search_logs c6]_
- **e4** (logs, contradicts h3, verifier: SUPPORTS): The only log at exactly 18:19:05 is a deprecated header warning, not a code change indicator, and no OOM or slow query evidence supports a code change causing memory leak or inefficient query path at that time. _[search_logs c6]_
- **e5** (logs, supports h1, verifier: CONTRADICTS): The service graph shows orders is called by gateway and calls payments, inventory, and notifications, so orders is on the critical call path and could be the root cause of downstream symptoms. _[search_logs c5]_
- **e6** (metrics, supports h1, usable): orders memory departed from normal (up) at 18:19:05 with normal 231 and now 480, max 480, min 227. _[query_metrics c11]_
- **e7** (metrics, supports h1, verifier: SUPPORTS): orders latency_p95 departed from normal (up) at 18:21:00 with normal 0.073 and now 0.170, max 0.181, min 0.066. _[query_metrics c12]_
- **e8** (metrics, contradicts h1, verifier: IRRELEVANT): payments memory showed no sustained departure from normal (normal 207, now 217, max 221, min 199). _[query_metrics c13]_
- **e9** (changes, supports h3, values not found in raw result: ['18', '19']): The only orders release in the last 72 hours was at 2026-10-14 15:15:00 orders release d-ea8 (commit c972058552), which is before the 18:19:05 UTC incident start. _[list_deploys c15]_
- **e10** (changes, supports h3, verifier: IRRELEVANT): Commit c972058552 changed only requirements.txt (+6 -6), a dependency bump that could have introduced a memory leak or query regression. _[get_commit_diff c16]_
- **e11** (changes, contradicts h4, verifier: INSUFFICIENT): No configuration change in orders is present in the recent releases; the only change is a requirements.txt dependency bump at 2026-10-14 15:15:00 UTC. _[list_deploys c15]_
- **e12** (metrics, supports h1, usable): orders memory went up at 18:19:05 UTC (normal 231, now 480), and orders latency_p95 went up at 18:21:00 UTC (normal 0.073, now 0.170). _[scan_anomalies c18]_
- **e13** (metrics, supports h1, verifier: IRRELEVANT): payments memory shows no sustained departure from normal (normal 207, now 217, max 221, min 199). _[query_metrics c19]_
- **e14** (logs, contradicts h1, values not found in raw result: ['18', '19', '05']): The service graph shows orders calls payments, inventory, and notifications and depends on postgres, but no OOM or memory-related log lines were found in orders at WARN level around 18:19:05 UTC. _[get_service_graph c20]_
- **e15** (logs, contradicts h1, verifier: IRRELEVANT): A combined ALL-level search for 'OOM slow query config change memory leak cache miss' in orders returned no log lines. _[search_logs c21]_
- **e16** (logs, contradicts h1, verifier: INSUFFICIENT): A WARN-level search for 'OOM' in orders returned no log lines. _[search_logs c22]_
- **e17** (logs, contradicts h1, verifier: SUPPORTS): The orders log output at 18:19:05 UTC contains only a WARN about a deprecated header X-Client-Id and no memory-related or OOM log lines, with the first memory pressure warning appearing at 18:22:05 UTC. _[search_logs c23]_
- **e18** (logs, contradicts h2, verifier: SUPPORTS): There are no slow query or database performance log lines in the orders output around 18:19:05 UTC; the only database-related information is the static dependency on postgres in the service graph. _[search_logs c23]_
- **e19** (logs, contradicts h3, verifier: INSUFFICIENT): The orders log output at 18:19:05 UTC shows no code change or memory leak indicators, only a deprecated header warning and later cache miss and memory pressure warnings at 18:19:50 and 18:22:05. _[search_logs c23]_
- **e20** (logs, supports h4, usable): The orders log output shows a WARN at 18:19:05 for deprecated header X-Client-Id and a WARN at 18:19:50 for cache miss ratio above 20%, which aligns with the config_change hypothesis timing and cache miss description. _[search_logs c23]_
- **e21** (logs, contradicts h1, values not found in raw result: ['18', '19', '05']): The service graph shows orders depends on postgres and is called by gateway, but there is no evidence in the logs that orders is the root cause of a resource exhaustion event at 18:19:05 UTC. _[get_service_graph c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The memory metric departure at 18:19:05 is supported, but the first memory pressure log appears at 18:22:05 and no OOM or memory-related logs exist at the incident start, so the root cause of the initial memory growth remains unverified. We need pre-18:19:05 log and change evidence to confirm whether this is resource exhaustion or a config-driven cache miss event.

_Cost: 77106 tokens, 56 model calls, 25 tool calls, ₹1.0833, 34.5s_