# Preliminary investigation report: C1-sc-064-r1

**Root cause:** credential failure in **payments**. The payments service failed after a credential rotation changed the bank token reference to an expired v6 token, causing 401 Unauthorized errors from the bank gateway.

**Gate:** pass  |  confidence: stated 0.95, agreement 1.00, evidence margin 5.00, calibrated 0.81

## Hypotheses (ranked)
1. credential_failure in payments (h1): The payments service failed after a credential rotation changed the bank token reference to an expired v6 token, causing 401 Unauthorized errors from the bank gateway.
2. code_change in payments (h2): The commit that rotated bank API credentials introduced a bad token reference, but the direct failure mode is credential rejection rather than a logic bug.

## Evidence
- **e1** (single, supports h1, verifier: INSUFFICIENT): Alert HighErrorRate on payments fired at 16:30:05 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate departed from normal (0.002 to 0.302) at 16:29:25, before gateway and orders at 16:29:30. _[scan_anomalies c2]_
- **e3** (single, supports h1, verifier: IRRELEVANT): Service graph shows payments depends on bank and is called by orders, with no other downstream services. _[get_service_graph c3]_
- **e4** (single, supports h1, usable): payments error_rate is now 0.302 with max 0.303, departed at 16:29:25. _[query_metrics c4]_
- **e5** (single, supports h1, verifier: IRRELEVANT): payments dependency_up is 1.00, so the bank dependency is reachable but credentials are rejected. _[query_metrics c5]_
- **e6** (single, supports h1, verifier: IRRELEVANT): payments latency_p95 is normal at 0.152, ruling out slowness as the primary issue. _[query_metrics c6]_
- **e7** (single, supports h1, verifier: IRRELEVANT): payments db_query_p95 is normal at 0.021, ruling out database performance issues. _[query_metrics c7]_
- **e8** (single, supports h1, verifier: IRRELEVANT): payments cpu is normal at 0.268, ruling out resource exhaustion. _[query_metrics c8]_
- **e9** (single, supports h1, verifier: IRRELEVANT): payments memory is normal at 150 MB, ruling out resource exhaustion. _[query_metrics c9]_
- **e10** (single, supports h1, usable): A payments release at 2026-10-19 16:29:17 (commit 88e6dacc49) by dev.patel performed 'ops: rotate bank API credentials'. _[list_deploys c10]_
- **e11** (single, supports h1, usable): Commit diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6. _[get_commit_diff c11]_
- **e12** (single, supports h1, usable): 12x ERROR from 16:29:25 to 16:30:30: 'charge failed: 401 Unauthorized from bank gateway (expired token)'. _[search_logs c12]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e1f'} - status awaiting_approval, expires 09:21:25 UTC, needs role `approver`

## Summary
The payments service error rate spiked at 16:29:25 to 0.302, immediately after a deploy at 16:29:17 that rotated bank API credentials to an expired v6 token. Log evidence shows 12x 401 Unauthorized errors from the bank gateway due to the expired token. The bank dependency is up, but credentials are rejected, making this a credential_failure in the payments service.

_Cost: 45652 tokens, 29 model calls, 13 tool calls, ₹0.6144, 18.3s_