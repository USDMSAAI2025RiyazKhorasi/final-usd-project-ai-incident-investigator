# Preliminary investigation report: C2-sc-062-r3

**Root cause:** credential failure in **payments**. The payments service began failing at 02:26:45 because its credentials for the bank API were rejected (401 Unauthorized), causing a spike in its 5xx error rate and downstream propagation to orders and gateway.

**Gate:** needs_review  |  confidence: stated 0.92, agreement 1.00, evidence margin 0.00, calibrated 0.60

## Hypotheses (ranked)
1. credential_failure in payments (h4): The payments service began failing at 02:26:45 because its credentials for the bank API were rejected (401 Unauthorized), causing a spike in its 5xx error rate and downstream propagation to orders and gateway.
2. dependency_unavailable in payments (h1): payments began failing at 02:26:45 because the bank API became unreachable or slow, causing a spike in its 5xx error rate.
3. dependency_unavailable in orders (h2): orders error rate rose at 02:27:05 as a downstream effect of payments failing, because orders calls payments and propagates those errors.

## Evidence
- **e1** (logs, supports h1, verifier: CONTRADICTS): payments logs show 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected _[search_logs c5]_
- **e2** (logs, contradicts h1, usable): runbook credential-errors#12 and #13 state that 401 Unauthorized on the bank API is caused by expired or rejected tokens/credentials, not by the bank API being unreachable or slow _[search_runbooks c6]_
- **e3** (logs, supports h1, verifier: CONTRADICTS): payments logs again show 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected _[search_logs c7]_
- **e4** (metrics, supports h1, usable): At 02:26:45 payments error_rate went up from normal 0.002 to 0.278, which is the earliest anomaly and matches h1's claim. _[scan_anomalies c8]_
- **e5** (metrics, supports h2, verifier: CONTRADICTS): At 02:27:05 orders error_rate went up from normal 0.002 to 0.149, which is 20 seconds after payments and matches the downstream propagation in h2. _[scan_anomalies c8]_
- **e6** (metrics, supports h2, verifier: CONTRADICTS): The service graph shows orders calls payments, so errors in payments can propagate to orders, supporting h2's claim that orders error rate rose as a downstream effect. _[get_service_graph c9]_
- **e7** (metrics, supports h1, usable): payments error_rate is now 0.278 with max 0.278 and departed at 02:26:45, confirming the spike described in h1. _[query_metrics c10]_
- **e8** (metrics, contradicts h1, verifier: IRRELEVANT): payments latency_p95 normal 0.136 now 0.133 with max 0.160 and no sustained departure, contradicting a latency-based root cause in h1 but not the error-based claim. _[query_metrics c11]_
- **e9** (metrics, supports h2, usable): orders error_rate is now 0.149 with max 0.151 and departed at 02:27:05, matching the propagation timeline in h2. _[query_metrics c12]_
- **e10** (changes, contradicts h1, usable): The only payments release before the incident was at 2026-10-19 02:26:38 (d-1ef), not earlier, and it was a credential rotation, not a generic dependency outage. _[list_deploys c13]_
- **e11** (changes, supports h4, values not found in raw result: ['2026', '19', '02']): Commit 4ebcd101f3 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 at 2026-10-19 02:26:38, a config change that could cause credential rejection at 02:26:45. _[get_commit_diff c14]_
- **e12** (changes, contradicts h1, values not found in raw result: ['45']): Orders had no release between 2026-10-16 23:24:00 and the incident at 02:26:45, so a code or config change in orders cannot explain the error spike. _[list_deploys c15]_
- **e13** (changes, contradicts h1, values not found in raw result: ['45']): Gateway had no release between 2026-10-16 18:24:00 and the incident at 02:26:45, so a code or config change in gateway cannot explain the error spike. _[list_deploys c16]_
- **e14** (changes, supports h4, values not found in raw result: ['2026', '19', '02']): The commit diff for d-1ef (2026-10-19 02:26:38 payments release) shows config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which aligns with the 02:26:45 failure time and the credential_failure hypothesis. _[get_commit_diff c18]_
- **e15** (changes, contradicts h1, verifier: IRRELEVANT): The service graph shows payments depends on bank and is called by orders, but the graph does not indicate any external bank API unavailability; instead, the diff points to a credential change, making dependency_unavailable less likely than credential_failure. _[get_service_graph c19]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The evidence points to a credential rotation in the payments release at 02:26:38 causing 401 rejections at 02:26:45, and the downstream error spikes in orders and gateway are explained as propagation effects rather than independent root causes.

_Cost: 48685 tokens, 38 model calls, 19 tool calls, ₹0.6834, 21.0s_