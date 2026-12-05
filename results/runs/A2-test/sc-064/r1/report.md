# Preliminary investigation report: A2-sc-064-r1

**Root cause:** dependency unavailable in **payments**. payments started failing because its dependency on the bank became unavailable or unresponsive around 16:29:25.

**Gate:** needs_review  |  confidence: stated 0.35, agreement 0.33, evidence margin 0.00, calibrated 0.28

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments started failing because its dependency on the bank became unavailable or unresponsive around 16:29:25.
2. code_change in payments (h4): payments error_rate spiked to 0.302 at 16:29:25 with no corresponding dependency_up failure, no latency increase, and no resource or database performance signal, suggesting a code or configuration change in payments itself caused the 5xx surge.
3. database_performance in payments (h2): payments' own database or state store became slow or locked, causing the 5xx surge at 16:29:25.

## Evidence
- **e1** (logs, supports h1, usable): payments logs show 12x ERROR first 16:29:25 last 16:30:30: charge failed: 401 Unauthorized from bank gateway (expired token) _[search_logs c7]_
- **e2** (logs, contradicts h1, usable): orders logs returned no ALL+ log lines matching 'error timeout', so no downstream error pattern was found in orders to confirm the incident spread from payments. _[search_logs c8]_
- **e3** (metrics, contradicts h1, values not found in raw result: ['1.00']): At 16:29:25 payments error_rate went up to 0.302 (normal 0.002), but at 16:29:25 payments dependency_up was 1.00 with no sustained departure from normal (c13). _[scan_anomalies c10]_
- **e4** (metrics, contradicts h1, values not found in raw result: ['1.00']): payments error_rate departed at 16:29:25 to 0.302, yet dependency_up remained at 1.00 with no sustained departure (c13). _[query_metrics c11]_
- **e5** (metrics, contradicts h2, usable): payments latency_p95 showed no sustained departure from normal (normal 0.137, now 0.152, max 0.166, min 0.120) at 16:29:25. _[query_metrics c12]_
- **e6** (metrics, contradicts h3, usable): The first anomaly at 16:29:25 was payments error_rate, but no resource metrics (cpu, memory, db_pool_in_use) were retrieved to support resource exhaustion, and latency_p95 did not depart (c12). _[scan_anomalies c10]_
- **e7** (changes, supports h1, values not found in raw result: ['25']): The payments release d-1b7 at 2026-10-19 16:29:17 (commit 88e6dacc49 by dev.patel) with message 'ops: rotate bank API credentials' was deployed 8 seconds before the incident at 16:29:25. _[list_deploys c15]_
- **e8** (changes, supports h1, usable): The diff for commit 88e6dacc49 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml, which is a credential change that could cause the bank dependency to become unavailable or reject requests. _[get_commit_diff c16]_
- **e9** (changes, supports h4, values not found in raw result: ['16', '29', '17']): The same diff shows a config/credential change in payments at 16:29:17, and the incident occurred at 16:29:25 with no corresponding dependency_up failure or latency increase, consistent with a code or configuration change in payments itself causing the 5xx surge. _[get_commit_diff c16]_
- **e10** (metrics, contradicts h1, values not found in raw result: ['1.00']): At 16:29:25 payments error_rate went up to 0.302 while payments dependency_up remained at 1.00 with no sustained departure from normal (c20). _[scan_anomalies c19]_
- **e11** (metrics, supports h2, usable): No database or latency signal is shown in the anomaly scan for payments at 16:29:25; only error_rate departed. _[scan_anomalies c19]_
- **e12** (metrics, supports h3, usable): No resource metric (cpu, memory, db_pool_in_use, disk_free) is shown in the anomaly scan for payments at 16:29:25; only error_rate departed. _[scan_anomalies c19]_
- **e13** (metrics, supports h4, usable): At 16:29:25 payments error_rate spiked to 0.302 with no corresponding dependency_up failure, no latency increase, and no resource or database performance signal, suggesting a code or configuration change in payments itself caused the 5xx surge. _[scan_anomalies c19]_
- **e14** (changes, supports h1, values not found in raw result: ['1', '2026', '10']): The d-1b7 release at 2026-10-19 16:29:17 in payments changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml, which is a dependency_unavailable change in payments. _[get_service_graph c2]_
- **e15** (changes, supports h1, values not found in raw result: ['72', '29', '25']): The d-1b7 release is the only payments release in the last 72 hours before the incident at 16:29:25, and it occurred at 2026-10-19 16:29:17, just 8 seconds before the error spike. _[get_alert c1]_
- **e16** (metrics, contradicts h1, values not found in raw result: ['17']): payments dependency_up was normal at 1.00 with no sustained departure from normal around 16:29:17 to 16:30:00, contradicting the claim that the bank became unavailable at 16:29:25. _[query_metrics c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The evidence points to a credential change in the d-1b7 release causing 401 errors from the bank, but the root cause category is ambiguous between dependency_unavailable and credential_failure because the bank remained reachable. We need confirmation of the exact token state and bank response to resolve the category and close the contradictions.

_Cost: 55931 tokens, 38 model calls, 25 tool calls, ₹0.7809, 24.2s_