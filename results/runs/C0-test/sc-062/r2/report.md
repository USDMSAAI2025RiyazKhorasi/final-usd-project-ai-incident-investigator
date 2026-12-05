# Preliminary investigation report: C0-sc-062-r2

**Root cause:** credential failure in **payments**. The most recent payments release rotated bank API credentials to an older vault path (v6 instead of v7), causing the bank to reject requests with 401 Unauthorized starting at 02:26:45 UTC.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 5.00, calibrated 0.80

## Hypotheses (ranked)
1. credential_failure in payments (h1): The most recent payments release rotated bank API credentials to an older vault path (v6 instead of v7), causing the bank to reject requests with 401 Unauthorized starting at 02:26:45 UTC.
2. config_change in payments (h2): The config change in release d-1ef that updated the bank_token_ref to vault://bank/token/v6 broke the service by pointing to an invalid credential version.
3. dependency_unavailable in orders (h3): Orders could be seen as failing because it calls payments, but its errors are a downstream symptom of the payments credential failure, not an independent root cause.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on payments fired at 02:27:21 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): At 02:26:45, payments error_rate went up from normal 0.002 to 0.278, before orders at 02:27:05 and gateway at 02:27:10. _[scan_anomalies c3]_
- **e3** (single, supports h1, usable): Commit 4ebcd101f3 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml. _[get_commit_diff c8]_
- **e4** (single, supports h1, usable): 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected. _[search_logs c9]_
- **e5** (single, contradicts h2, usable): Orders error_rate departed at 02:27:05, after payments, and its logs show retrying payments after 5xx, confirming it is a downstream symptom. _[query_metrics c11]_
- **e6** (single, contradicts h2, usable): 3x WARN first 02:27:15 last 02:27:45: retrying payments request after 5xx in orders logs confirms orders is affected by payments failure. _[search_logs c12]_
- **e7** (single, supports h1, usable): Runbook credential-errors#14 states authentication failures with an external API are likely caused by an expired or wrong credential after a credential rotation release. _[search_runbooks c14]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e09'} - status awaiting_approval, expires 09:12:21 UTC, needs role `approver`

## Summary
The root cause is a credential failure in the payments service caused by a config change in the 02:26:38 release that rotated bank API credentials to an older vault path (v6). This produced 401 Unauthorized errors from the bank starting at 02:26:45, which triggered the HighErrorRate alert. Orders and gateway errors are downstream symptoms, as confirmed by their later anomaly times and logs showing retries of the failing payments call.

_Cost: 50982 tokens, 19 model calls, 17 tool calls, ₹0.7112, 37.1s_