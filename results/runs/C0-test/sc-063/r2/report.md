# Preliminary investigation report: C0-sc-063-r2

**Root cause:** credential failure in **payments**. The payments service's bank API credentials were rotated to an invalid token version (vault://bank/token/v6), causing 401 Unauthorized errors from the bank gateway.

**Gate:** pass  |  confidence: stated 0.98, agreement n/a, evidence margin 8.00, calibrated 0.82

## Hypotheses (ranked)
1. credential_failure in payments (h1): The payments service's bank API credentials were rotated to an invalid token version (vault://bank/token/v6), causing 401 Unauthorized errors from the bank gateway.
2. code_change in orders (h2): The orders service was deployed with a fix for empty cart that could have caused downstream errors, but the error pattern and timing point to payments credentials.
3. config_change in gateway (h3): The gateway was deployed with a fix for empty cart, but its error_rate increase is a downstream symptom of payments failures, not the root cause.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on payments fired at 09:06:38 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate went up at 09:06:05 (normal 0.002, now 0.802), followed by orders at 09:06:10 and gateway at 09:06:30, showing payments as the earliest anomaly. _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): Service graph shows payments is called by orders and depends on bank, with no downstream service calls, making it the root cause candidate. _[get_service_graph c3]_
- **e4** (single, supports h1, usable): payments latency_p95 normal 0.168 now 0.162 with no sustained departure, ruling out slowness as the cause. _[query_metrics c5]_
- **e5** (single, supports h1, usable): payments dependency_up normal 1.00 now 1.00 with no sustained departure, indicating the bank is reachable but credentials are failing. _[query_metrics c6]_
- **e6** (single, supports h1, usable): The most recent payments release d-483 at 2026-10-19 09:05:58 by dev.patel had commit message 'ops: rotate bank API credentials'. _[list_deploys c9]_
- **e7** (single, supports h1, usable): Commit diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6, a credential rotation to a likely invalid version. _[get_commit_diff c10]_
- **e8** (single, supports h1, usable): Log search found 9x ERROR 'charge failed: 401 Unauthorized from bank gateway (expired token)' from 09:06:10 to 09:07:05 in payments. _[search_logs c11]_

## Proposed action
rollback **payments** {'to_deploy': 'd-3c2'} - status awaiting_approval, expires 09:12:43 UTC, needs role `approver`

## Summary
The payments service experienced a sudden spike in 5xx errors starting at 09:06:05 UTC, with no latency or dependency availability issues. The most recent deployment at 09:05:58 rotated bank API credentials to an invalid token version (vault://bank/token/v6), and logs confirm 401 Unauthorized errors from the bank gateway due to an expired token. This is a credential_failure in the payments service.

_Cost: 22594 tokens, 13 model calls, 11 tool calls, ₹0.2967, 7.8s_