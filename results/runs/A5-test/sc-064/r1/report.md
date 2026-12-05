# Preliminary investigation report: A5-sc-064-r1

**Root cause:** config change in **payments**. The bank API credentials were rotated in payments release d-1b7 at 16:29:17, causing the bank dependency to become unavailable or reject requests, leading to the 5xx surge at 16:29:25.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 1.00, calibrated 0.70

## Hypotheses (ranked)
1. config_change in payments (h4): The bank API credentials were rotated in payments release d-1b7 at 16:29:17, causing the bank dependency to become unavailable or reject requests, leading to the 5xx surge at 16:29:25.
2. dependency_unavailable in payments (h1): payments started failing because its dependency on the bank became unavailable or unresponsive around 16:29:25.
3. database_performance in payments (h2): payments' own database or state store became slow or locked, causing the 5xx surge at 16:29:25.

## Evidence
- **e1** (metrics, contradicts h1, values not found in raw result: ['1.00']): At 16:29:25 payments error_rate went up to 0.302 while dependency_up remained 1.00 with no sustained departure, contradicting the claim that the bank became unavailable around 16:29:25. _[scan_anomalies c6]_
- **e2** (metrics, contradicts h2, values not found in raw result: ['0.166', '0.137']): At 16:29:25 payments error_rate went up to 0.302 but latency_p95 showed no sustained departure (max 0.166 vs normal 0.137), which is inconsistent with a database performance issue causing a 5xx surge. _[scan_anomalies c6]_
- **e3** (metrics, contradicts h3, verifier: SUPPORTS): At 16:29:25 payments error_rate went up to 0.302 with no sustained departure in latency_p95, CPU, memory, or connection pool usage reported yet, and the error spike is not accompanied by resource exhaustion signals in the available data. _[scan_anomalies c6]_
- **e4** (changes, supports h1, values not found in raw result: ['25']): payments release d-1b7 at 2026-10-19 16:29:17 (commit 88e6dacc49, by dev.patel) performed an ops: rotate bank API credentials change, which is a config change affecting bank connectivity and was deployed just before the incident at 16:29:25. _[list_deploys c11]_
- **e5** (changes, contradicts h2, verifier: IRRELEVANT): no database performance related code or config change was found in the payments release d-1b7 at 2026-10-19 16:29:17. _[list_deploys c11]_
- **e6** (changes, contradicts h3, verifier: IRRELEVANT): no resource exhaustion related change was found in the payments release d-1b7 at 2026-10-19 16:29:17. _[list_deploys c11]_
- **e7** (changes, contradicts h1, verifier: IRRELEVANT): orders release d-1ab at 2026-10-17 11:27:00 only added request id to logs and is unrelated to bank connectivity. _[list_deploys c12]_
- **e8** (changes, contradicts h1, verifier: IRRELEVANT): gateway release d-2cb at 2026-10-17 12:27:00 only fixed empty cart handling and is unrelated to bank connectivity. _[list_deploys c13]_
- **e9** (changes, supports h4, values not found in raw result: ['2026', '10', '19']): The diff of commit 88e6dacc49 shows config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 at 2026-10-19 16:29:17 in the d-1b7 release. _[get_commit_diff c14]_
- **e10** (changes, supports h4, usable): The d-1b7 release for payments occurred at 2026-10-19 16:29:17 with commit 88e6dacc49, matching the credential rotation time in h4. _[list_deploys c15]_
- **e11** (changes, contradicts h1, verifier: IRRELEVANT): The service graph shows payments calls no other service and depends on bank, so a bank dependency failure in payments would be a root cause for payments itself but the graph does not show payments as a downstream caller of another failing service. _[get_service_graph c16]_
- **e12** (metrics, contradicts h1, usable): payments dependency_up remained at 1.00 with no sustained departure from normal, contradicting the claim that the bank became unavailable around 16:29:25. _[query_metrics c19]_
- **e13** (metrics, contradicts h1, verifier: SUPPORTS): payments error_rate went up at 16:29:25 to 0.302 from normal 0.002, but no earlier departure on payments or its dependency was observed before 16:29:25. _[scan_anomalies c18]_
- **e14** (logs, contradicts h1, values not found in raw result: ['1.00']): The payments logs show 12x ERROR from 16:29:25 to 16:30:30 with 'charge failed: 401 Unauthorized from bank gateway (expired token)', which indicates the bank returned 401 due to an expired token rather than the bank being completely unavailable while dependency_up remained 1.00. _[search_logs c22]_
- **e15** (logs, supports h4, values not found in raw result: ['17']): The same log lines show '401 Unauthorized from bank gateway (expired token)' starting at 16:29:25, which aligns with the hypothesis that rotated credentials in release d-1b7 at 16:29:17 caused authentication failures leading to the 5xx surge at 16:29:25. _[search_logs c22]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e1f'} - status awaiting_approval, expires 09:30:26 UTC, needs role `approver`

## Summary
The config change in release d-1b7 rotated the bank API token to an expired version, which directly produced the 401 Unauthorized errors and the subsequent 5xx surge in payments at 16:29:25. This is the only hypothesis with verified supporting evidence and no unresolvable contradictions.

_Cost: 54527 tokens, 44 model calls, 22 tool calls, ₹0.7654, 27.3s_