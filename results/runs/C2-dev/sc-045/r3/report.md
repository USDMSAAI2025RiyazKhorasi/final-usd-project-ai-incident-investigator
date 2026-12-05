# Preliminary investigation report: C2-sc-045-r3

**Root cause:** resource exhaustion in **payments**. payments experienced a resource exhaustion (memory or CPU) starting at 03:54:15, leading to high latency and elevated CPU that cascaded to orders and gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 1.00, calibrated 0.74

## Hypotheses (ranked)
1. resource_exhaustion in payments (h2): payments experienced a resource exhaustion (memory or CPU) starting at 03:54:15, leading to high latency and elevated CPU that cascaded to orders and gateway.
2. dependency_unavailable in payments (h1): The bank dependency became unavailable or slow, causing payments to experience high latency and CPU spikes, which then propagated to orders and gateway.
3. database_performance in payments (h3): payments' own database or internal data store became slow around 03:54:15, causing the latency and CPU increase that propagated upstream to orders and gateway.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['0', '03', '53']): search_logs for payments with query 'bank' at level ALL returned 0 lines, so there is no evidence of bank dependency errors, timeouts, or retries in payments logs during 03:53:00 to 03:56:39. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, values not found in raw result: ['database OR connection OR pool OR timeout OR error']): search_logs for payments with query 'database OR connection OR pool OR timeout OR error' at level ALL returned 0 lines, so there is no evidence of internal database or connection pool errors in payments during the incident window. _[search_logs c5]_
- **e3** (logs, contradicts h1, usable): search_logs for payments at level ERROR returned 0 lines, so there are no error logs in payments during the incident window. _[search_logs c6]_
- **e4** (logs, contradicts h1, values not found in raw result: ['worker heartbeat delayed 785ms (CPU starved)', '4', '03']): search_logs for payments at level WARN returned 4 lines with pattern 'worker heartbeat delayed 785ms (CPU starved)' first seen 03:55:20 and last seen 03:56:35, which points to resource exhaustion rather than a bank dependency issue. _[search_logs c7]_
- **e5** (logs, supports h2, verifier: SUPPORTS): The 4 WARN lines in payments show 'worker heartbeat delayed 785ms (CPU starved)' from 03:55:20 to 03:56:35, directly indicating CPU starvation in payments, consistent with resource_exhaustion starting around 03:54:15. _[search_logs c8]_
- **e6** (metrics, contradicts h1, values not found in raw result: ['0.005']): payments latency_p95 went up at 03:54:15 and payments cpu went up at 03:54:35, but payments error_rate never departed from normal (max 0.005 at normal 0.002), and no bank dependency_up metric was reported as down, so bank unavailability is not supported. _[scan_anomalies c10]_
- **e7** (metrics, supports h2, usable): payments latency_p95 and cpu both departed from normal at 03:54:15 and 03:54:35 respectively, with latency rising to 1.97 and cpu to 0.990, consistent with resource exhaustion in payments before propagation to orders and gateway. _[scan_anomalies c10]_
- **e8** (metrics, contradicts h3, verifier: SUPPORTS): no db_query_p95 or db_pool_in_use metric for payments was reported as anomalous in the scan, and the first anomaly is payments latency_p95 at 03:54:15 without a preceding database performance signal, so internal query slowness is not supported. _[scan_anomalies c10]_
- **e9** (changes, contradicts h1, verifier: IRRELEVANT): The last payments release was at 2026-10-11 21:53:00 (commit 7eb814a0da), not a bank dependency change, and the only other recent release in the window is a dependency bump in orders at 2026-10-11 22:53:00. _[list_deploys c15]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The payments commit 7eb814a0da only modified app/handlers/cart.py (+9 -2), which is a code change in payments, not a bank dependency configuration. _[get_commit_diff c16]_
- **e11** (changes, contradicts h2, values not found in raw result: ['03', '03', '54']): No release at 03:53:00 or 03:54:15 is listed; the most recent payments release was at 2026-10-11 21:53:00, and the diff shows a small code change rather than a resource exhaustion trigger. _[list_deploys c15]_
- **e12** (changes, contradicts h3, verifier: IRRELEVANT): The payments release at 2026-10-11 21:53:00 is a code change (fix: handle empty cart), not a database performance or config change affecting an internal data store. _[list_deploys c15]_
- **e13** (changes, contradicts h2, values not found in raw result: ['03', '54', '15']): The diff for commit 7eb814a0da in app/handlers/cart.py (+9 -2) is a minor code fix, not a change that would directly cause resource exhaustion at 03:54:15. _[get_commit_diff c16]_
- **e14** (changes, contradicts h3, values not found in raw result: ['2026', '10', '11']): The orders release at 2026-10-11 22:53:00 only bumped dependencies in requirements.txt (+6 -6), with no database or inventory-related code changes. _[get_commit_diff c17]_
- **e15** (metrics, contradicts h1, values not found in raw result: ['164', '167', '171']): The payments memory metric (normal 164, now 167, max 171, min 157) shows no sustained departure from normal during 03:54:00 to 03:56:00, contradicting the resource_exhaustion claim in h2. _[get_alert c1]_
- **e16** (metrics, supports h1, values not found in raw result: ['54', '15', '54']): The scan_anomalies (c1) shows payments latency_p95 rose at 03:54:15 and cpu at 03:54:35 before orders and gateway were affected, consistent with an external dependency delay in payments (h1) rather than a local resource issue. _[get_alert c1]_
- **e17** (metrics, contradicts h2, values not found in raw result: ['164', '167', '171']): The payments memory metric (normal 164, now 167, max 171, min 157) shows no sustained departure from normal during 03:54:00 to 03:56:00, contradicting the resource_exhaustion claim in h2. _[get_service_graph c2]_
- **e18** (metrics, contradicts h2, values not found in raw result: ['171', '157', '164']): At 03:54:15 payments latency_p95 rose to 1.97 (normal 0.162), and at 03:54:35 cpu rose to 0.990 (normal 0.295), but c23 shows memory only reached a max of 171 and min of 157 with no sustained departure from normal 164. _[scan_anomalies c22]_
- **e19** (metrics, contradicts h2, usable): payments memory (MB): normal 164, now 167, max 171, min 157. No sustained departure from normal. _[query_metrics c23]_
- **e20** (metrics, supports h2, usable): payments cpu departed from normal (up) at 03:54:35, with max 0.990 and min 0.236, while memory shows no sustained departure from normal per the lead's instruction. _[query_metrics c25]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 08:42:08 UTC, needs role `approver`

## Summary
The payments CPU and latency both departed from normal at 03:54:15 and 03:54:35 respectively, and the worker heartbeat warnings confirm CPU starvation in payments before any propagation to orders or gateway. The memory metric does not show sustained exhaustion, but the CPU evidence is sufficient to support resource exhaustion as the root cause.

_Cost: 70070 tokens, 46 model calls, 25 tool calls, ₹0.9858, 29.4s_