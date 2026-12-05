# Preliminary investigation report: C2-sc-045-r2

**Root cause:** code change in **payments**. The payments service experienced a latency and CPU spike starting at 03:54:15 without any dependency_up or dependency_latency degradation, suggesting an internal code or configuration issue rather than an external bank dependency failure.

**Gate:** needs_review  |  confidence: stated 0.85, agreement 1.00, evidence margin 0.00, calibrated 0.58

## Hypotheses (ranked)
1. code_change in payments (h4): The payments service experienced a latency and CPU spike starting at 03:54:15 without any dependency_up or dependency_latency degradation, suggesting an internal code or configuration issue rather than an external bank dependency failure.
2. dependency_unavailable in payments (h1): The bank dependency became unreachable or slow, causing payments p95 latency to spike and CPU to rise as retries or backoff logic consumed resources.
3. resource_exhaustion in payments (h2): Payments experienced a resource exhaustion (memory or connections) triggered by the bank dependency failure, leading to high latency and elevated CPU.

## Evidence
- **e1** (logs, contradicts h1, usable): payments logs from 03:54:00 to 03:56:30 contained only 23x INFO POST /refund 200 137ms, 21x INFO POST /charge 200 107ms, and 4x WARN worker heartbeat delayed 785ms (CPU starved), with no bank API errors, timeouts, connection pool exhaustion, retry storms, or credential/network rejections. _[search_logs c6]_
- **e2** (logs, contradicts h2, verifier: SUPPORTS): payments logs showed no resource exhaustion indicators such as connection pool exhaustion or retry storms; the only anomaly was 4x WARN worker heartbeat delayed 785ms (CPU starved) starting at 03:55:20, which is insufficient to support a resource_exhaustion root cause triggered by a bank failure. _[search_logs c6]_
- **e3** (logs, supports h3, verifier: SUPPORTS): orders logs showed 4x ERROR first 03:56:00 last 03:56:35: upstream timeout calling payments after 5000ms, confirming orders is a downstream symptom of payments degradation. _[search_logs c7]_
- **e4** (logs, contradicts h1, verifier: IRRELEVANT): runbook cpu-saturation#8 describes CPU saturation with delayed worker heartbeats as a symptom, and service-payments#56 notes the service charges cards through the external bank API, but the runbook does not indicate the bank is currently unreachable. _[search_runbooks c8]_
- **e5** (metrics, supports h1, usable): At 03:54:15 payments latency_p95 spiked to 1.97 (normal 0.162), and at 03:54:35 payments cpu rose to 0.990 (normal 0.295), indicating a dependency issue likely preceded resource consumption. _[scan_anomalies c9]_
- **e6** (metrics, contradicts h2, verifier: SUPPORTS): payments cpu departed at 03:54:35, which is 20 seconds after latency_p95 departed at 03:54:15, so resource exhaustion did not precede the latency increase. _[query_metrics c11]_
- **e7** (metrics, contradicts h2, verifier: INSUFFICIENT): payments memory remained near normal (max 171 vs normal 164, no sustained departure), so memory exhaustion is not supported. _[query_metrics c12]_
- **e8** (metrics, contradicts h2, verifier: INSUFFICIENT): payments db_pool_in_use stayed near normal (max 4.90 vs normal 3.54, no sustained departure), so database connection exhaustion is not supported. _[query_metrics c13]_
- **e9** (metrics, contradicts h3, values not found in raw result: ['03', '54', '55']): The service graph shows orders calls payments, so orders latency and error increases at 03:54:55 and 03:56:00 are downstream symptoms of the earlier payments degradation, not the root cause. _[get_service_graph c10]_
- **e10** (changes, contradicts h1, values not found in raw result: ['72', '8', '11']): The only payments release in the last 72 hours (d-8cd at 2026-10-11 21:53:00) only changed app/handlers/cart.py to handle empty cart, with no bank call pattern, timeout, or connection behavior changes. _[get_alert c1]_
- **e11** (changes, contradicts h1, values not found in raw result: ['72', '2026', '10']): The only orders release in the last 72 hours (d-ac6 at 2026-10-11 22:53:00) was a dependency bump with no code changes to bank call patterns or timeouts. _[get_service_graph c2]_
- **e12** (changes, contradicts h3, verifier: SUPPORTS): The service graph shows orders calls payments, and payments depends on bank; there are no code or config changes in either service that would explain a new bank call pattern or timeout before 03:53:00. _[scan_anomalies c3]_
- **e13** (metrics, contradicts h1, verifier: SUPPORTS): At 03:54:15 payments latency_p95 rose to 1.97 (normal 0.162), and at 03:54:35 payments cpu rose to 0.990 (normal 0.295), with no prior anomaly in the 03:53:00–03:55:00 window before these timestamps. _[scan_anomalies c19]_
- **e14** (metrics, contradicts h1, usable): payments dependency_up remained 1.00 with no sustained departure from normal, indicating the bank dependency was not marked as unavailable before or during the incident window. _[query_metrics c20]_
- **e15** (metrics, contradicts h1, values not found in raw result: ['1.00', '1.00', '1.00']): The anomaly scan shows payments latency_p95 spiked at 03:54:15 and payments cpu at 03:54:35, which is after the requested window of 03:53:00 to 03:55:00, and the payments dependency_up metric (c23) shows no sustained departure from normal (max 1.00, min 1.00, normal 1.00, now 1.00). _[scan_anomalies c22]_
- **e16** (metrics, contradicts h1, values not found in raw result: ['1.00']): The anomaly scan shows no payments dependency_latency metric departure was reported, and the payments dependency_up remained at 1.00 throughout, contradicting the claim that the bank dependency became slow or unreachable before the latency spike. _[scan_anomalies c22]_
- **e17** (metrics, contradicts h1, verifier: SUPPORTS): The earliest anomaly at 03:54:15 is payments latency_p95 going up to 1.97 (normal 0.162), with no prior dependency_up or dependency_latency departure shown in the scan, meaning the bank API was not reported as slow before the payments latency spike. _[scan_anomalies c25]_
- **e18** (metrics, supports h2, usable): payments cpu went up at 03:54:35 to 0.990 (normal 0.295), which is after the latency spike at 03:54:15, consistent with resource exhaustion following an initial issue rather than preceding it. _[scan_anomalies c25]_
- **e19** (metrics, supports h3, usable): orders latency_p95 went up at 03:54:55 to 2.02 (normal 0.106), which is after payments latency and CPU anomalies, confirming orders is a downstream symptom on the call path from gateway through orders to payments. _[scan_anomalies c25]_
- **e20** (metrics, supports h4, usable): payments latency_p95 spiked at 03:54:15 to 1.97 with no prior dependency_up or dependency_latency degradation in the anomaly scan, and the next anomaly in payments is cpu at 03:54:35, supporting an internal code or configuration issue rather than an external dependency failure. _[scan_anomalies c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The latency spike at 03:54:15 preceded any CPU or dependency degradation, and no bank API errors or dependency unavailability were observed, indicating an internal code or configuration issue in payments rather than an external dependency failure.

_Cost: 73387 tokens, 53 model calls, 25 tool calls, ₹1.0251, 33.7s_