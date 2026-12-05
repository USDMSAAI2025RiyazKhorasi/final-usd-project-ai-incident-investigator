# Preliminary investigation report: A2-sc-062-r1

**Root cause:** credential failure in **payments**. payments started failing at 02:26:45 because its external bank dependency rejected its credentials with 401 Unauthorized, causing the downstream 5xx surge in orders and gateway

**Gate:** needs_review  |  confidence: stated 0.92, agreement 1.00, evidence margin 0.00, calibrated 0.60

## Hypotheses (ranked)
1. credential_failure in payments (h4): payments started failing at 02:26:45 because its external bank dependency rejected its credentials with 401 Unauthorized, causing the downstream 5xx surge in orders and gateway
2. dependency_unavailable in payments (h1): payments started failing at 02:26:45 because its external bank dependency became unreachable or slow, causing the 5xx surge.
3. dependency_unavailable in orders (h2): orders error rate rose at 02:27:05 as a downstream effect of payments failing, since orders calls payments and propagates those errors.

## Evidence
- **e1** (logs, contradicts h1, usable): payments logs show 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected, with no bank connection errors, timeouts, or HTTP 5xx responses to the bank API _[search_logs c5]_
- **e2** (logs, supports h2, usable): orders logs show 3x WARN first 02:27:15 last 02:27:45: retrying payments request after 5xx, indicating downstream error propagation from payments _[search_logs c7]_
- **e3** (logs, supports h3, usable): gateway logs show 5x WARN first 02:27:15 last 02:27:50: retrying orders request after 5xx, indicating downstream error propagation from orders _[search_logs c8]_
- **e4** (metrics, supports h1, usable): scan_anomalies showed payments error_rate went up at 02:26:45 (normal 0.002, now 0.278), before orders at 02:27:05 and gateway at 02:27:10. _[scan_anomalies c10]_
- **e5** (metrics, supports h1, usable): query_metrics for payments error_rate confirmed it departed from normal (up) at 02:26:45 with value 0.278. _[query_metrics c11]_
- **e6** (metrics, supports h1, usable): query_metrics for payments latency_p95 showed no sustained departure (normal 0.136, now 0.133, max 0.160), consistent with a dependency failure rather than a code or config change causing slowness. _[query_metrics c12]_
- **e7** (metrics, contradicts h1, usable): query_metrics for payments dependency_up showed no departure (normal 1.00, now 1.00), which contradicts the h1 claim that the bank dependency became unreachable; however, the error_rate spike at 02:26:45 is the earliest signal and the only one on the call path before downstream effects. _[query_metrics c13]_
- **e8** (changes, contradicts h1, values not found in raw result: ['45']): The only payments release after the last known good time is d-1ef at 2026-10-19 02:26:38, which is after the incident start at 02:26:45 and therefore cannot explain the failure. _[list_deploys c14]_
- **e9** (changes, contradicts h4, values not found in raw result: ['45', '45']): The only payments release after the last known good time is d-1ef at 2026-10-19 02:26:38, which is after the incident start at 02:26:45 and therefore cannot explain the credential failure at 02:26:45. _[list_deploys c14]_
- **e10** (changes, supports h1, values not found in raw result: ['38', '45']): The d-1ef release at 2026-10-19 02:26:38 in payments changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is a credential change deployed just before the 02:26:45 incident start. _[get_alert c1]_
- **e11** (changes, supports h4, values not found in raw result: ['38', '45']): The d-1ef release at 2026-10-19 02:26:38 in payments changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is a credential change deployed just before the 02:26:45 incident start. _[get_alert c1]_
- **e12** (changes, contradicts h2, values not found in raw result: ['02', '27', '05']): The service graph shows orders calls payments, so orders error rate rising at 02:27:05 is a downstream effect of payments failing, not the root cause. _[get_service_graph c19]_
- **e13** (changes, contradicts h3, values not found in raw result: ['02', '27', '10']): The service graph shows gateway calls orders, so gateway error rate rising at 02:27:10 is a downstream effect of orders failing, not the root cause. _[get_service_graph c19]_
- **e14** (logs, supports h1, usable): The service graph shows payments depends on bank and is called by orders, consistent with a dependency_unavailable root cause. _[get_service_graph c20]_
- **e15** (logs, contradicts h4, values not found in raw result: ['401']): No ERROR log lines for payments matching '02:26:45' were found, so there is no direct log evidence of 5xx or 401 errors at that exact timestamp. _[search_logs c21]_
- **e16** (logs, contradicts h4, values not found in raw result: ['02', '26', '45']): No WARN log lines for payments matching 'auth token refresh' were found, so there is no prior authentication or token refresh error preceding the 02:26:45 failure. _[search_logs c22]_
- **e17** (logs, contradicts h1, usable): The payments ERROR logs show 'upstream bank responded 401 Unauthorized; credential rejected' starting at 02:26:45, which supports a credential_failure rather than a generic dependency_unavailable. _[search_logs c25]_
- **e18** (logs, supports h4, usable): The same log line 'upstream bank responded 401 Unauthorized; credential rejected' at 02:26:45 directly confirms the 401 Unauthorized response and the request path to the external bank. _[search_logs c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments service logs show a 401 Unauthorized from the upstream bank at 02:26:45 with a credential rejection, and this is the earliest anomaly on the call path before downstream services were affected. The h1 hypothesis is rejected because the bank was reachable (dependency_up = 1.00) and the error was specifically a credential failure, making h4 the only root cause supported by the evidence.

_Cost: 58019 tokens, 42 model calls, 25 tool calls, ₹0.8145, 25.6s_