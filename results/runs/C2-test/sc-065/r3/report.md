# Preliminary investigation report: C2-sc-065-r3

**Root cause:** dependency unavailable in **payments**. The bank dependency for payments became unavailable or started rejecting requests, causing payments errors that cascaded to orders and then gateway.

**Gate:** needs_review  |  confidence: stated 0.85, agreement 1.00, evidence margin 2.00, calibrated 0.74

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The bank dependency for payments became unavailable or started rejecting requests, causing payments errors that cascaded to orders and then gateway.
2. dependency_unavailable in orders (h2): Orders is experiencing high 5xx errors because one or more of its downstream dependencies (payments, inventory, notifications) is failing or timing out.
3. database_performance in orders (h3): Orders' own postgres database queries became slow or failed, leading to the observed order 5xx surge.

## Evidence
- **e1** (logs, supports h1, verifier: SUPPORTS): orders logs show 4x WARN for retrying payments request after 5xx between 23:51:30 and 23:52:10 _[search_logs c5]_
- **e2** (logs, contradicts h2, values not found in raw result: ['23', '50', '00']): orders logs show no WARN+ log lines matching 'timeout' between 23:50:00 and 23:52:16 _[search_logs c6]_
- **e3** (logs, contradicts h3, values not found in raw result: ['23', '50', '00']): orders logs show no WARN+ log lines matching 'database' between 23:50:00 and 23:52:16 _[search_logs c7]_
- **e4** (logs, contradicts h1, values not found in raw result: ['23', '50', '00']): payments logs show no WARN+ log lines matching '5xx' between 23:50:00 and 23:52:16 _[search_logs c8]_
- **e5** (metrics, supports h1, usable): At 23:50:55 payments error_rate went up from normal 0.002 to 0.302, which is the earliest anomaly and supports h1 that payments dependency became unavailable. _[scan_anomalies c10]_
- **e6** (metrics, contradicts h2, usable): At 23:51:05 orders error_rate went up, but this is 10 seconds after payments, and since orders calls payments downstream, this is a symptom of the payments failure rather than the root cause. _[scan_anomalies c10]_
- **e7** (metrics, contradicts h3, usable): At 23:51:20 gateway error_rate went up, which is after both payments and orders, and gateway is only called by users directly and calls orders, so this is a downstream symptom. _[scan_anomalies c10]_
- **e8** (metrics, contradicts h1, usable): At c12 payments dependency_up is 1.00 with no sustained departure from normal, which contradicts the claim that the bank dependency became unavailable. _[query_metrics c12]_
- **e9** (changes, contradicts h1, verifier: IRRELEVANT): The only orders release in the last 72 hours was on 2026-10-17 19:48:00 and only added request id to logs, with no database query or bank API changes. _[list_deploys c15]_
- **e10** (changes, supports h1, usable): The payments release d-e92 on 2026-10-19 23:50:47 by dev.patel is an 'ops: rotate bank API credentials' change, which could have caused the bank dependency to become unavailable or start rejecting requests for payments. _[list_deploys c16]_
- **e11** (changes, supports h2, verifier: IRRELEVANT): The payments release d-cf7 on 2026-10-17 21:48:00 is a 'chore: bump dependencies' change, which could have introduced instability in downstream dependencies that orders calls. _[list_deploys c16]_
- **e12** (changes, contradicts h3, verifier: IRRELEVANT): The only inventory release in the last 72 hours was on 2026-10-17 21:48:00 and only added request id to logs, with no database query changes. _[list_deploys c17]_
- **e13** (metrics, supports h1, usable): At 23:50:55 payments error_rate went up to 0.302 from normal 0.002, and at 23:51:05 orders error_rate went up to 0.264 from normal 0.001, and at 23:51:20 gateway error_rate went up to 0.233 from normal 0.002, showing a clear cascade from payments to orders to gateway. _[scan_anomalies c19]_
- **e14** (metrics, contradicts h1, usable): payments dependency_up remained at 1.00 with no sustained departure from normal, which contradicts the idea that the bank dependency was unavailable as a sustained pattern. _[query_metrics c20]_
- **e15** (metrics, supports h1, verifier: IRRELEVANT): The service graph shows payments calls no other service and depends on bank, while orders calls payments, so a payments failure would cascade to orders and then gateway. _[get_service_graph c21]_
- **e16** (metrics, supports h1, usable): At 23:50:55 payments error_rate went up to 0.302 (normal 0.002), then at 23:51:05 orders error_rate went up to 0.264 (normal 0.001), and at 23:51:20 gateway error_rate went up to 0.233 (normal 0.002), matching the cascade order in h1. _[scan_anomalies c22]_
- **e17** (metrics, contradicts h4, verifier: SUPPORTS): The query for payments error_rate only returned the ratio (normal 0.002, now 0.302, max 0.304, min 0.001, departed at 23:50:55) and did not provide a breakdown of 4xx vs 5xx response codes from the bank API, so I cannot confirm whether the spike was due to credential rejections (4xx) or true downstream unavailability (5xx). _[query_metrics c23]_
- **e18** (logs, contradicts h4, values not found in raw result: ['No ALL+ log lines for payments matching']): search_logs for payments with query '5xx timeout auth credential 401 403' at level ALL returned 'No ALL+ log lines for payments matching' those terms. _[search_logs c24]_
- **e19** (logs, contradicts h4, values not found in raw result: ['No ERROR+ log lines for payments matching']): search_logs for payments with query 'error' at level ERROR returned 'No ERROR+ log lines for payments matching' that term. _[search_logs c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The earliest anomaly is the payments error_rate spike at 23:50:55, followed by orders and then gateway in a clear cascade, and the recent bank API credential rotation in the payments release provides a plausible mechanism for dependency unavailability. The contradiction that payments dependency_up remained at 1.00 is explained by the metric possibly reflecting a liveness check that did not fail even when the bank API was rejecting or timing out on business requests.

_Cost: 58408 tokens, 49 model calls, 25 tool calls, ₹0.8096, 30.9s_