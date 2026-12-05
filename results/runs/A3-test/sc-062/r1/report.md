# Preliminary investigation report: A3-sc-062-r1

**Root cause:** credential failure in **payments**. payments started failing at 02:26:45 because its external bank API returned 401 Unauthorized due to a rejected credential, causing the 5xx surge and downstream errors in orders and gateway

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.76

## Hypotheses (ranked)
1. credential_failure in payments (h4): payments started failing at 02:26:45 because its external bank API returned 401 Unauthorized due to a rejected credential, causing the 5xx surge and downstream errors in orders and gateway
2. dependency_unavailable in payments (h1): payments started failing at 02:26:45 because its external bank dependency became unreachable or slow, causing the 5xx surge.
3. dependency_unavailable in orders (h2): orders error rate rose at 02:27:05 as a downstream effect of payments failing, since orders calls payments and propagates those errors.

## Evidence
- **e1** (logs, contradicts h1, usable): payments logs show 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected, which is a credential_failure, not dependency_unavailable _[search_logs c5]_
- **e2** (logs, supports h2, usable): orders logs show 3x WARN first 02:27:15 last 02:27:45: retrying payments request after 5xx, confirming downstream error propagation from payments after 02:26:45 _[search_logs c6]_
- **e3** (logs, supports h3, usable): gateway logs show 5x WARN first 02:27:15 last 02:27:50: retrying orders request after 5xx, confirming downstream error propagation from orders after 02:27:15 _[search_logs c7]_
- **e4** (metrics, supports h1, usable): payments error_rate departed from normal (up) at 02:26:45 with a spike to 0.278, from a normal of 0.002. _[query_metrics c11]_
- **e5** (metrics, contradicts h4, usable): payments dependency_up (c9) remained at 1.00 with no sustained departure from normal, contradicting a credential_failure or external bank unavailability as the cause of the 02:26:45 error surge. _[query_metrics c11]_
- **e6** (metrics, supports h2, usable): orders error_rate departed from normal (up) at 02:27:05 with a spike to 0.149, from a normal of 0.002, consistent with downstream propagation from payments. _[query_metrics c12]_
- **e7** (metrics, supports h3, usable): gateway error_rate departed from normal (up) at 02:27:10 with a spike to 0.079, from a normal of 0.003, consistent with downstream propagation from orders. _[query_metrics c13]_
- **e8** (changes, supports h1, usable): A payments release occurred at 2026-10-19 02:26:38 with commit 4ebcd101f3 by r.iyer titled 'ops: rotate bank API credentials', which is just before the incident start at 02:26:45. _[list_deploys c15]_
- **e9** (changes, supports h1, usable): The diff for commit 4ebcd101f3 shows config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 in payments. _[get_commit_diff c16]_
- **e10** (changes, supports h4, usable): The same payments release at 2026-10-19 02:26:38 with commit 4ebcd101f3 by r.iyer titled 'ops: rotate bank API credentials' aligns with the 02:26:45 incident start time in h4. _[list_deploys c15]_
- **e11** (changes, contradicts h5, usable): The orders release at 2026-10-19 02:26:00 is not present; the only orders release in the last 72 hours is at 2026-10-16 23:24:00 with commit 3489c09c38 by asha.k which only bumped dependencies in requirements.txt, and the gateway release is at 2026-10-16 18:24:00 with no relevant changes. _[get_commit_diff c17]_
- **e12** (changes, contradicts h2, usable): The orders release at 2026-10-19 02:26:00 is not present; the only orders release in the last 72 hours is at 2026-10-16 23:24:00 with commit 3489c09c38 by asha.k which only bumped dependencies in requirements.txt, so orders did not have a code or config change causing the failure. _[list_deploys c15]_
- **e13** (changes, contradicts h3, usable): The gateway release at 2026-10-19 02:26:00 is not present; the only gateway release in the last 72 hours is at 2026-10-16 18:24:00 with commit 94e2dcdd88 by r.iyer which only bumped dependencies, so gateway did not have a code or config change causing the failure. _[list_deploys c15]_
- **e14** (changes, supports h1, usable): The service graph shows payments depends on bank and is called by orders, confirming a bank dependency_unavailable could cause the 02:26:45 payments failure and downstream errors. _[get_alert c1]_
- **e15** (changes, supports h4, usable): The commit diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 at 2026-10-19 02:26:38, which is 17 seconds before the 02:26:45 failure, consistent with a credential_failure causing 401 errors. _[get_service_graph c2]_
- **e16** (changes, contradicts h5, usable): The commit diff shows the bank_token_ref was rolled back to v6, and the runbook evidence c19 shows bank dependency_up remained at 1.00, contradicting the claim that an internal code change caused the failure while the bank was normal. _[scan_anomalies c3]_
- **e17** (logs, supports h4, usable): 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected _[search_logs c21]_
- **e18** (logs, contradicts h1, usable): 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected contradicts the claim that the bank dependency became unreachable or slow _[search_logs c21]_
- **e19** (logs, contradicts h5, usable): 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected contradicts the claim that bank dependency_up remained normal at 1.00 and that an internal code or configuration change caused the failure _[search_logs c21]_
- **e20** (logs, contradicts h4, usable): No ALL+ log lines for payments matching '02:26:30..02:27:00' means the complete log content from 02:26:30 to 02:27:00 was not retrievable to verify exact correlation with the new token reference deployment _[search_logs c22]_
- **e21** (logs, supports h4, usable): 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected _[search_logs c23]_
- **e22** (logs, contradicts h1, usable): The payments ALL+ logs show 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected, which contradicts the claim that payments failed due to dependency_unavailable. _[search_logs c25]_
- **e23** (logs, supports h4, usable): The payments ALL+ logs show 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected, directly supporting the credential_failure hypothesis in payments. _[search_logs c25]_
- **e24** (logs, contradicts h5, usable): The payments ALL+ logs show explicit 401 Unauthorized errors with credential rejected at 02:26:45, contradicting the code_change hypothesis that suggested an internal code or configuration change caused the failure while the bank dependency remained normal. _[search_logs c25]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e09'} - status awaiting_approval, expires 09:25:47 UTC, needs role `approver`

## Summary
The 401 Unauthorized errors with credential rejected in the payments logs directly support a credential_failure in payments caused by the rolled-back bank token reference in the release at 02:26:38. The downstream errors in orders and gateway are explained as propagation from this root cause, and the h1 dependency_unavailable hypothesis is contradicted by the explicit credential rejection evidence.

_Cost: 61221 tokens, 35 model calls, 25 tool calls, ₹0.8628, 22.6s_