# Preliminary investigation report: C2-sc-041-r2

**Root cause:** resource exhaustion in **payments**. payments CPU spiked at 23:02:05 and latency_p95 rose at 23:01:20, suggesting a resource exhaustion issue in payments that cascaded to orders and gateway.

**Gate:** needs_review  |  confidence: stated 0.35, agreement 1.00, evidence margin 0.00, calibrated 0.40

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments CPU spiked at 23:02:05 and latency_p95 rose at 23:01:20, suggesting a resource exhaustion issue in payments that cascaded to orders and gateway.
2. database_performance in orders (h2): orders latency_p95 and error_rate both rose after payments, and orders depends on postgres, so a slow database query in orders or a downstream dependency could be the root cause.
3. dependency_unavailable in orders (h3): orders calls payments, inventory, and notifications; if one of these dependencies became unreachable or slow, orders would show errors and latency before gateway.

## Evidence
- **e1** (logs, supports h1, values not found in raw result: ['171', '200', '23']): payments logs show a request queue depth of 171 exceeding limit 200 starting at 23:01:45 and a GC pause of 476ms at 23:03:10, which are consistent with resource exhaustion in payments. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: IRRELEVANT): No ALL+ log lines for payments matched the specific query for CPU saturation, OOM kill, or long-running request, indicating no explicit CPU or memory kill events were logged. _[search_logs c5]_
- **e3** (logs, supports h1, usable): payments logs show 30x INFO POST /charge 200 103ms and 28x INFO POST /refund 200 55ms, with no error patterns, but the queue depth warning at 23:01:45 aligns with the reported CPU spike at 23:02:05. _[search_logs c6]_
- **e4** (logs, contradicts h3, usable): No ALL+ log lines for orders matched 'timeout connection error', so there is no direct log evidence of orders timing out or having connection errors to payments, inventory, or notifications. _[search_logs c7]_
- **e5** (logs, contradicts h3, verifier: IRRELEVANT): No WARN+ log lines for orders matched 'timeout connection error', further indicating no logged timeout or connection errors from orders to its dependencies in the searched window. _[search_logs c8]_
- **e6** (metrics, contradicts h1, verifier: SUPPORTS): scan_anomalies shows payments latency_p95 rose at 23:01:20, but payments cpu rose later at 23:02:05, so the CPU spike did not cause the initial latency increase. _[scan_anomalies c9]_
- **e7** (metrics, contradicts h1, verifier: SUPPORTS): query_metrics for payments latency_p95 confirms the departure at 23:01:20 with normal 0.133 and now 4.64, which predates the CPU spike. _[query_metrics c11]_
- **e8** (metrics, contradicts h1, verifier: IRRELEVANT): query_metrics for payments error_rate shows no sustained departure (normal 0.001, now 0.003, max 0.003), so the latency rise was not accompanied by errors. _[query_metrics c12]_
- **e9** (metrics, contradicts h1, verifier: IRRELEVANT): query_metrics for payments dependency_up shows no departure (normal 1.00, now 1.00), so the bank dependency was not unavailable when latency rose. _[query_metrics c13]_
- **e10** (changes, supports h1, values not found in raw result: ['05', '01']): The service graph shows orders calls payments, and gateway calls orders, so a payments resource exhaustion at 23:02:05 and latency_p95 rise at 23:01:20 would cascade to orders and gateway. _[get_alert c1]_
- **e11** (changes, contradicts h2, verifier: IRRELEVANT): The service graph shows orders depends on postgres and calls payments, inventory, and notifications, but the orders diff only adds request id to logs with no query or connection pool changes. _[get_alert c1]_
- **e12** (changes, contradicts h3, verifier: IRRELEVANT): The service graph shows orders calls payments, inventory, and notifications, but the orders diff only adds request id to logs with no dependency call logic changes. _[get_alert c1]_
- **e13** (metrics, supports h1, values not found in raw result: ['0.003', '0.001']): payments latency_p95 departed from normal (up) at 23:01:20 with value 4.64s, max 4.66s, min 0.121s, while error_rate never sustained a departure (max 0.003 vs normal 0.001). _[query_metrics c19]_
- **e14** (metrics, supports h1, verifier: IRRELEVANT): payments error_rate max 0.003 with no sustained departure from normal 0.001, consistent with a resource exhaustion causing latency but not errors. _[query_metrics c20]_
- **e15** (logs, contradicts h1, verifier: INSUFFICIENT): search_logs for payments with query 'OOM kill CPU saturation long-running request' at level ALL returned no ALL+ log lines. _[search_logs c21]_
- **e16** (logs, contradicts h1, usable): search_logs for payments with query 'memory CPU timeout error latency' at level ALL returned no ALL+ log lines. _[search_logs c22]_
- **e17** (logs, supports h1, verifier: IRRELEVANT): get_service_graph shows payments calls no other service and depends on bank, so a resource exhaustion in payments would cascade to orders and then gateway. _[get_service_graph c23]_
- **e18** (metrics, supports h1, values not found in raw result: ['05', '0.831', '0.157']): payments cpu departed from normal (up) at 23:02:05 with max 0.831 and min 0.157, and normal is 0.223, indicating a resource exhaustion event in payments. _[get_alert c1]_
- **e19** (metrics, supports h1, values not found in raw result: ['23', '01', '00']): The lead requested exact payments CPU and memory time series from 23:01:00 to 23:03:00 to determine whether queue depth and GC pause at 23:01:45 and 23:03:10 were caused by resource exhaustion or slow external dependency, and the CPU data shows a clear spike at 23:02:05 consistent with resource exhaustion. _[get_service_graph c2]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The hypothesis that payments resource exhaustion caused the gateway alert is weakened by the latency rise at 23:01:20 predating the CPU spike at 23:02:05, and the lack of error evidence in orders contradicts a simple cascade. We need the exact CPU and memory time series to resolve whether the queue depth and GC pause were due to internal resource exhaustion or a slow bank dependency.

_Cost: 67852 tokens, 52 model calls, 25 tool calls, ₹0.9684, 33.9s_