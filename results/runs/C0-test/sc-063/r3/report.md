# Preliminary investigation report: C0-sc-063-r3

**Root cause:** credential failure in **payments**. A recent deploy rotated the bank API token to an expired version (vault://bank/token/v6), causing 401 Unauthorized errors from the bank gateway.

**Gate:** pass  |  confidence: stated 0.99, agreement n/a, evidence margin 6.00, calibrated 0.82

## Hypotheses (ranked)
1. credential_failure in payments (h1): A recent deploy rotated the bank API token to an expired version (vault://bank/token/v6), causing 401 Unauthorized errors from the bank gateway.
2. dependency_unavailable in orders (h2): orders could be failing because payments is down, but the error spike started in payments first and orders is downstream.
3. dependency_unavailable in gateway (h3): gateway error rate rose after payments failed, but it is only a symptom of the payments issue.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments error_rate departed from normal (0.002 to 0.802) at 09:06:05, before orders (09:06:10) and gateway (09:06:30). _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): query_metrics for payments dependency_up showed normal 1.00 with no sustained departure, ruling out bank being unreachable. _[query_metrics c4]_
- **e3** (single, supports h1, usable): query_metrics for payments latency_p95 showed normal 0.162 with no sustained departure, ruling out performance degradation. _[query_metrics c5]_
- **e4** (single, supports h1, usable): list_deploys showed the most recent payments release at 2026-10-19 09:05:58 with commit 5174884d20 by dev.patel titled 'ops: rotate bank API credentials'. _[list_deploys c6]_
- **e5** (single, supports h1, usable): get_commit_diff for commit 5174884d20 showed config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6. _[get_commit_diff c7]_
- **e6** (single, supports h1, usable): search_logs for payments ERROR with query 'bank' found 9x ERROR first 09:06:10 last 09:07:05 with pattern 'charge failed: 401 Unauthorized from bank gateway (expired token)'. _[search_logs c8]_

## Proposed action
rollback **payments** {'to_deploy': 'd-3c2'} - status awaiting_approval, expires 09:12:49 UTC, needs role `approver`

## Summary
The payments service error rate spiked to 0.802 at 09:06:05, seven seconds after a deploy at 09:05:58 that rotated the bank API token to an expired version (vault://bank/token/v6). The bank dependency remains up and latency is normal, but logs confirm 401 Unauthorized errors from the bank gateway due to an expired token. This is a credential_failure in the payments service.

_Cost: 19079 tokens, 11 model calls, 9 tool calls, ₹0.2557, 5.8s_