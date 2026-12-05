# Preliminary investigation report: A1-sc-065-r1

**Root cause:** dependency unavailable in **payments**. The bank dependency for payments became unavailable, causing a spike in payments errors that cascaded to orders and then gateway.

**Gate:** needs_review  |  confidence: stated 0.92, agreement 1.00, evidence margin 1.00, calibrated 0.70

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The bank dependency for payments became unavailable, causing a spike in payments errors that cascaded to orders and then gateway.
2. credential_failure in payments (h4): The bank API credentials were rotated in the payments release d-e92 on 2026-10-19 23:50:47, which may have caused the bank dependency to reject requests, leading to payment errors that cascaded to orders and gateway.
3. dependency_unavailable in orders (h2): Orders is experiencing high 5xx errors because one or more of its downstream calls (payments, inventory, notifications) are failing or timing out.

## Evidence
- **e1** (logs, contradicts h2, verifier: SUPPORTS): orders logs show retrying payments request after 5xx and 500 errors on its own endpoints, but no independent root cause like database or thread exhaustion was found in c8. _[search_logs c5]_
- **e2** (logs, supports h1, verifier: CONTRADICTS): payments logs show 15x ERROR first 23:50:55 last 23:52:15 of upstream bank responded 401 Unauthorized; credential rejected, indicating a credential_failure in payments before orders and gateway were affected. _[search_logs c6]_
- **e3** (logs, supports h1, verifier: SUPPORTS): gateway logs show 3x WARN first 23:51:30 last 23:52:00 of retrying orders request after 5xx, consistent with a cascade from payments failure at 23:50:55. _[search_logs c7]_
- **e4** (logs, contradicts h3, verifier: IRRELEVANT): No WARN+ log lines for orders matching database OR connection OR thread, contradicting the resource_exhaustion hypothesis. _[search_logs c8]_
- **e5** (metrics, supports h1, usable): scan_anomalies showed payments error_rate went up at 23:50:55 (normal 0.002, now 0.302), before orders at 23:51:05 and gateway at 23:51:20. _[scan_anomalies c10]_
- **e6** (metrics, supports h1, usable): query_metrics for payments error_rate confirmed it departed from normal (up) at 23:50:55 with max 0.304 and min 0.001. _[query_metrics c11]_
- **e7** (metrics, contradicts h2, verifier: SUPPORTS): query_metrics for orders error_rate showed it departed from normal (up) at 23:51:05, which is after payments at 23:50:55, so orders is not the first to fail. _[query_metrics c12]_
- **e8** (metrics, contradicts h3, verifier: INSUFFICIENT): query_metrics for orders latency_p95 showed no sustained departure from normal (max 0.101, min 0.073, normal 0.084), and I was unable to query cpu, memory, or db_pool_in_use due to tool call limit. _[query_metrics c13]_
- **e9** (changes, contradicts h1, verifier: IRRELEVANT): The orders release d-c06 on 2026-10-17 19:48:00 only added request id to logs with no functional changes, so it does not support a dependency_unavailable root cause in payments. _[list_deploys c15]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The diff for commit bdf7dce860 in orders only modified app/logging.py (+14 -3) to add request id to logs, which is not a code change that could break bank dependency availability. _[get_commit_diff c16]_
- **e11** (changes, supports h1, verifier: IRRELEVANT): The payments release d-e92 on 2026-10-19 23:50:47 by dev.patel performed ops: rotate bank API credentials, which is a config_change that could cause credential_failure or dependency_unavailable in payments. _[list_deploys c17]_

## Open contradictions
- e2 against h1

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments service error spike at 23:50:55 preceded the orders and gateway symptoms, and logs confirm the upstream bank returned 401 Unauthorized due to rejected credentials. This credential failure in payments is the root cause, while the orders and gateway issues are merely downstream cascade effects.

_Cost: 38559 tokens, 33 model calls, 17 tool calls, ₹0.5242, 21.0s_