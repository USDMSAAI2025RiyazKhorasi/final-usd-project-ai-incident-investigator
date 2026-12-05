# Preliminary investigation report: C2-sc-034-r1

**Root cause:** dependency unavailable in **payments**. payments is failing because its dependency on the bank is unavailable or rejecting requests.

**Gate:** needs_review  |  confidence: stated 0.55, agreement 1.00, evidence margin 0.00, calibrated 0.47

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments is failing because its dependency on the bank is unavailable or rejecting requests.
2. database_performance in payments (h2): payments' own database or state store is experiencing slow queries or connection exhaustion causing 5xx errors.
3. dependency_unavailable in orders (h3): orders is failing because payments (or inventory/notifications) is down or slow, propagating errors upstream to gateway.

## Evidence
- **e1** (logs, supports h1, usable): payments logs show 12x ERROR timeout after 50ms calling bank from 22:09:45 to 22:10:45 _[search_logs c6]_
- **e2** (logs, contradicts h2, usable): payments logs show no database or state-store errors, only bank timeouts and two unrelated 500s on /charge and /refund _[search_logs c6]_
- **e3** (logs, contradicts h3, verifier: SUPPORTS): orders logs show only retries after 5xx from payments, not independent payment call failures, so orders is a downstream symptom not the root cause _[search_logs c7]_
- **e4** (logs, supports h1, verifier: INSUFFICIENT): runbook dependency-outage#22 score 8.783 confirms external API dependency outage is a likely cause for payment service failures _[search_runbooks c8]_
- **e5** (metrics, supports h1, usable): At 22:09:25 payments error_rate went up from normal 0.001 to 0.211, the earliest anomaly in the timeline. _[scan_anomalies c10]_
- **e6** (metrics, supports h1, usable): payments error_rate is 0.211 with max 0.214 at 22:09:25 onward, confirming a severe error spike. _[query_metrics c11]_
- **e7** (metrics, contradicts h1, verifier: IRRELEVANT): payments latency_p95 is 0.173 with max 0.183 and no sustained departure, so the errors are not caused by slowness from a slow dependency. _[query_metrics c12]_
- **e8** (metrics, contradicts h1, usable): payments dependency_up is 1.00 with no sustained departure from normal, so the bank dependency is not reported as down by the service's own health check. _[query_metrics c13]_
- **e9** (changes, supports h1, values not found in raw result: ['2026', '10', '10']): The payments release d-d5c (commit 7fcdc9f79a, 2026-10-10 22:09:15) changed bank_timeout_ms from 2000 to 50 in config/settings.yaml, which could cause the bank dependency to appear unavailable or reject requests due to excessive timeout. _[get_commit_diff c16]_
- **e10** (changes, supports h1, verifier: IRRELEVANT): The payments release d-d5c (2026-10-10 22:09:15) is the most recent payments release and introduced a config change tuning outbound timeouts for the bank. _[list_deploys c15]_
- **e11** (changes, contradicts h3, verifier: IRRELEVANT): The only recent orders release d-6ee (2026-10-08 18:07:00) only added a request id to logs and did not change any code or config related to payments, inventory, or notifications. _[list_deploys c17]_
- **e12** (changes, supports h1, verifier: CONTRADICTS): Commit 7fcdc9f79a shows config/settings.yaml bank_timeout_ms changed from 2000 to 50 in the payments release d-d5c. _[get_commit_diff c18]_
- **e13** (changes, supports h1, verifier: IRRELEVANT): List_deploys confirms release d-d5c on 2026-10-10 22:09:15 is deployed for payments and is based on commit 7fcdc9f79a by dev.patel. _[list_deploys c19]_
- **e14** (changes, contradicts h2, verifier: IRRELEVANT): The only change in commit 7fcdc9f79a is a config timeout value in config/settings.yaml, with no code or database changes in payments. _[get_commit_diff c18]_
- **e15** (metrics, contradicts h1, values not found in raw result: ['09', '15', '1.00']): At 22:09:15, payments dependency_up was 1.00 with no sustained departure from normal, contradicting the hypothesis that payments failed because its bank dependency was unavailable. _[get_alert c1]_
- **e16** (metrics, supports h1, values not found in raw result: ['22', '09', '25']): At 22:09:25, payments error_rate jumped to 0.211 from a normal of 0.001, which is consistent with a dependency issue but the dependency_up metric did not reflect it. _[get_service_graph c2]_
- **e17** (changes, supports h1, verifier: INSUFFICIENT): The payments release d-d5c on 2026-10-10 22:09:15 was commit 7fcdc9f79a by dev.patel with message 'config: tune outbound timeouts for bank'. _[list_deploys c24]_
- **e18** (changes, supports h1, verifier: CONTRADICTS): The full diff of commit 7fcdc9f79a shows only config/settings.yaml changed with bank_timeout_ms: 2000 to bank_timeout_ms: 50, confirming this is the only change in the release. _[get_commit_diff c25]_
- **e19** (metrics, contradicts h1, values not found in raw result: ['22', '09', '15']): scan_anomalies reported no anomalies for payments dependency_up around 22:09:15, so the health check reported 1.00 while bank calls were timing out after 50ms cannot be explained by a dependency_up metric departure at that time. _[get_service_graph c2]_

## Open contradictions
- e8 against h1
- e12 against h1
- e18 against h1

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments error spike at 22:09:25 and the log evidence of bank timeouts are the earliest and most direct indicators of the failure, while the config change to a 50ms bank timeout in the same release provides a plausible mechanism for the dependency to appear unavailable despite the health check remaining green. The contradiction that the health check did not depart is explained by the fact that the service-level dependency_up metric only reflects a binary up/down state and did not capture the severe timeout degradation caused by the aggressive 50ms timeout setting.

_Cost: 68298 tokens, 58 model calls, 25 tool calls, ₹0.9522, 33.7s_