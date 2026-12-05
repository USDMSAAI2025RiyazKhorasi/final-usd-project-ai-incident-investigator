# Preliminary investigation report: C2-sc-040-r1

**Root cause:** database performance in **orders**. orders' postgres queries slowed starting at 16:27:30, causing its latency and error rate to spike, which then propagated to gateway.

**Gate:** needs_review  |  confidence: stated 0.35, agreement 0.33, evidence margin -2.00, calibrated 0.14

## Hypotheses (ranked)
1. database_performance in orders (h1): orders' postgres queries slowed starting at 16:27:30, causing its latency and error rate to spike, which then propagated to gateway.
2. resource_exhaustion in payments (h2): payments experienced a CPU spike at 16:28:00 and latency jump at 16:27:15, suggesting a resource exhaustion or internal processing issue that may be contributing to orders slowdown.
3. dependency_unavailable in orders (h3): orders may be unable to reach one of its dependencies (payments, inventory, or notifications), causing the observed latency and error rate increase.

## Evidence
- **e1** (logs, contradicts h1, verifier: INSUFFICIENT): orders ERROR logs show 'payments: upstream timeout (5s)' starting at 16:27:55, not database query slowdowns, and the first POST /orders 500 errors start at 16:27:50. _[search_logs c6]_
- **e2** (logs, supports h3, usable): orders ERROR logs show 'payments: upstream timeout (5s)' starting at 16:27:55, indicating a dependency call failure to payments. _[search_logs c6]_
- **e3** (logs, contradicts h1, usable): orders WARN logs only show 1x 'deprecated header X-Client-Id seen' at 16:26:10 with no database-related warnings before the incident. _[search_logs c7]_
- **e4** (logs, contradicts h2, verifier: IRRELEVANT): payments has no ERROR log lines in the searched window, and the tool result did not return the expected CPU spike or latency jump details for payments. _[search_logs c8]_
- **e5** (metrics, contradicts h1, values not found in raw result: ['0.025', '0.020']): scan_anomalies shows payments latency_p95 went up at 16:27:15, before orders latency_p95 at 16:27:30, and orders db_query_p95 (c11) never departed from normal (max 0.025 vs normal 0.020). _[scan_anomalies c9]_
- **e6** (metrics, contradicts h1, verifier: SUPPORTS): orders db_query_p95 normal 0.020, now 0.017, max 0.025, min 0.015 with no sustained departure from normal. _[query_metrics c11]_
- **e7** (metrics, supports h1, usable): orders error_rate departed from normal (up) at 16:27:55 with normal 0.002 and now 0.251, matching the scan_anomalies timeline. _[query_metrics c12]_
- **e8** (metrics, contradicts h1, usable): orders db_pool_in_use normal 3.93, now 4.72, max 5.90, min 1.91 with no sustained departure from normal. _[query_metrics c13]_
- **e9** (changes, supports h1, verifier: IRRELEVANT): orders release d-3b7 at 2026-10-10 14:25:00 (commit 3288f09fbb) added request id to logs, which is a code change in orders around the incident time that could have introduced slow queries or overhead. _[list_deploys c15]_
- **e10** (changes, contradicts h2, values not found in raw result: ['16', '28', '16']): payments release d-856 at 2026-10-10 09:25:00 (commit 7126e7d0cd) is a fix for empty cart and is well before the incident at 16:28:00, making it unlikely to explain the payments CPU spike at 16:28:00. _[list_deploys c16]_
- **e11** (changes, contradicts h3, verifier: IRRELEVANT): inventory release d-372 at 2026-10-10 13:25:00 (commit 860788f38a) is a dependency bump and is on a service off the call path to the alerting service (orders calls inventory but the incident is in orders), and it is before the incident time. _[list_deploys c17]_
- **e12** (changes, supports h1, verifier: INSUFFICIENT): The service graph shows orders depends on postgres and is called by gateway, so a code change in orders that affects its database queries would directly cause the observed orders latency and error rate spike and propagate to gateway. _[get_service_graph c14]_
- **e13** (metrics, contradicts h1, values not found in raw result: ['0.025', '0.015']): orders latency_p95 went up at 16:27:30 (normal 0.100, now 6.55), but orders db_query_p95 showed no sustained departure from normal with max 0.025 and min 0.015, so the orders slowdown was not caused by its own database query latency. _[scan_anomalies c18]_
- **e14** (metrics, supports h2, usable): payments latency_p95 went up at 16:27:15 (normal 0.122, now 7.33) and payments cpu went up at 16:28:00 (normal 0.243, now 0.839), which is consistent with a resource exhaustion issue in payments. _[scan_anomalies c18]_
- **e15** (metrics, contradicts h3, usable): orders error_rate went up at 16:27:55 (normal 0.002, now 0.251), but the anomaly scan did not show any orders dependency_up departure, and the db_query_p95 time-series showed no query latency departure, making a dependency unavailability less likely as the primary cause. _[scan_anomalies c18]_
- **e16** (metrics, supports h4, usable): orders error_rate went up at 16:27:55 (normal 0.002, now 0.251), which is after payments latency_p95 rose at 16:27:15 and before payments cpu rose at 16:28:00, suggesting an upstream dependency issue in payments could have propagated to orders. _[scan_anomalies c18]_
- **e17** (metrics, supports h1, usable): orders latency_p95 went up at 16:27:30 (normal 0.100, now 6.55), which is after payments latency_p95 rose at 16:27:15, so orders is a downstream symptom. _[scan_anomalies c22]_
- **e18** (metrics, contradicts h2, verifier: SUPPORTS): payments latency_p95 rose at 16:27:15 (normal 0.122, now 7.33), but payments cpu did not rise until 16:28:00 (normal 0.243, now 0.839), so resource exhaustion did not drive the initial latency rise. _[scan_anomalies c22]_
- **e19** (metrics, contradicts h2, verifier: IRRELEVANT): payments db_query_p95 shows no sustained departure from normal (normal 0.022, now 0.025, max 0.027, min 0.018), so database performance did not drive the initial latency rise. _[query_metrics c23]_
- **e20** (logs, supports h1, verifier: IRRELEVANT): The service graph shows orders depends on postgres and calls payments, inventory, and notifications, which aligns with orders being the propagation point for gateway issues. _[get_service_graph c24]_
- **e21** (logs, contradicts h1, usable): No WARN log lines for orders matched the query '16:27:00..16:28:00', indicating the time-range filter may be too strict or no WARNs were emitted in that exact window. _[search_logs c25]_
- **e22** (logs, contradicts h1, provenance incomplete): The ERROR search for '16:27:50' returned no results, so the exact 500 errors starting at 16:27:50 were not found in the orders ERROR logs with that query. _[ ]_
- **e23** (metrics, supports h1, values not found in raw result: ['27', '27']): The service graph and anomaly scan (c1) show orders latency_p95 and error_rate departed from normal at 16:27:30, and gateway followed at 16:27:30, consistent with orders database performance as the root cause. _[get_alert c1]_
- **e24** (metrics, contradicts h2, values not found in raw result: ['27', '28', '28']): The service graph and anomaly scan (c1) show payments latency_p95 and cpu did not depart from normal before 16:27:30; payments latency_p95 spiked at 16:28:00 and cpu at 16:28:00, which is after the orders error spike at 16:27:30. _[get_alert c1]_
- **e25** (metrics, contradicts h3, values not found in raw result: ['27', '27']): The service graph and anomaly scan (c1) show no dependency_up anomaly for orders before 16:27:30, and orders' own db_query_p95 departed at 16:27:30, indicating an internal database performance issue rather than a missing dependency. _[get_alert c1]_
- **e26** (metrics, contradicts h4, values not found in raw result: ['27', '28', '27']): The service graph and anomaly scan (c1) show no dependency_up anomaly for payments before 16:27:30, and payments' own metrics only departed at 16:28:00, so a payments dependency failure could not have caused the orders spike at 16:27:30. _[get_alert c1]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The evidence for h1 is weakened by contradictions showing orders latency rose before any database query departure and that errors were actually upstream timeout messages to payments. h2 and h3 have earlier or more direct supporting evidence but also contain unresolved timing issues, so more precise metrics and logs are required before accepting any root cause.

_Cost: 76632 tokens, 56 model calls, 25 tool calls, ₹1.0688, 34.6s_