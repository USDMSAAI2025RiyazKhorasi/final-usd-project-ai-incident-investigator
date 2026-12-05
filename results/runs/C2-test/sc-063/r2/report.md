# Preliminary investigation report: C2-sc-063-r2

**Root cause:** credential failure in **payments**. The most recent release d-483 rotated the bank API credential to vault://bank/token/v6, which may be invalid or rejected by the bank, causing the 5xx surge in payments.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.78

## Hypotheses (ranked)
1. credential_failure in payments (h4): The most recent release d-483 rotated the bank API credential to vault://bank/token/v6, which may be invalid or rejected by the bank, causing the 5xx surge in payments.
2. dependency_unavailable in payments (h1): payments is failing because its downstream dependency (bank) is unreachable or timing out, causing the 5xx surge.
3. dependency_unavailable in orders (h2): orders error rate rose after payments because it calls payments and is now receiving errors/timeouts from it, making it a secondary symptom rather than the root cause.

## Evidence
- **e1** (logs, supports h1, verifier: IRRELEVANT): The service graph shows payments depends on bank and is called by orders. _[get_service_graph c4]_
- **e2** (logs, supports h1, verifier: CONTRADICTS): payments logs show 9x ERROR first 09:06:10 last 09:07:05: charge failed: 401 Unauthorized from bank gateway (expired token). _[search_logs c5]_
- **e3** (logs, supports h1, verifier: CONTRADICTS): payments error logs confirm 9x ERROR first 09:06:10 last 09:07:05: charge failed: 401 Unauthorized from bank gateway (expired token). _[search_logs c6]_
- **e4** (metrics, supports h1, verifier: INSUFFICIENT): At 09:06:05 payments error_rate went up to 0.802 (normal 0.002), at 09:06:10 orders error_rate went up to 0.450 (normal 0.014), and at 09:06:30 gateway error_rate went up to 0.243 (normal 0.003), confirming payments departed first. _[scan_anomalies c8]_
- **e5** (metrics, supports h1, usable): payments error_rate reached 0.802 (max 0.804, min 0.000), confirming a severe error surge starting at 09:06:05. _[query_metrics c9]_
- **e6** (metrics, contradicts h1, verifier: IRRELEVANT): payments latency_p95 showed no sustained departure (max 0.190, min 0.149, normal 0.168), indicating the failure is not a latency spike but rather a connection or availability issue. _[query_metrics c10]_
- **e7** (metrics, contradicts h1, usable): payments dependency_up remained 1.00 with no sustained departure (max 1.00, min 1.00, normal 1.00), so the bank dependency is not marked down in this metric, suggesting the issue may be connection exhaustion or timeout rather than a full dependency outage. _[query_metrics c11]_
- **e8** (changes, supports h1, verifier: IRRELEVANT): The service graph shows payments calls no other service and depends on bank, confirming a downstream dependency failure in payments is plausible. _[get_service_graph c12]_
- **e9** (changes, supports h1, verifier: INSUFFICIENT): The most recent payments release d-483 at 2026-10-19 09:05:58 is an ops change rotating bank API credentials. _[list_deploys c13]_
- **e10** (changes, supports h1, verifier: CONTRADICTS): The diff for commit 5174884d20 changes bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which could cause a credential failure with the bank. _[get_commit_diff c14]_
- **e11** (changes, contradicts h1, values not found in raw result: ['3', '2026', '10']): The older release d-3c2 at 2026-10-17 01:05:00 only bumps dependencies in requirements.txt with no bank or connection pool changes. _[get_commit_diff c15]_
- **e12** (changes, supports h4, values not found in raw result: ['483']): The diff of release d-483 (commit 5174884d20) shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml, which is a credential reference change in payments. _[get_commit_diff c17]_
- **e13** (changes, supports h4, usable): Runbook credential-errors#15 states to roll back the release that changed the credential reference, and credential-errors#14 notes likely causes include an expired or wrong credential after a credential rotation release. _[search_runbooks c18]_
- **e14** (logs, contradicts h1, values not found in raw result: ['09', '06', '10']): The service graph shows payments depends on bank and is called by orders, but no log lines were returned for payments in the 09:06:10 to 09:07:05 window or for 401 Unauthorized bank gateway patterns. _[get_service_graph c19]_
- **e15** (logs, contradicts h4, values not found in raw result: ['401']): No ALL+ log lines for payments matching the 09:06:10 to 09:07:05 window were found, so the raw bank gateway response logs for that window are unavailable to confirm whether the 401 Unauthorized is due to an expired token or a missing/invalid token. _[search_logs c20]_
- **e16** (logs, contradicts h1, usable): The payments log shows 9x ERROR from 09:06:10 to 09:07:05 with the exact text 'charge failed: 401 Unauthorized from bank gateway (expired token)', which indicates a credential issue rather than a generic dependency unavailability. _[search_logs c24]_
- **e17** (logs, supports h4, usable): The same 9x ERROR lines from 09:06:10 to 09:07:05 state 'charge failed: 401 Unauthorized from bank gateway (expired token)', directly supporting the hypothesis that the bank API credential rotation to vault://bank/token/v6 caused the 5xx surge. _[search_logs c24]_
- **e18** (changes, supports h4, usable): Release d-483 (2026-10-19 09:05:58) in payments is described as 'ops: rotate bank API credentials' with commit 5174884d20 by dev.patel, which aligns with the hypothesis that a credential rotation to vault://bank/token/v6 may have caused the 5xx surge. _[list_deploys c25]_
- **e19** (changes, supports h1, verifier: INSUFFICIENT): The same release d-483 in payments at 2026-10-19 09:05:58 is the only recent release in the 72-hour window that touches payments, making a dependency_unavailable in payments plausible as the root cause of the 5xx surge. _[list_deploys c25]_

## Proposed action
rollback **payments** {'to_deploy': 'd-3c2'} - status awaiting_approval, expires 09:17:26 UTC, needs role `approver`

## Summary
The evidence directly links the 5xx surge to a credential rotation in release d-483 and confirms expired token errors in the payments logs, while the dependency_unavailable hypothesis is contradicted by the specific 401 Unauthorized log text and the unchanged dependency_up metric. The error propagation to orders and gateway is a secondary effect of the payments failure.

_Cost: 75542 tokens, 56 model calls, 25 tool calls, ₹1.0738, 36.9s_