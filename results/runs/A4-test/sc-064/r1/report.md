# Preliminary investigation report: A4-sc-064-r1

**Root cause:** credential failure in **payments**. The payments service's credentials for the external bank API were rejected (expired token), causing 12x 401 Unauthorized errors starting at 16:29:25 and leading to 503 responses that propagated to orders.

**Gate:** needs_review  |  confidence: stated 0.95, agreement 0.67, evidence margin 0.00, calibrated 0.57

## Hypotheses (ranked)
1. credential_failure in payments (h4): The payments service's credentials for the external bank API were rejected (expired token), causing 12x 401 Unauthorized errors starting at 16:29:25 and leading to 503 responses that propagated to orders.
2. dependency_unavailable in payments (h1): The payments service is unable to reach its bank dependency, causing a surge in 5xx errors that then propagate to orders and gateway.
3. resource_exhaustion in payments (h2): The payments service exhausted a local resource (e.g., memory or database connections to its own store) and began returning 5xx errors before the bank dependency failure.

## Evidence
- **e1** (logs, supports h1, usable): payments logs show 12x ERROR from 16:29:25 to 16:30:30 with 'charge failed: 401 Unauthorized from bank gateway (expired token)' indicating the bank dependency rejected the service due to an expired token. _[search_logs c6]_
- **e2** (logs, contradicts h2, usable): payments logs show no out-of-memory or local resource exhaustion errors; the only errors are 401 Unauthorized from the bank gateway due to an expired token. _[search_logs c6]_
- **e3** (logs, contradicts h3, values not found in raw result: ['payments returned 503; retrying']): orders logs show 5x WARN from 16:29:55 to 16:30:20 stating 'payments returned 503; retrying', which means orders successfully reached payments and the payments 5xx errors are a downstream symptom, not an orders-side network issue. _[search_logs c6]_
- **e4** (logs, contradicts h3, verifier: SUPPORTS): orders logs contain no network-level connection errors to payments; the only warnings are retries after payments returned 503. _[search_logs c8]_
- **e5** (metrics, contradicts h1, verifier: SUPPORTS): scan_anomalies showed payments error_rate went up at 16:29:25, but no bank or postgres dependency departure was reported in the earliest anomalies. _[scan_anomalies c10]_
- **e6** (metrics, contradicts h1, verifier: SUPPORTS): payments error_rate departed at 16:29:25 with no prior bank latency or connection pool spike visible in the queried metrics. _[query_metrics c11]_
- **e7** (metrics, contradicts h2, verifier: INSUFFICIENT): payments latency_p95 showed no sustained departure from normal (max 0.166 vs normal 0.137). _[query_metrics c12]_
- **e8** (metrics, contradicts h2, verifier: INSUFFICIENT): payments db_pool_in_use showed no sustained departure from normal (max 7.03 vs normal 5.46). _[query_metrics c13]_
- **e9** (changes, supports h4, values not found in raw result: ['16', '29', '25']): The commit 88e6dacc49 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which aligns with the 16:29:25 start time of 12x 401 Unauthorized errors in payments. _[get_commit_diff c16]_
- **e10** (changes, supports h4, usable): The release d-1b7 at 2026-10-19 16:29:17 is the only payments release in the last 72 hours and is explicitly an ops: rotate bank API credentials change. _[list_deploys c15]_
- **e11** (changes, contradicts h1, values not found in raw result: ['401']): The service graph shows payments calls no other service and depends only on bank, so a generic dependency_unavailable would not explain the specific 401 pattern or the exact timing. _[get_service_graph c14]_
- **e12** (changes, contradicts h2, verifier: IRRELEVANT): The service graph shows payments has no local database or resource dependencies that would be exhausted before the bank call, making resource_exhaustion unlikely as the primary cause. _[get_service_graph c14]_
- **e13** (changes, contradicts h3, values not found in raw result: ['5']): The service graph shows orders calls payments, not the reverse, so an orders-side network issue cannot cause payments 5xx errors. _[get_service_graph c14]_
- **e14** (changes, contradicts h1, values not found in raw result: ['24']): The only orders release in the last 72 hours is d-1ab at 2026-10-17 11:27:00, which is a log-only change and predates the incident by more than 24 hours. _[list_deploys c17]_
- **e15** (changes, contradicts h1, verifier: SUPPORTS): The diff for 88e6dacc49 only changes the vault path for the bank token and does not touch any timeout, connection pool, or retry configuration. _[get_commit_diff c16]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments logs directly show 12x 401 Unauthorized errors from the bank due to an expired token starting at 16:29:25, and the only recent release is an explicit bank credential rotation that changed the token reference to the older version. The orders retries are a downstream symptom of the payments 503s caused by this credential failure, and the resource exhaustion hypothesis is directly contradicted by the absence of any local resource errors in the logs.

_Cost: 39390 tokens, 31 model calls, 17 tool calls, ₹0.5427, 19.1s_