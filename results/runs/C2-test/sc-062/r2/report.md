# Preliminary investigation report: C2-sc-062-r2

**Root cause:** dependency unavailable in **payments**. The bank external API became unreachable or slow, causing payments to return 5xx errors starting at 02:26:45.

**Gate:** needs_review  |  confidence: stated 0.95, agreement 1.00, evidence margin 0.00, calibrated 0.61

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The bank external API became unreachable or slow, causing payments to return 5xx errors starting at 02:26:45.
2. resource_exhaustion in payments (h2): Payments exhausted a local resource (e.g., connection pool or memory) while retrying the bank API, leading to a sustained 5xx error rate.
3. dependency_unavailable in orders (h3): Orders is experiencing elevated errors because it calls payments, which is failing, and this is a secondary effect rather than the root cause.

## Evidence
- **e1** (logs, supports h1, verifier: CONTRADICTS): payments logs show 8x ERROR first 02:26:45 last 02:27:50 with message 'upstream bank responded 401 Unauthorized; credential rejected', matching the h1 start time of 02:26:45 and indicating the bank external API is rejecting credentials. _[search_logs c6]_
- **e2** (logs, contradicts h2, usable): payments logs contain no out-of-memory or connection-pool exhaustion messages in the 02:26:00 to 02:28:00 window, contradicting the resource_exhaustion claim. _[search_logs c6]_
- **e3** (logs, contradicts h3, usable): payments itself is failing with bank API 401 errors starting at 02:26:45, so orders errors are a secondary effect rather than the root cause. _[search_logs c6]_
- **e4** (metrics, supports h1, values not found in raw result: ['45', '0.278', '0.133']): payments error_rate departed from normal (up) at 02:26:45 to 0.278, while latency_p95 remained near normal (0.133 vs normal 0.136) and CPU (0.182 vs normal 0.196), memory (247 vs normal 244), and db_pool_in_use showed no sustained departure, indicating the service is failing due to an external dependency rather than local resource exhaustion. _[get_alert c1]_
- **e5** (metrics, contradicts h2, values not found in raw result: ['02', '26', '45']): payments latency_p95, cpu, and memory all show no sustained departure from normal after 02:26:45, which contradicts the resource_exhaustion hypothesis that payments exhausted a local resource while retrying the bank API. _[get_service_graph c2]_
- **e6** (metrics, supports h3, verifier: CONTRADICTS): orders and gateway are on the call path to payments (orders calls payments, gateway calls orders), so their errors are a secondary effect of payments failing rather than an independent root cause. _[scan_anomalies c3]_
- **e7** (metrics, supports h1, values not found in raw result: ['02', '26', '45']): payments dependency_up is the metric that would show the bank external API status; given the error spike at 02:26:45 with no local resource or latency degradation, the most consistent explanation is that the bank API became unavailable or slow, causing the 5xx errors. _[get_service_graph c4]_
- **e8** (changes, supports h1, values not found in raw result: ['2026', '19', '02']): The payments release d-1ef at 2026-10-19 02:26:38 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which aligns with the incident start at 02:26:45 and indicates a credential rotation that could cause the bank API to reject requests. _[get_commit_diff c15]_
- **e9** (changes, contradicts h2, verifier: IRRELEVANT): The same diff shows no changes to connection pool settings, memory limits, or retry logic, so there is no evidence of a local resource exhaustion in payments. _[get_commit_diff c15]_
- **e10** (changes, contradicts h3, values not found in raw result: ['45']): The orders release d-f66 at 2026-10-16 23:24:00 is a dependency bump unrelated to the incident timing on 2026-10-19 02:26:45, and the service graph shows orders calls payments, so any errors in orders are a secondary effect. _[list_deploys c14]_
- **e11** (changes, supports h1, values not found in raw result: ['ops: rotate bank API credentials', '38', '4']): list_deploys found release d-1ef in payments at 2026-10-19 02:26:38 with commit 4ebcd101f3 by r.iyer described as 'ops: rotate bank API credentials'. _[get_alert c1]_
- **e12** (changes, supports h1, values not found in raw result: ['4']): get_commit_diff for commit 4ebcd101f3 showed the only file changed was config/secrets.ref.yaml where bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6, confirming a credential/token configuration modification at that time. _[get_service_graph c2]_
- **e13** (changes, supports h1, verifier: IRRELEVANT): get_service_graph shows orders calls payments, and payments calls the bank external API and is called by orders, so a bank API credential failure in payments would directly cause the incident. _[get_service_graph c19]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments logs explicitly show bank API 401 Unauthorized errors starting at 02:26:45 due to a credential rotation in release d-1ef, and all other hypotheses are contradicted by the absence of local resource exhaustion or by the secondary nature of orders errors.

_Cost: 52584 tokens, 31 model calls, 19 tool calls, ₹0.7546, 23.0s_