# Preliminary investigation report: C0-sc-064-r3

**Root cause:** credential failure in **payments**. The payments service deployed a commit that rotated bank API credentials to an expired token (vault://bank/token/v6), causing 401 Unauthorized errors from the bank gateway starting at 16:29:25 UTC.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 4.00, calibrated 0.80

## Hypotheses (ranked)
1. credential_failure in payments (h1): The payments service deployed a commit that rotated bank API credentials to an expired token (vault://bank/token/v6), causing 401 Unauthorized errors from the bank gateway starting at 16:29:25 UTC.
2. config_change in payments (h2): The same deploy changed a configuration value (bank_token_ref), which is a config change that broke the service by pointing to an invalid secret.

## Evidence
- **e1** (single, supports h1, usable): payments error_rate departed from normal 0.002 to 0.302 at 16:29:25 UTC, before the alert at 16:30:05 UTC. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): payments logs show 12x ERROR 'charge failed: 401 Unauthorized from bank gateway (expired token)' from 16:29:25 to 16:30:30. _[search_logs c5]_
- **e3** (single, supports h1, usable): payments release d-1b7 at 2026-10-19 16:29:17 UTC by dev.patel with message 'ops: rotate bank API credentials' is the only deploy within the incident window. _[list_deploys c6]_
- **e4** (single, supports h1, usable): Commit 88e6dacc49 diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6, confirming the credential was rolled back to an expired version. _[get_commit_diff c7]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e1f'} - status awaiting_approval, expires 09:13:16 UTC, needs role `approver`

## Summary
The payments service began returning 5xx errors at 16:29:25 UTC due to a credential failure after a deploy at 16:29:17 UTC changed the bank API token reference to an expired version (vault://bank/token/v6). The alert on payments is a direct symptom of this root cause. Gateway and orders errors are secondary effects from calling the failing payments service.

_Cost: 13745 tokens, 9 model calls, 7 tool calls, ₹0.1832, 5.3s_