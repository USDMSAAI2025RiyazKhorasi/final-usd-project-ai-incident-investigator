# Preliminary investigation report: C0-sc-065-r2

**Root cause:** config change in **payments**. The payments service's bank API credentials were rotated to the wrong version (v6 instead of v7) in release d-e92 at 23:50:47, causing 401 Unauthorized errors and a spike in its error rate at 23:50:55.

**Gate:** pass  |  confidence: stated 0.98, agreement n/a, evidence margin 5.00, calibrated 0.81

## Hypotheses (ranked)
1. config_change in payments (h1): The payments service's bank API credentials were rotated to the wrong version (v6 instead of v7) in release d-e92 at 23:50:47, causing 401 Unauthorized errors and a spike in its error rate at 23:50:55.
2. dependency_unavailable in orders (h2): Orders could be considered the root cause if one misinterprets the alert location, but it is only a symptom of the payments failure.
3. dependency_unavailable in gateway (h3): Gateway error rate rose after orders because it calls orders, which in turn calls the failing payments service.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments error_rate went up at 23:50:55, the earliest departure, before orders at 23:51:05 and gateway at 23:51:20. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): search_logs for payments ERROR level found 15x 'upstream bank responded 401 Unauthorized; credential rejected' from 23:50:55 to 23:52:15. _[search_logs c12]_
- **e3** (single, supports h1, usable): list_deploys showed payments release d-e92 at 2026-10-19 23:50:47 by dev.patel with message 'ops: rotate bank API credentials', just before the error spike. _[list_deploys c13]_
- **e4** (single, supports h1, usable): get_commit_diff for sha 2eb80a6d90 showed config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6. _[get_commit_diff c14]_
- **e5** (single, contradicts h2, usable): get_alert showed the alert fired on orders at 23:51:46, but the actual problem started in payments at 23:50:55. _[get_alert c1]_
- **e6** (single, contradicts h3, usable): search_logs for notifications showed no 401 errors and its error_rate remained near normal (0.002 to 0.003), indicating the issue is isolated to payments. _[query_metrics c11]_

## Proposed action
rollback **payments** {'to_deploy': 'd-cf7'} - status awaiting_approval, expires 09:13:36 UTC, needs role `approver`

## Summary
The root cause is a config_change in the payments service: release d-e92 rotated the bank API token to the wrong version (v6 instead of v7), causing 401 Unauthorized errors starting at 23:50:55. This is the earliest anomaly and directly explains the subsequent error rate spikes in orders and gateway, which are merely symptoms of the failing downstream dependency.

_Cost: 35479 tokens, 18 model calls, 15 tool calls, ₹0.4484, 12.2s_