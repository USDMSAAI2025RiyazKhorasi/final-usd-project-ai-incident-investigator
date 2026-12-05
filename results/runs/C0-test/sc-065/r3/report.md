# Preliminary investigation report: C0-sc-065-r3

**Root cause:** credential failure in **payments**. A recent credential rotation changed the bank token reference to v6, which the bank rejected with 401 Unauthorized, causing payments to fail and orders to error.

**Gate:** pass  |  confidence: stated 0.98, agreement n/a, evidence margin 5.00, calibrated 0.81

## Hypotheses (ranked)
1. credential_failure in payments (h1): A recent credential rotation changed the bank token reference to v6, which the bank rejected with 401 Unauthorized, causing payments to fail and orders to error.
2. config_change in payments (h2): The commit changed a config value (bank_token_ref), which is a config change that broke the service.
3. dependency_unavailable in orders (h3): Orders could be seen as failing because it calls payments, but the root cause is upstream in payments, not orders itself.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments error_rate went up at 23:50:55, the earliest departure before orders at 23:51:05 and gateway at 23:51:20. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): list_deploys showed the most recent payments release d-e92 at 2026-10-19 23:50:47 with message 'ops: rotate bank API credentials', just before the anomaly. _[list_deploys c7]_
- **e3** (single, supports h1, usable): get_commit_diff showed the commit changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml. _[get_commit_diff c8]_
- **e4** (single, supports h1, usable): search_logs for payments ERROR with query bank found 15x ERROR from 23:50:55 to 23:52:15 with pattern 'upstream bank responded 401 Unauthorized; credential rejected'. _[search_logs c9]_
- **e5** (single, supports h1, usable): get_alert confirmed the HighErrorRate alert on orders fired at 23:51:46 UTC with orders 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e6** (single, contradicts h2, usable): query_metrics for orders error_rate showed it departed at 23:51:05, later than payments at 23:50:55, confirming orders is a downstream symptom. _[query_metrics c10]_

## Proposed action
rollback **payments** {'to_deploy': 'd-cf7'} - status awaiting_approval, expires 09:13:44 UTC, needs role `approver`

## Summary
The root cause is a credential failure in the payments service. A release at 23:50:47 rotated the bank API token to v6, which the bank rejected with 401 Unauthorized starting at 23:50:55. This caused payments error_rate to spike, which in turn caused orders to error because orders calls payments. The orders alert is a downstream symptom.

_Cost: 18849 tokens, 12 model calls, 10 tool calls, ₹0.2468, 8.2s_