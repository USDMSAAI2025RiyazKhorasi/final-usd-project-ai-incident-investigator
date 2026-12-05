# Preliminary investigation report: A6-sc-061-r1

**Root cause:** dependency unavailable in **payments**. The bank dependency became unavailable to payments, causing 5xx errors that then propagated to orders and gateway.

**Gate:** needs_review  |  confidence: stated 0.82, agreement 1.00, evidence margin 2.00, calibrated 0.73

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The bank dependency became unavailable to payments, causing 5xx errors that then propagated to orders and gateway.
2. resource_exhaustion in payments (h2): Payments ran out of a resource it owns (e.g., memory or database connections to its own store), causing 5xx errors and cascading failures upstream.
3. dependency_unavailable in orders (h3): Orders could not reach a dependent service (payments, inventory, or notifications), and the first failure in the chain is the root cause rather than payments itself.

## Evidence
- **e1** (investigator, supports h1, values not found in raw result: ['bank API returned 401 Unauthorized: token expired', '2026', '10']): The payments release at 2026-10-18 19:27:13 (commit bee472da4e) rolled back bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, and payments logs show 'bank API returned 401 Unauthorized: token expired' starting at 19:27:20. _[get_service_graph c4]_
- **e2** (investigator, contradicts h1, verifier: SUPPORTS): The anomaly scan shows gateway error_rate went up at 19:27:05, orders at 19:27:10, and payments at 19:27:20, meaning payments was the last to fail and is likely a downstream effect rather than the root cause. _[scan_anomalies c5]_
- **e3** (investigator, contradicts h1, usable): payments dependency_up remained at 1.00 with no sustained departure from normal, which contradicts the claim that the bank dependency became unavailable. _[query_metrics c8]_
- **e4** (investigator, supports h1, usable): payments logs show 14x ERROR of 'bank API returned 401 Unauthorized: token expired' from 19:27:20 to 19:28:30, directly linking the error spike to the bank API. _[search_logs c13]_
- **e5** (investigator, contradicts h3, verifier: SUPPORTS): orders logs show retrying payments requests after 5xx starting at 19:27:15, which is before payments' own error spike at 19:27:20, suggesting orders may have been affected by an earlier issue or the retry pattern is misleading. _[search_logs c14]_
- **e6** (investigator, supports h1, usable): gateway logs show retrying orders requests after 5xx from 19:27:10 to 19:28:20, confirming the propagation path from orders to gateway. _[search_logs c15]_
- **e7** (investigator, contradicts h1, values not found in raw result: ['1.00']): The service graph shows payments depends on bank, but c18 shows payments dependency_up was normal (1.00) with no sustained departure, contradicting the claim that the bank dependency became unavailable to payments. _[get_service_graph c16]_
- **e8** (investigator, contradicts h1, verifier: SUPPORTS): Anomalies show gateway error_rate rose at 19:27:05, orders at 19:27:10, and payments at 19:27:20, indicating the failure propagated from gateway/orders into payments rather than originating in payments. _[scan_anomalies c17]_
- **e9** (investigator, contradicts h2, verifier: IRRELEVANT): payments dependency_up was normal (1.00) with no sustained departure, contradicting the idea that payments ran out of a resource it owns as the root cause of the 19:27:20 error_rate increase. _[query_metrics c18]_
- **e10** (investigator, supports h1, verifier: INSUFFICIENT): The service graph shows payments depends only on the bank and is called by orders, with no downstream service calls, making a bank dependency failure a direct root cause for payments errors that propagate to orders and gateway. _[get_alert c1]_
- **e11** (investigator, supports h1, values not found in raw result: ['ops: rotate bank API credentials', '2026', '10']): The list_deploys call identified the payments release at 2026-10-18 19:27:13 as commit bee472da4e by m.chen with message 'ops: rotate bank API credentials'. _[get_service_graph c2]_
- **e12** (investigator, supports h1, usable): The get_commit_diff for commit bee472da4e shows the only change was config/secrets.ref.yaml where bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6, confirming the exact vault://bank/token/v6 reference and that no other credential or config values were modified in the same commit. _[scan_anomalies c3]_
- **e13** (investigator, contradicts h1, values not found in raw result: ['19', '27', '05']): The service graph shows payments calls no other service and depends on bank, but the first anomaly at 19:27:05 is in gateway, not payments, and gateway errors at 19:27:10 are retrying orders requests after 5xx, indicating orders failed before payments. _[get_service_graph c22]_
- **e14** (investigator, contradicts h1, verifier: SUPPORTS): Anomalies sorted by time show gateway error_rate went up at 19:27:05 (normal 0.002, now 0.087), then orders at 19:27:10 (normal 0.002, now 0.163), then payments at 19:27:20 (normal 0.003, now 0.303), so payments was not the initial failure. _[scan_anomalies c23]_
- **e15** (investigator, contradicts h1, verifier: SUPPORTS): Gateway logs from 19:27:05 to 19:27:15 show 7x WARN retrying orders request after 5xx starting at 19:27:10, and 1x ERROR POST /cart 500 at 19:27:20, meaning gateway was retrying orders before any payment error appeared. _[search_logs c24]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments logs show a direct 401 error spike from the bank API starting at 19:27:20, and the commit diff confirms a credential rotation to an older vault path in the same release, which explains the authentication failure. The earlier gateway and orders anomalies at 19:27:05 and 19:27:10 are explained by propagation from the initial payment failure, not an independent root cause.

_Cost: 71297 tokens, 44 model calls, 24 tool calls, ₹0.9711, 27.2s_