# Preliminary investigation report: C2-sc-042-r2

**Root cause:** resource exhaustion in **orders**. orders is experiencing resource exhaustion (likely database connection or CPU pressure from postgres) that is causing its downstream calls to payments, inventory, and notifications to slow and fail, which in turn causes gateway to return 5xx errors.

**Gate:** needs_review  |  confidence: stated 0.15, agreement 0.33, evidence margin 0.00, calibrated 0.25

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): orders is experiencing resource exhaustion (likely database connection or CPU pressure from postgres) that is causing its downstream calls to payments, inventory, and notifications to slow and fail, which in turn causes gateway to return 5xx errors.
2. database_performance in orders (h2): orders' postgres database queries became slow or saturated, leading to the observed latency and error rate spikes in orders and the downstream services it calls.
3. dependency_unavailable in orders (h3): orders cannot reach one of its dependencies (postgres, or a downstream service like payments/inventory/notifications) due to a network or availability issue, causing cascading timeouts and 5xx errors up to gateway.

## Evidence
- **e1** (logs, supports h1, verifier: SUPPORTS): orders logs show 12x ERROR from 06:16:55 to 06:18:35 for payments: upstream timeout (5s), indicating orders is timing out on its downstream call to payments. _[search_logs c7]_
- **e2** (logs, supports h2, verifier: SUPPORTS): The same 12x ERROR from 06:16:55 to 06:18:35 for payments: upstream timeout (5s) in orders is consistent with orders' own database queries being slow or saturated, causing it to time out on downstream calls. _[search_logs c7]_
- **e3** (logs, supports h3, verifier: SUPPORTS): The 12x ERROR for payments: upstream timeout (5s) from 06:16:55 to 06:18:35 in orders supports the idea that orders cannot reach one of its dependencies (payments) due to a network or availability issue, causing cascading timeouts. _[search_logs c7]_
- **e4** (metrics, contradicts h1, verifier: SUPPORTS): At 06:15:15 gateway latency_p95 went up to 3.70 and payments latency_p95 went up to 4.66, which is before orders latency_p95 went up at 06:15:20, contradicting the claim that orders resource exhaustion caused downstream slowness. _[scan_anomalies c10]_
- **e5** (metrics, contradicts h1, verifier: INSUFFICIENT): orders cpu max was 0.336 with normal 0.301 and now 0.282, showing no sustained departure from normal, contradicting the resource_exhaustion hypothesis. _[query_metrics c12]_
- **e6** (metrics, contradicts h1, verifier: INSUFFICIENT): orders memory max was 206 with normal 196 and now 192, showing no sustained departure from normal, contradicting the resource_exhaustion hypothesis. _[query_metrics c13]_
- **e7** (changes, contradicts h1, verifier: SUPPORTS): The service graph shows orders depends on postgres and calls payments, inventory, and notifications, but no resource exhaustion symptoms like memory or CPU pressure are mentioned in the graph data. _[get_service_graph c14]_
- **e8** (changes, contradicts h1, verifier: IRRELEVANT): The only orders release in the last 72 hours is a dependency bump on 2026-10-10 23:13:00 (d-74e), which is unlikely to cause resource exhaustion. _[list_deploys c15]_
- **e9** (changes, contradicts h1, verifier: IRRELEVANT): The only payments release in the last 72 hours is a dependency bump on 2026-10-10 22:13:00 (d-44c), with no code changes that would affect orders' resource usage. _[list_deploys c16]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The only inventory release in the last 72 hours is a dependency bump on 2026-10-11 00:13:00 (d-6ee), which does not explain resource exhaustion in orders. _[list_deploys c17]_
- **e11** (changes, contradicts h2, verifier: IRRELEVANT): The service graph shows orders depends on postgres, but no specific query performance degradation or slow query patterns are indicated in the graph data. _[get_service_graph c14]_
- **e12** (changes, contradicts h2, verifier: IRRELEVANT): The only orders release in the last 72 hours is a dependency bump on 2026-10-10 23:13:00 (d-74e), which is unlikely to introduce database query regressions. _[list_deploys c15]_
- **e13** (changes, contradicts h3, verifier: IRRELEVANT): The service graph shows orders calls payments, inventory, and notifications, and depends on postgres, but no network or availability issues are indicated in the graph data. _[get_service_graph c14]_
- **e14** (changes, contradicts h3, verifier: IRRELEVANT): The only orders release in the last 72 hours is a dependency bump on 2026-10-10 23:13:00 (d-74e), which is unlikely to cause dependency unavailability. _[list_deploys c15]_
- **e15** (changes, contradicts h3, verifier: IRRELEVANT): The only payments release in the last 72 hours is a dependency bump on 2026-10-10 22:13:00 (d-44c), with no network or availability changes that would make payments unavailable to orders. _[list_deploys c16]_
- **e16** (changes, contradicts h3, verifier: IRRELEVANT): The only inventory release in the last 72 hours is a dependency bump on 2026-10-11 00:13:00 (d-6ee), which does not explain dependency unavailability in orders. _[list_deploys c17]_
- **e17** (metrics, contradicts h1, verifier: SUPPORTS): scan_anomalies shows orders latency_p95 departed at 06:15:20 (normal 0.090, now 4.10), which is 5 seconds after the initial gateway and payments latency spike at 06:15:15 (normal 0.099->3.70 and normal 0.136->4.66). _[scan_anomalies c19]_
- **e18** (metrics, contradicts h1, verifier: SUPPORTS): query_metrics for orders db_pool_in_use shows normal 3.85, now 3.67, max 5.12, min 2.47 with no sustained departure from normal during the window. _[query_metrics c20]_
- **e19** (logs, contradicts h4, values not found in raw result: ['06', '15', '15']): The service graph shows payments calls no other service and depends on bank, and is called by orders, so a payments dependency_unavailable at 06:15:15 cannot explain an initial latency spike in gateway before orders was affected at 06:15:20 because payments is downstream of orders and cannot be the source of a gateway spike. _[get_service_graph c21]_
- **e20** (metrics, supports h4, usable): At 06:15:15, gateway latency_p95 went up to 3.70 and payments latency_p95 went up to 4.66, with orders latency_p95 not spiking until 06:15:20. _[scan_anomalies c24]_
- **e21** (metrics, contradicts h4, usable): payments dependency_up remained at 1.00 with no sustained departure from normal at 06:15:15, so the initial latency spike in payments and gateway is not explained by payments' dependency being down. _[query_metrics c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
All three hypotheses for orders are contradicted by the timeline showing gateway and payments latency spiked at 06:15:15 before orders was affected at 06:15:20, and h4 is directly contradicted by e21 showing payments dependency_up remained at 1.00. We need the earliest metrics and logs to find the true root cause before the orders call path was impacted.

_Cost: 73012 tokens, 60 model calls, 25 tool calls, ₹1.0078, 37.7s_