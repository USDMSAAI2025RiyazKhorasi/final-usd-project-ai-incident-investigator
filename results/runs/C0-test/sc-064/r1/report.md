# Preliminary investigation report: C0-sc-064-r1

**Root cause:** credential failure in **payments**. The payments service's bank API token was rotated to an expired version (vault://bank/token/v6) in a release at 16:29:17 UTC, causing 401 Unauthorized errors from the bank starting at 16:29:25 UTC.

**Gate:** pass  |  confidence: stated 0.99, agreement n/a, evidence margin 6.00, calibrated 0.82

## Hypotheses (ranked)
1. credential_failure in payments (h1): The payments service's bank API token was rotated to an expired version (vault://bank/token/v6) in a release at 16:29:17 UTC, causing 401 Unauthorized errors from the bank starting at 16:29:25 UTC.
2. code_change in orders (h2): The orders service's error rate rose at 16:29:30, but this is downstream of payments and its own metrics show no database or latency issues, making it a symptom rather than the root cause.
3. config_change in gateway (h3): The gateway error rate rose at 16:29:30, but it is only affected because it calls orders which calls payments, and its own latency and error patterns are consistent with downstream failure.

## Evidence
- **e1** (single, supports h1, usable): The most recent deploy was payments at 2026-10-19 16:29:17 with commit 88e6dacc49 by dev.patel titled 'ops: rotate bank API credentials'. _[list_deploys c12]_
- **e2** (single, supports h1, usable): The commit diff shows config/secrets.ref.yaml changed bank_token_ref from 'vault://bank/token/v7' to 'vault://bank/token/v6'. _[get_commit_diff c13]_
- **e3** (single, supports h1, usable): payments logs show 12x ERROR first 16:29:25 last 16:30:30: 'charge failed: 401 Unauthorized from bank gateway (expired token)'. _[search_logs c14]_
- **e4** (single, supports h1, usable): The alert HighErrorRate on payments fired at 16:30:05 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e5** (single, supports h1, usable): The earliest anomaly was payments error_rate going up at 16:29:25 (normal 0.002, now 0.302), before gateway and orders at 16:29:30. _[scan_anomalies c2]_
- **e6** (single, supports h1, usable): payments dependency_up remained 1.00 throughout, so the bank is reachable but credentials are rejected. _[query_metrics c6]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e1f'} - status awaiting_approval, expires 09:13:00 UTC, needs role `approver`

## Summary
The root cause is a credential failure in the payments service: a release at 16:29:17 rotated the bank API token to an expired version (v6), causing 401 Unauthorized errors from the bank starting at 16:29:25. This explains the high error rate on payments and the subsequent errors on orders and gateway, which are downstream symptoms.

_Cost: 33342 tokens, 17 model calls, 15 tool calls, ₹0.4251, 10.9s_