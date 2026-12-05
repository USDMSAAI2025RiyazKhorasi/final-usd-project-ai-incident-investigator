# Preliminary investigation report: A3-sc-065-r1

**Root cause:** dependency unavailable in **payments**. payments started failing at 23:50:55 because its bank dependency became unavailable, and this caused the downstream orders and gateway error spikes.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 5.00, calibrated 0.80

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments started failing at 23:50:55 because its bank dependency became unavailable, and this caused the downstream orders and gateway error spikes.
2. dependency_unavailable in orders (h2): orders error rate rose at 23:51:05 because it could not reach payments (or its own postgres), propagating the failure to gateway.
3. database_performance in orders (h3): orders database queries slowed or failed around 23:51, causing its own 5xx errors and the subsequent gateway error increase.

## Evidence
- **e1** (logs, supports h1, usable): The service graph shows gateway calls orders, orders calls payments and depends on postgres, and payments depends on bank and is called by orders. _[get_service_graph c4]_
- **e2** (logs, supports h1, usable): payments logs show 15x ERROR first 23:50:55 last 23:52:15: upstream bank responded 401 Unauthorized; credential rejected, which matches the h1 claim that payments started failing at 23:50:55 because its bank dependency became unavailable. _[search_logs c5]_
- **e3** (logs, contradicts h2, usable): payments logs show no errors or timeouts from orders or its own postgres before 23:50:55; the first payment error is the bank 401 at 23:50:55, not an orders-to-payments failure. _[search_logs c5]_
- **e4** (logs, supports h1, usable): payments logs also show 2x ERROR first 23:51:15 last 23:52:05: POST /charge 500 119ms and 2x ERROR first 23:51:45 last 23:52:15: POST /refund 500 98ms, consistent with downstream impact after the bank credential failure at 23:50:55. _[search_logs c6]_
- **e5** (logs, contradicts h3, usable): orders logs returned no matching lines for 5xx, timeout, postgres, or database in the queried window, so there is no evidence of database_performance in orders around 23:51. _[search_logs c5]_
- **e6** (metrics, supports h1, usable): payments error_rate departed from normal (up) at 23:50:55 with normal 0.002 and now 0.302, max 0.304. _[query_metrics c8]_
- **e7** (metrics, contradicts h1, usable): payments dependency_up remained 1.00 with no sustained departure from normal, contradicting the claim that the bank dependency became unavailable at 23:50:55. _[query_metrics c10]_
- **e8** (metrics, contradicts h1, usable): payments latency_p95 showed no sustained departure from normal (normal 0.141, now 0.164, max 0.171, min 0.124). _[query_metrics c9]_
- **e9** (metrics, contradicts h1, usable): payments memory showed no sustained departure from normal (normal 237, now 236, max 247, min 226). _[query_metrics c11]_
- **e10** (changes, supports h1, usable): The service graph shows payments depends on bank and is called by orders, which is called by gateway, matching the propagation path in h1. _[get_service_graph c12]_
- **e11** (changes, supports h1, usable): The list_deploys shows a payments release d-e92 at 2026-10-19 23:50:47, which is 8 seconds before the incident start at 23:50:55. _[list_deploys c13]_
- **e12** (changes, supports h1, usable): The get_commit_diff for commit 2eb80a6d90 shows a config change in payments where bank_token_ref was rotated from vault://bank/token/v7 to vault://bank/token/v6. _[get_commit_diff c14]_
- **e13** (changes, supports h1, usable): The search_runbooks result for credential-errors#14 states that an expired or wrong credential after a credential rotation release is a likely cause of authentication failures with an external API. _[search_runbooks c15]_
- **e14** (metrics, supports h1, usable): The scan_anomalies call c17 shows payments error_rate rose at 23:50:55 (normal 0.002, now 0.302), then orders at 23:51:05 (normal 0.001, now 0.264), then gateway at 23:51:20 (normal 0.002, now 0.233), which is consistent with h1 being the first to fail. _[scan_anomalies c17]_
- **e15** (metrics, contradicts h1, usable): The query_metrics call c18 for payments dependency_up shows normal 1.00, now 1.00, max 1.00, min 1.00 with no sustained departure from normal, contradicting the claim that the bank dependency became unavailable at 23:50:55. _[query_metrics c18]_
- **e16** (changes, supports h4, usable): The diff for commit 2eb80a6d90 in payments shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6, which is a config change in payments itself that could cause a 401 from the bank dependency. _[get_commit_diff c19]_
- **e17** (changes, supports h1, usable): The same diff shows the bank_token_ref was rotated to v6, an older version, which could make the bank dependency reject requests and appear as dependency_unavailable in payments. _[get_commit_diff c19]_
- **e18** (changes, supports h4, usable): The payments release d-e92 (commit 2eb80a6d90) deployed at 2026-10-19 23:50:47, which is 9 seconds before the incident start at 23:50:55 in payments. _[list_deploys c21]_
- **e19** (changes, supports h1, usable): The service graph shows orders calls payments and gateway calls orders, so a failure in payments would propagate to orders and then gateway, matching the observed downstream error spikes. _[get_service_graph c20]_

## Summary
The evidence strongly supports that a config change in payments (token rotation to an older version) caused 401 rejections from the bank at 23:50:55, which then propagated to orders and gateway. The contradictions about dependency_up and latency are explained by the bank being reachable but rejecting requests due to bad credentials, not by true unavailability or performance degradation.

_Cost: 46456 tokens, 30 model calls, 21 tool calls, ₹0.6685, 18.7s_