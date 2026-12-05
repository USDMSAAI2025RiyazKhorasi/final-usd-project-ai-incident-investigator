# Preliminary investigation report: C0-sc-065-r1

**Root cause:** credential failure in **payments**. A release at 23:50:47 rotated the bank API token reference to an invalid vault path (v6), causing the bank to reject all payment requests with 401 Unauthorized.

**Gate:** pass  |  confidence: stated 0.99, agreement n/a, evidence margin 6.00, calibrated 0.82

## Hypotheses (ranked)
1. credential_failure in payments (h1): A release at 23:50:47 rotated the bank API token reference to an invalid vault path (v6), causing the bank to reject all payment requests with 401 Unauthorized.
2. dependency_unavailable in orders (h2): orders could be seen as failing because it calls payments, but the actual root cause is the payments credential failure.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments error_rate went up at 23:50:55, the earliest departure, before orders at 23:51:05 and gateway at 23:51:20. _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): get_service_graph showed orders calls payments, so orders errors are a downstream symptom of the payments failure. _[get_service_graph c2]_
- **e3** (single, supports h1, usable): query_metrics for payments error_rate showed normal 0.002 now 0.302, departed up at 23:50:55. _[query_metrics c3]_
- **e4** (single, supports h1, usable): list_deploys showed a payments release d-e92 at 2026-10-19 23:50:47 with commit 2eb80a6d90 by dev.patel: ops: rotate bank API credentials. _[list_deploys c10]_
- **e5** (single, supports h1, usable): get_commit_diff for 2eb80a6d90 showed config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6. _[get_commit_diff c11]_
- **e6** (single, supports h1, usable): search_logs for payments ERROR with query bank showed 15x ERROR first 23:50:55 last 23:52:15: upstream bank responded 401 Unauthorized; credential rejected. _[search_logs c12]_

## Proposed action
rollback **payments** {'to_deploy': 'd-cf7'} - status awaiting_approval, expires 09:13:24 UTC, needs role `approver`

## Summary
The earliest anomaly is payments error_rate at 23:50:55, caused by a deploy at 23:50:47 that rotated the bank API token to an invalid vault path (v6). This credential failure produced 401 errors from the bank, which cascaded to orders and gateway. All other metrics for payments remain normal, ruling out resource exhaustion or database performance issues.

_Cost: 25420 tokens, 14 model calls, 12 tool calls, ₹0.3314, 8.1s_