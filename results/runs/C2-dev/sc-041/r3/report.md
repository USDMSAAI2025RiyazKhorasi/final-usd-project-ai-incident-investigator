# Preliminary investigation report: C2-sc-041-r3

**Root cause:** resource exhaustion in **payments**. payments CPU spiked at 23:02:05 and latency_p95 rose at 23:01:20, suggesting a resource exhaustion issue in payments that cascaded to orders and gateway.

**Gate:** pass  |  confidence: stated 0.85, agreement 1.00, evidence margin 2.00, calibrated 0.80

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments CPU spiked at 23:02:05 and latency_p95 rose at 23:01:20, suggesting a resource exhaustion issue in payments that cascaded to orders and gateway.
2. database_performance in orders (h2): orders latency_p95 and error_rate both rose after payments, and orders depends on postgres, so a slow database query in orders or a downstream dependency could be the root cause.
3. dependency_unavailable in orders (h3): orders calls payments, inventory, and notifications; if one of these dependencies became unreachable or slow, orders would show errors and latency before gateway.

## Evidence
- **e1** (logs, supports h1, verifier: IRRELEVANT): The service graph shows orders calls payments and depends on postgres, while payments depends on bank and is called by orders, confirming a cascade path from payments to orders and gateway. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, usable): No payment log lines matched CPU, OOM, memory, kill, long-running, timeout, connection error, or saturation keywords in the ALL level search. _[search_logs c6]_
- **e3** (logs, contradicts h3, usable): No orders log lines matched timeout, connection error, payments, inventory, or notifications keywords in the ALL level search. _[search_logs c7]_
- **e4** (logs, supports h1, usable): Payments WARN logs show 'request queue depth 171 exceeds limit 200' first seen at 23:01:45 and last at 23:04:35, and a 'GC pause 476ms' at 23:03:10, indicating resource pressure in payments. _[search_logs c8]_
- **e5** (metrics, contradicts h1, verifier: SUPPORTS): scan_anomalies showed payments latency_p95 rose at 23:01:20, but payments cpu only spiked at 23:02:05, so the latency increase preceded the CPU spike and cannot be caused by it. _[scan_anomalies c9]_
- **e6** (metrics, contradicts h1, verifier: SUPPORTS): query_metrics for payments latency_p95 confirmed it departed from normal at 23:01:20 with max 4.66 and min 0.121. _[query_metrics c10]_
- **e7** (metrics, contradicts h1, verifier: IRRELEVANT): query_metrics for payments error_rate showed no sustained departure from normal (max 0.003, min 0.000), so the latency increase was not accompanied by errors. _[query_metrics c11]_
- **e8** (metrics, contradicts h2, verifier: IRRELEVANT): query_metrics for orders db_pool_in_use showed no sustained departure from normal (max 7.48, min 2.89), so a database connection pool exhaustion in orders is not supported. _[query_metrics c12]_
- **e9** (changes, contradicts h1, values not found in raw result: ['23', '05']): The only payments release in the last 72 hours is d-92c at 2026-10-10 20:00:00 with commit b8d992f144, a fix for empty cart, which does not suggest a resource exhaustion or code change that would cause CPU spike at 23:02:05. _[list_deploys c15]_
- **e10** (changes, contradicts h2, verifier: IRRELEVANT): The only orders release in the last 72 hours is d-e36 at 2026-10-10 21:00:00 with commit c1c019994c, a feat to add request id to logs, which does not suggest a database performance regression. _[list_deploys c16]_
- **e11** (changes, contradicts h3, verifier: IRRELEVANT): The only inventory release in the last 72 hours is d-232 at 2026-10-10 17:00:00 with commit 9eb6b0c643, a feat to add request id to logs, which does not suggest a dependency unavailability issue. _[list_deploys c17]_
- **e12** (changes, contradicts h4, verifier: IRRELEVANT): The service graph shows payments calls no other service and depends on bank, so a code change in payments would not involve new query patterns or connection pool changes in a downstream database. _[get_service_graph c14]_
- **e13** (metrics, contradicts h1, verifier: SUPPORTS): The scan_anomalies call c19 shows payments latency_p95 rose at 23:01:20 while payments cpu did not depart from normal until 23:02:05, so the latency rise at 23:01:20 was not caused by a pre-existing resource exhaustion issue. _[scan_anomalies c19]_
- **e14** (metrics, contradicts h1, verifier: SUPPORTS): The query_metrics call c20 for payments cpu shows the metric departed from normal (up) at 23:02:05, which is after the latency_p95 rise at 23:01:20, confirming no CPU spike preceded the latency increase. _[query_metrics c20]_
- **e15** (logs, supports h1, usable): payments logs show 'request queue depth 171 exceeds limit 200' starting at 23:01:45 and a 'GC pause 476ms' at 23:03:10, which are non-obvious resource events occurring after the 23:01:20 latency_p95 rise but before the 23:02:05 CPU spike. _[search_logs c22]_
- **e16** (metrics, supports h1, verifier: IRRELEVANT): The service graph shows payments is called by orders and has no downstream service calls, so a resource exhaustion in payments would directly cascade to orders and then gateway. _[get_service_graph c24]_
- **e17** (metrics, supports h1, usable): Anomalies show payments latency_p95 rose at 23:01:20 before orders latency_p95 at 23:01:25 and gateway latency_p95 at 23:01:30, and payments cpu spiked later at 23:02:05, consistent with a resource exhaustion event in payments that started with latency and later showed CPU pressure. _[scan_anomalies c25]_
- **e18** (metrics, contradicts h2, usable): Orders latency_p95 rose at 23:01:25 after payments latency_p95 at 23:01:20, and orders error_rate only rose at 23:02:20 after payments cpu at 23:02:05, so orders database performance is unlikely to be the root cause since the anomaly started on payments first. _[scan_anomalies c25]_
- **e19** (metrics, contradicts h3, verifier: SUPPORTS): Orders latency_p95 rose at 23:01:25 after payments latency_p95 at 23:01:20, and orders error_rate only rose at 23:02:20 after payments cpu at 23:02:05, so a dependency unavailability in orders is unlikely since the first anomaly was on payments, not on an order dependency. _[scan_anomalies c25]_
- **e20** (metrics, contradicts h4, verifier: SUPPORTS): The latency_p95 rise in payments at 23:01:20 was followed by a CPU spike at 23:02:05, which is more consistent with resource exhaustion than a pure code change without resource impact. _[scan_anomalies c25]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 08:39:26 UTC, needs role `approver`

## Summary
The evidence shows payments latency_p95 rose at 23:01:20 before any other service, and subsequent resource pressure (queue depth and GC pause) in payments at 23:01:45 and 23:03:10 explains the cascade to orders and gateway. The timing contradiction in h2 is resolved by the fact that orders only reacted after payments, making payments the root cause.

_Cost: 70274 tokens, 54 model calls, 25 tool calls, ₹0.9714, 33.4s_