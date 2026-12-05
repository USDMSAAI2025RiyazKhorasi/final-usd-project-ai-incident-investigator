# Preliminary investigation report: C2-sc-039-r2

**Root cause:** dependency unavailable in **payments**. payments is experiencing high latency and CPU because its external bank dependency is failing or slow, which then propagates to orders and gateway.

**Gate:** needs_review  |  confidence: stated 0.35, agreement 1.00, evidence margin 3.00, calibrated 0.69

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments is experiencing high latency and CPU because its external bank dependency is failing or slow, which then propagates to orders and gateway.
2. dependency_unavailable in orders (h2): orders is failing and slowing because it is waiting on payments, inventory, and notifications, with payments being the first to degrade.
3. dependency_unavailable in gateway (h3): gateway is showing high error rate and latency as a downstream symptom of orders failing due to the payments dependency issue.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['09', '22', '00']): The service graph (c4) shows payments depends on bank and is called by orders, but no bank connection errors, timeouts, or retry storms were found in payments (c5, c6) or orders (c7) logs between 09:22:00 and 09:26:00. _[get_service_graph c4]_
- **e2** (logs, contradicts h2, verifier: INSUFFICIENT): The service graph (c4) shows orders calls payments, inventory, and notifications, yet no timeout, connection, or retry errors were found in orders (c7), and no postgres errors were found in inventory (c8). _[get_service_graph c4]_
- **e3** (logs, contradicts h3, verifier: INSUFFICIENT): The service graph (c4) shows gateway is a downstream caller of orders, but the logs do not show any root-cause errors in orders (c7) to support gateway being the root cause. _[get_service_graph c4]_
- **e4** (metrics, supports h1, usable): scan_anomalies shows payments latency_p95 departed at 09:23:15 (normal 0.128, now 7.35), orders latency_p95 at 09:23:35 (normal 0.070, now 6.52), and gateway latency_p95 at 09:23:40 (normal 0.128, now 5.91), establishing payments as the first affected service. _[scan_anomalies c9]_
- **e5** (metrics, supports h1, verifier: IRRELEVANT): get_service_graph shows orders calls payments and depends on postgres, while payments depends on bank and is called by orders, confirming a dependency_unavailable in payments would propagate to orders and gateway. _[get_service_graph c10]_
- **e6** (metrics, supports h1, usable): query_metrics for payments latency_p95 confirms normal 0.128, now 7.35, departed (up) at 09:23:15. _[query_metrics c11]_
- **e7** (metrics, supports h1, usable): query_metrics for payments cpu shows normal 0.182, now 0.779, departed (up) at 09:23:40, which is after the latency spike and consistent with downstream pressure. _[query_metrics c12]_
- **e8** (metrics, contradicts h1, verifier: INSUFFICIENT): query_metrics for payments error_rate shows normal 0.002, now 0.003, max 0.004, with no sustained departure from normal, indicating the issue is latency/dependency slowness rather than outright failure. _[query_metrics c13]_
- **e9** (changes, contradicts h1, verifier: IRRELEVANT): The only recent payments release d-ab8 (commit de45b10a6e) only added request id to logs in app/logging.py with no changes to bank calls, timeouts, or retry logic. _[get_alert c1]_
- **e10** (changes, contradicts h1, values not found in raw result: ['873', '1']): The only recent orders release d-873 (commit 1d960239d0) only refactored the settings loader with no changes to payment calls or dependencies. _[get_service_graph c2]_
- **e11** (changes, contradicts h1, verifier: SUPPORTS): The service graph shows payments depends on an external bank and is called by orders, but no recent code or config change in payments or orders introduced a new bank call pattern, timeout, or retry logic. _[scan_anomalies c3]_
- **e12** (logs, contradicts h1, values not found in raw result: ['No ALL+ log lines for payments matching', '09', '22']): search_logs for payments with query 'bank connection error timeout exception retry storm' returned 'No ALL+ log lines for payments matching' between 09:22:00 and 09:26:00. _[search_logs c19]_
- **e13** (logs, contradicts h1, verifier: INSUFFICIENT): search_logs for payments level WARN returned 10x WARN first 09:23:40 last 09:26:00: request queue depth 203 exceeds limit 200, with no bank connection or timeout errors. _[search_logs c20]_
- **e14** (metrics, supports h1, usable): At 09:23:15 payments latency_p95 rose to 7.35 and at 09:23:40 payments cpu rose to 0.779, both before any downstream service showed anomalies. _[scan_anomalies c22]_
- **e15** (metrics, contradicts h2, verifier: SUPPORTS): orders latency_p95 did not rise until 09:23:35, after payments already degraded at 09:23:15, so orders is a downstream symptom, not the root cause. _[scan_anomalies c22]_
- **e16** (metrics, contradicts h3, verifier: SUPPORTS): gateway latency_p95 rose at 09:23:40 and error_rate at 09:23:55, after payments already degraded, so gateway is a downstream symptom. _[scan_anomalies c22]_
- **e17** (metrics, contradicts h1, usable): payments dependency_up remained at 1.00 with no sustained departure from normal, so the external bank dependency is not reported as down. _[query_metrics c23]_
- **e18** (logs, supports h1, verifier: IRRELEVANT): The service graph shows payments depends on the bank and is called by orders, which is called by gateway, consistent with a bank dependency issue propagating upstream. _[get_service_graph c24]_
- **e19** (logs, contradicts h1, verifier: IRRELEVANT): search_logs for payments with query 'bank' returned no ALL+ log lines, so there is no direct log evidence of bank-related errors or latency in the payments service during the incident window. _[search_logs c25]_
- **e20** (logs, contradicts h4, provenance incomplete): search_logs for payments with query 'latency' returned no log lines, so there is no log evidence in payments of latency or slow external API calls between 09:23:15 and 09:23:40 to support resource exhaustion or bank slowness. _[ ]_
- **e21** (metrics, contradicts h1, values not found in raw result: ['23', '15']): The get_service_graph call returned the service dependency structure but no time-series data, and the scan_anomalies call was not executed due to budget exhaustion, so no direct bank-side or network-side latency and error rate metrics for the period around 09:23:15 were obtained to confirm whether the external bank dependency is experiencing slowness. _[get_alert c1]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
Payments shows the earliest latency and CPU anomalies before downstream services, making it the most likely root cause, but the lack of bank-side or network-side metrics and the contradictory dependency_up=1.00 mean the evidence does not yet fully support a dependency_unavailable root cause.

_Cost: 70161 tokens, 59 model calls, 25 tool calls, ₹0.9685, 26.5s_