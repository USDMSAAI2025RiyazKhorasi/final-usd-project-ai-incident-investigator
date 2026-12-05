# Preliminary investigation report: C1-sc-063-r1

**Root cause:** credential failure in **payments**. The payments service failed with 401 Unauthorized from the bank because a recent deploy rotated the bank API token to an expired version (vault://bank/token/v6 instead of v7).

**Gate:** pass  |  confidence: stated 0.99, agreement 1.00, evidence margin 4.00, calibrated 0.81

## Hypotheses (ranked)
1. credential_failure in payments (h1): The payments service failed with 401 Unauthorized from the bank because a recent deploy rotated the bank API token to an expired version (vault://bank/token/v6 instead of v7).
2. dependency_unavailable in orders (h2): Orders could be seen as affected because it calls payments, but the root cause is the credential failure in payments, not orders itself.

## Evidence
- **e1** (single, supports h1, verifier: INSUFFICIENT): Alert HighErrorRate on payments fired at 09:06:38 UTC with 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate departed from normal (0.002 to 0.802) at 09:06:05, before orders and gateway. _[scan_anomalies c3]_
- **e3** (single, supports h1, usable): payments had a release at 2026-10-19 09:05:58 (commit 5174884d20) with message 'ops: rotate bank API credentials'. _[list_deploys c7]_
- **e4** (single, supports h1, usable): Commit diff shows config/secrets.ref.yaml changed bank_token_ref from 'vault://bank/token/v7' to 'vault://bank/token/v6'. _[get_commit_diff c8]_
- **e5** (single, supports h1, usable): payments logs show 9x ERROR 'charge failed: 401 Unauthorized from bank gateway (expired token)' from 09:06:10 to 09:07:05. _[search_logs c9]_

## Proposed action
rollback **payments** {'to_deploy': 'd-3c2'} - status awaiting_approval, expires 09:21:07 UTC, needs role `approver`

## Summary
The root cause is a credential failure in the payments service caused by a recent deploy that rotated the bank API token to an expired version (v6 instead of v7). This started at 09:06:05, causing 5xx errors, and propagated to orders and gateway as they call payments. The service graph and anomaly timeline confirm payments is the origin.

_Cost: 31796 tokens, 19 model calls, 10 tool calls, ₹0.4358, 9.1s_