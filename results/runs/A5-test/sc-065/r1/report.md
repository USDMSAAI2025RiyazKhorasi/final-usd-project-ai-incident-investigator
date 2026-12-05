# Preliminary investigation report: A5-sc-065-r1

**Root cause:** credential failure in **payments**. The bank dependency is rejecting payments credentials with 401 Unauthorized, causing the 15x error spike that cascaded to orders and then gateway

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin -1.00, calibrated 0.48

## Hypotheses (ranked)
1. credential_failure in payments (h4): The bank dependency is rejecting payments credentials with 401 Unauthorized, causing the 15x error spike that cascaded to orders and then gateway
2. dependency_unavailable in payments (h1): The bank dependency for payments became unavailable, causing a spike in payments errors that cascaded to orders and then gateway.
3. dependency_unavailable in orders (h2): Orders is experiencing high 5xx errors because one or more of its downstream calls (payments, inventory, notifications) are failing or timing out.

## Evidence
- **e1** (logs, contradicts h2, verifier: SUPPORTS): orders logs show 27x ERROR first 23:48:10 last 23:52:15 and 4x WARN first 23:51:30 last 23:52:10 retrying payments request after 5xx, indicating orders is reacting to downstream payment failures rather than being the root cause. _[search_logs c5]_
- **e2** (logs, supports h1, verifier: CONTRADICTS): payments logs show 15x ERROR first 23:50:55 last 23:52:15 with exact message 'upstream bank responded 401 Unauthorized; credential rejected', directly indicating a bank dependency credential failure. _[search_logs c6]_
- **e3** (logs, supports h1, verifier: INSUFFICIENT): gateway logs show 17x ERROR first 23:48:20 last 23:51:40 and 3x WARN first 23:51:30 last 23:52:00 retrying orders request after 5xx, consistent with a cascade from orders which itself is retrying payments after 5xx. _[search_logs c7]_
- **e4** (logs, contradicts h3, verifier: IRRELEVANT): No ALL+ log lines for orders matching 'timeout OR connection OR slow OR exhausted OR pool' were found, contradicting the resource exhaustion hypothesis for orders. _[search_logs c8]_
- **e5** (metrics, supports h1, usable): At 23:50:55 payments error_rate went up from normal 0.002 to 0.302, which is before orders error_rate at 23:51:05 and gateway at 23:51:20. _[scan_anomalies c10]_
- **e6** (metrics, contradicts h3, verifier: SUPPORTS): orders db_pool_in_use was normal at 5.12 now 5.21 with max 7.02, showing no sustained resource exhaustion before the downstream errors. _[query_metrics c11]_
- **e7** (metrics, contradicts h3, verifier: IRRELEVANT): orders cpu was normal at 0.336 now 0.340 with max 0.397, showing no sustained resource exhaustion before the downstream errors. _[query_metrics c12]_
- **e8** (metrics, contradicts h3, verifier: INSUFFICIENT): orders memory was normal at 235 now 240 with max 249, showing no sustained resource exhaustion before the downstream errors. _[query_metrics c13]_
- **e9** (changes, supports h1, values not found in raw result: ['2026', '10', '19']): The payments release d-e92 at 2026-10-19 23:50:47 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which could cause a credential failure or dependency unavailability with the bank API. _[get_commit_diff c16]_
- **e10** (changes, supports h1, usable): The payments release d-e92 at 2026-10-19 23:50:47 is the only release in the last 72 hours that touches the bank dependency, while orders, inventory, and notifications releases only add request id to logs and do not change behavior. _[list_deploys c15]_
- **e11** (changes, contradicts h2, values not found in raw result: ['2026', '10', '17']): The orders release d-c06 at 2026-10-17 19:48:00 only added request id to logs with no code or config changes to downstream calls, so it does not explain high 5xx errors from downstream dependency failures. _[get_commit_diff c17]_
- **e12** (changes, contradicts h3, verifier: IRRELEVANT): The orders release d-c06 at 2026-10-17 19:48:00 only added request id to logs and there is no evidence of a surge in load or slow query in the diff, so resource exhaustion in orders is not supported by recent code changes. _[list_deploys c15]_
- **e13** (logs, contradicts h1, usable): payments logs show 15x ERROR of 'upstream bank responded 401 Unauthorized; credential rejected' starting at 23:50:55, which is a credential_failure, not dependency_unavailable as h1 claims _[search_logs c19]_
- **e14** (logs, contradicts h1, verifier: SUPPORTS): orders logs show 4x WARN of 'retrying payments request after 5xx' starting at 23:51:30, indicating orders is retrying because payments is failing, so the cascade in h1 is backwards _[search_logs c20]_
- **e15** (logs, contradicts h2, verifier: SUPPORTS): orders logs show 2x ERROR of 'POST /orders/{id} 500 81ms' and 2x ERROR of 'POST /orders 500 37ms' starting at 23:51:20 and 23:51:25, which are internal 5xx errors in orders itself, not just downstream dependency failures as h2 claims _[search_logs c20]_
- **e16** (logs, supports h3, verifier: INSUFFICIENT): orders logs show 2x ERROR of 'POST /orders/{id} 500 81ms' and 2x ERROR of 'POST /orders 500 37ms' starting at 23:51:20 and 23:51:25, consistent with orders exhausting its own resources before downstream dependency failure _[search_logs c20]_
- **e17** (metrics, supports h1, usable): The earliest anomaly is payments error_rate at 23:50:55 (normal 0.002, now 0.302), which is before orders and gateway errors. _[scan_anomalies c22]_
- **e18** (metrics, supports h1, usable): Orders error_rate departed at 23:51:05 and gateway at 23:51:20, consistent with a cascade from payments. _[scan_anomalies c22]_
- **e19** (metrics, contradicts h2, verifier: SUPPORTS): h2 claims orders is the root cause with high 5xx from downstream calls, but the anomaly timeline shows orders error_rate rose at 23:51:05, after payments at 23:50:55, so orders is a symptom, not the root cause. _[scan_anomalies c22]_
- **e20** (metrics, contradicts h3, verifier: INSUFFICIENT): h3 claims resource_exhaustion in orders caused 5xx before downstream failure, but the earliest anomaly is payments at 23:50:55, before orders at 23:51:05, so orders cannot be the root cause. _[scan_anomalies c22]_
- **e21** (metrics, supports h4, values not found in raw result: ['15']): The 15x error spike in payments at 23:50:55 is consistent with a credential_failure or dependency_unavailable in payments, and the cascade to orders and gateway follows. _[scan_anomalies c22]_
- **e22** (changes, supports h4, usable): The diff for commit 2eb80a6d90 in payments release d-e92 shows config/secrets.ref.yaml changed from bank_token_ref: vault://bank/token/v7 to bank_token_ref: vault://bank/token/v6, confirming the bank_token_ref rollback to v6. _[get_commit_diff c25]_

## Proposed action
rollback **payments** {'to_deploy': 'd-cf7'} - status awaiting_approval, expires 09:30:59 UTC, needs role `approver`

## Summary
The evidence clearly shows a payments credential rollback to v6 caused 401 errors at 23:50:55, which cascaded to orders and gateway. h1 is rejected because it misclassifies the root cause as dependency_unavailable when the logs explicitly show credential_failure.

_Cost: 70507 tokens, 54 model calls, 25 tool calls, ₹0.9561, 33.0s_