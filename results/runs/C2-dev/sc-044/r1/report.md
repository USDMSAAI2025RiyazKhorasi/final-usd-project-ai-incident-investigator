# Preliminary investigation report: C2-sc-044-r1

**Root cause:** resource exhaustion in **inventory**. Inventory CPU spiked at 20:10:55, possibly exhausting a resource and causing downstream pressure on orders and payments.

**Gate:** needs_review  |  confidence: stated 0.35, agreement 1.00, evidence margin 3.00, calibrated 0.69

## Hypotheses (ranked)
1. resource_exhaustion in inventory (h2): Inventory CPU spiked at 20:10:55, possibly exhausting a resource and causing downstream pressure on orders and payments.
2. resource_exhaustion in payments (h4): payments experienced CPU starvation (worker heartbeat delayed 745ms) from 20:12:45 to 20:14:25, while bank calls remained successful with normal latency, suggesting the service itself ran out of CPU rather than the bank dependency being unavailable.
3. dependency_unavailable in payments (h1): The bank dependency became unavailable or slow, causing payments latency to spike and orders to fail with high error rates.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['40', '200', '126']): payments logs show 40x POST /charge 200 126ms and 39x POST /refund 200 154ms with no bank connection errors or timeouts, and only 5x worker heartbeat delayed 745ms (CPU starved) starting at 20:12:45. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: INSUFFICIENT): No WARN+ log lines for payments matching 'bank connection timeout error latency'. _[search_logs c5]_
- **e3** (logs, supports h2, values not found in raw result: ['7', '80', '20']): inventory logs show 7x background job compaction running; CPU above 80% from 20:11:00 to 20:14:10, and 2x deprecated header warnings, but no explicit resource exhaustion like memory or DB connection pool exhaustion. _[search_logs c6]_
- **e4** (logs, contradicts h2, usable): inventory logs do not show CPU spike at 20:10:55 as claimed in h2; the CPU above 80% warnings start at 20:11:00, and the 20:10:55 timestamp is not present in the data. _[search_logs c7]_
- **e5** (logs, contradicts h3, verifier: IRRELEVANT): orders logs were not retrieved, but the service graph shows orders calls payments and inventory; since payments and inventory show their own issues (CPU starved in payments, CPU above 80% in inventory), orders errors would be downstream symptoms rather than root cause. _[search_logs c8]_
- **e6** (metrics, contradicts h1, verifier: SUPPORTS): At 20:11:05 payments latency_p95 went up to 1.72 while the bank dependency was not reported as down in the anomaly scan, and at 20:13:30 payments cpu went up to 0.781, which is later than the latency spike and suggests internal resource pressure rather than bank unavailability. _[scan_anomalies c10]_
- **e7** (metrics, contradicts h1, values not found in raw result: ['0.781']): payments latency_p95 departed at 20:11:05 with a max of 1.74 and min of 0.136, but no bank dependency_up anomaly was listed in the scan, and the later payments cpu spike at 20:13:30 to 0.781 supports internal resource exhaustion over external dependency failure. _[query_metrics c11]_
- **e8** (metrics, contradicts h2, values not found in raw result: ['0.811', '0.879']): inventory cpu went up at 20:10:55 to 0.811 with a max of 0.879, but payments latency_p95 already went up at 20:11:05 before the later payments cpu spike at 20:13:30, so the inventory CPU rise does not directly explain the initial payments latency spike. _[query_metrics c12]_
- **e9** (metrics, contradicts h2, verifier: SUPPORTS): inventory cpu departed at 20:10:55 to 0.811, but orders error_rate did not depart until 20:14:20, and the initial payments latency spike at 20:11:05 occurred well before any orders error_rate increase, making inventory CPU exhaustion an unlikely root cause for the early payments latency spike. _[query_metrics c13]_
- **e10** (metrics, contradicts h3, verifier: SUPPORTS): orders latency_p95 went up at 20:11:10, but this is after payments latency_p95 at 20:11:05 and after inventory cpu at 20:10:55, and orders error_rate only went up at 20:14:20, so orders is a downstream symptom rather than the root cause of the initial payments latency spike. _[scan_anomalies c10]_
- **e11** (metrics, supports h4, values not found in raw result: ['745', '12', '45']): payments cpu went up at 20:13:30 to 0.781 with a max of 0.781, and the hypothesis notes a worker heartbeat delay of 745ms from 20:12:45 to 20:14:25, which aligns with the later CPU departure and indicates internal resource exhaustion in payments rather than bank dependency failure. _[scan_anomalies c10]_
- **e12** (changes, contradicts h1, verifier: IRRELEVANT): The only payments release in the last 72 hours is d-327 at 2026-10-11 15:08:00, which is a refactor of the settings loader and is not a bank client configuration or retry logic change. _[list_deploys c15]_
- **e13** (changes, contradicts h1, verifier: IRRELEVANT): The diff for commit 9aaa2bdf72 only touches app/settings.py with a +22/-18 change described as 'refactor: tidy settings loader', with no bank client or retry logic modifications visible in the file list. _[get_commit_diff c16]_
- **e14** (changes, contradicts h3, verifier: IRRELEVANT): The service graph shows orders calls payments and inventory, so orders errors are a downstream symptom of payments or inventory failures, not an independent root cause in orders. _[get_service_graph c14]_
- **e15** (metrics, supports h2, usable): inventory cpu went up at 20:10:55 (normal 0.335, now 0.811), confirming the CPU departure occurred at 20:10:55, not at 20:11:00. _[scan_anomalies c19]_
- **e16** (metrics, supports h2, usable): payments latency_p95 went up at 20:11:05 (normal 0.162, now 1.72), which is after the inventory CPU spike at 20:10:55, consistent with downstream pressure from inventory. _[scan_anomalies c19]_
- **e17** (metrics, contradicts h4, values not found in raw result: ['12', '45']): payments latency_p95 went up at 20:11:05, not at 20:12:45 as h4 claims, and no payments cpu departure is recorded before 20:11:05 in the anomaly scan. _[scan_anomalies c19]_
- **e18** (metrics, supports h2, usable): inventory cpu (cores) max 0.879, min 0.264, departed from normal (up) at 20:10:55. _[query_metrics c20]_
- **e19** (metrics, contradicts h1, verifier: SUPPORTS): At 20:11:05 payments latency_p95 went up to 1.72 (normal 0.162), but scan_anomalies shows no payments cpu departure at that time, only at 20:13:30. _[scan_anomalies c22]_
- **e20** (metrics, contradicts h4, verifier: SUPPORTS): query_metrics for payments cpu shows normal 0.335, now 0.781, max 0.781, min 0.262, and departed from normal (up) at 20:13:30, with no earlier spike around 20:11:05. _[query_metrics c23]_
- **e21** (metrics, supports h2, usable): At 20:10:55 inventory cpu went up to 0.811 (normal 0.335), and at 20:11:05 payments latency_p95 went up to 1.72 (normal 0.162), followed by orders latency_p95 at 20:11:10 to 1.43 (normal 0.074). _[scan_anomalies c25]_
- **e22** (metrics, supports h2, values not found in raw result: ['20', '10', '55']): The service graph shows orders calls both payments and inventory, so a resource exhaustion event in inventory at 20:10:55 could propagate downstream to orders and payments. _[get_service_graph c24]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
Hypothesis h2 is the only one with temporal support linking an upstream anomaly to the initial payments latency spike, but the inventory CPU spike lacks a confirmed resource exhaustion mechanism and the log timestamp contradiction in e4 must be resolved with additional metrics and logs.

_Cost: 70165 tokens, 51 model calls, 25 tool calls, ₹0.9757, 29.8s_