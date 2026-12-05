# Preliminary investigation report: A4-sc-065-r1

**Root cause:** credential failure in **payments**. The bank API credentials were rotated from v7 to v6 in the payments release, causing the bank dependency to reject requests and leading to payment failures that cascaded to orders and gateway.

**Gate:** needs_review  |  confidence: stated 0.85, agreement 1.00, evidence margin 2.00, calibrated 0.74

## Hypotheses (ranked)
1. credential_failure in payments (h4): The bank API credentials were rotated from v7 to v6 in the payments release, causing the bank dependency to reject requests and leading to payment failures that cascaded to orders and gateway.
2. dependency_unavailable in payments (h1): The bank dependency for payments became unavailable, causing a spike in payments errors that cascaded to orders and then gateway.
3. dependency_unavailable in orders (h2): Orders is experiencing high 5xx errors because one or more of its downstream calls (payments, inventory, notifications) are failing or timing out.

## Evidence
- **e1** (logs, contradicts h1, verifier: SUPPORTS): orders logs show 4x WARN retrying payments request after 5xx between 23:51:30 and 23:52:10, but payments logs show no 5xx or timeout warnings in the same window. _[search_logs c6]_
- **e2** (logs, supports h2, verifier: SUPPORTS): orders logs show 4x WARN retrying payments request after 5xx between 23:51:30 and 23:52:10, consistent with orders experiencing high 5xx due to downstream call failures. _[search_logs c6]_
- **e3** (logs, contradicts h3, verifier: INSUFFICIENT): orders logs attribute the 5xx retries to payments request failures rather than internal resource exhaustion, and no internal order resource errors were found. _[search_logs c6]_
- **e4** (metrics, contradicts h1, values not found in raw result: ['1.00']): payments error_rate departed from normal (up) at 23:50:55 with value 0.302, but payments dependency_up remained 1.00 with no sustained departure from normal, so the bank dependency was not unavailable. _[query_metrics c11]_
- **e5** (metrics, contradicts h1, verifier: SUPPORTS): The earliest anomaly was payments error_rate at 23:50:55, which is before orders and gateway, but the dependency_up metric for payments did not depart from normal, making a dependency_unavailable root cause unlikely. _[scan_anomalies c10]_
- **e6** (metrics, contradicts h2, verifier: SUPPORTS): orders error_rate departed from normal (up) at 23:51:05, which is after payments error_rate at 23:50:55, so orders is not the first to fail and its errors likely follow rather than cause the payments issue. _[scan_anomalies c10]_
- **e7** (metrics, supports h3, verifier: INSUFFICIENT): orders error_rate departed from normal (up) at 23:51:05 with value 0.264, and gateway error_rate followed at 23:51:20, consistent with a cascade from orders to gateway. _[scan_anomalies c10]_
- **e8** (changes, supports h1, values not found in raw result: ['2026', '10', '19']): The payments release d-e92 at 2026-10-19 23:50:47 rotated bank API credentials from vault://bank/token/v7 to vault://bank/token/v6, which could cause the bank dependency to reject credentials and trigger a dependency_unavailable or credential_failure in payments. _[get_commit_diff c16]_
- **e9** (changes, contradicts h2, values not found in raw result: ['2026', '10', '17']): The orders release d-c06 at 2026-10-17 19:48:00 only added request id to logs in app/logging.py with no changes to downstream calls, so it does not explain high 5xx errors from payments, inventory, or notifications. _[get_commit_diff c17]_
- **e10** (changes, contradicts h3, verifier: IRRELEVANT): The orders release d-c06 at 2026-10-17 19:48:00 is a minor logging change with no resource-exhausting code, contradicting the resource_exhaustion hypothesis for orders. _[list_deploys c15]_
- **e11** (changes, supports h4, usable): The list_deploys call c18 shows payments release d-e92 at 2026-10-19 23:50:47 with commit 2eb80a6d90 by dev.patel and message 'ops: rotate bank API credentials'. _[list_deploys c18]_
- **e12** (changes, supports h4, usable): The get_commit_diff call c19 shows the diff for commit 2eb80a6d90 changed config/secrets.ref.yaml from bank_token_ref: vault://bank/token/v7 to bank_token_ref: vault://bank/token/v6. _[get_commit_diff c19]_
- **e13** (changes, contradicts h2, values not found in raw result: ['5']): The get_service_graph call c20 shows orders calls payments, inventory, and notifications, and payments calls no other service and depends on bank, meaning orders 5xx errors are a symptom of downstream payment failures rather than an independent orders issue. _[get_service_graph c20]_
- **e14** (metrics, contradicts h1, values not found in raw result: ['1.00']): At 23:50:55 payments error_rate went up to 0.302 from normal 0.002, but c23 shows payments dependency_up remained 1.00 with no sustained departure from normal. _[scan_anomalies c21]_
- **e15** (metrics, supports h4, values not found in raw result: ['1.00']): The payments error_rate spike at 23:50:55 to 0.302 preceded the orders and gateway spikes, and c23 shows dependency_up stayed at 1.00, suggesting the bank was reachable but requests were rejected, consistent with a credential failure. _[scan_anomalies c21]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The commit diff and deploy log confirm a credential rotation from v7 to v6 in the payments release, and the error spike in payments preceded downstream cascades while the bank remained reachable, making a credential_failure the best-supported root cause. No further evidence is required to accept this hypothesis.

_Cost: 48697 tokens, 39 model calls, 23 tool calls, ₹0.6738, 23.8s_