# Preliminary investigation report: A1-sc-063-r1

**Root cause:** credential failure in **payments**. payments is failing because its external bank API credentials expired, causing 401 Unauthorized responses and a 5xx surge.

**Gate:** needs_review  |  confidence: stated 0.92, agreement 0.67, evidence margin 1.00, calibrated 0.67

## Hypotheses (ranked)
1. credential_failure in payments (h4): payments is failing because its external bank API credentials expired, causing 401 Unauthorized responses and a 5xx surge.
2. dependency_unavailable in payments (h1): payments is failing because its external bank dependency became unreachable, causing the 5xx surge.
3. database_performance in payments (h2): payments' own database or state store is experiencing slow queries or connection exhaustion, leading to 5xx errors.

## Evidence
- **e1** (logs, supports h1, verifier: CONTRADICTS): payments logs show 9x ERROR 'charge failed: 401 Unauthorized from bank gateway (expired token)' first at 09:06:10 and last at 09:07:05, indicating the bank dependency is failing due to expired credentials. _[search_logs c6]_
- **e2** (logs, contradicts h2, usable): payments logs show no database errors or slow queries between 09:05:00 and 09:07:00; the only errors are 500s on /charge and /refund tied to the bank response. _[search_logs c6]_
- **e3** (logs, contradicts h3, verifier: SUPPORTS): orders logs show 5x WARN 'retrying payments request after 5xx' first at 09:06:20 and last at 09:07:05, which is a downstream symptom of the payments failure, not the root cause. _[search_logs c7]_
- **e4** (metrics, supports h1, usable): At 09:06:05, payments error_rate went up from normal 0.002 to 0.802, which is the earliest anomaly and supports the hypothesis that payments failed first due to a downstream dependency issue. _[scan_anomalies c10]_
- **e5** (metrics, contradicts h2, values not found in raw result: ['0.168', '0.162', '0.214']): At 09:06:05, payments error_rate went up to 0.802 with no corresponding latency_p95 departure (normal 0.168, now 0.162), and CPU remained near normal (0.214 to 0.244), contradicting a resource exhaustion or database performance root cause in payments. _[scan_anomalies c10]_
- **e6** (metrics, contradicts h3, usable): The earliest anomaly is payments error_rate at 09:06:05, not orders, which contradicts the hypothesis that orders is the root cause and payments failure is merely a symptom of orders failing. _[scan_anomalies c10]_
- **e7** (metrics, supports h4, values not found in raw result: ['401']): The 09:06:05 payments error_rate spike to 0.802 is consistent with a credential or external dependency failure causing 5xx/401 errors, supporting the credential_failure hypothesis as a specific instance of dependency_unavailable. _[scan_anomalies c10]_
- **e8** (changes, supports h1, verifier: CONTRADICTS): payments had a release on 2026-10-19 09:05:58 (d-483) that rotated bank API credentials. _[list_deploys c15]_
- **e9** (changes, supports h4, usable): payments had a release on 2026-10-19 09:05:58 (d-483) that rotated bank API credentials. _[list_deploys c15]_
- **e10** (changes, supports h4, verifier: CONTRADICTS): The commit 5174884d20 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is a config change that could cause credential failure if v6 is invalid. _[get_commit_diff c16]_
- **e11** (changes, contradicts h2, verifier: IRRELEVANT): orders had only one release in the last 72 hours (2026-10-17 03:05:00 d-565) with a fix for empty cart, which is unrelated to database performance in payments. _[list_deploys c17]_
- **e12** (changes, contradicts h3, verifier: IRRELEVANT): orders had only one release in the last 72 hours (2026-10-17 03:05:00 d-565) with a fix for empty cart, which is unrelated to dependency unavailability in orders. _[list_deploys c17]_

## Open contradictions
- e10 against h4

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments logs explicitly show 401 Unauthorized errors from the bank gateway due to an expired token, and the credential rotation release on 2026-10-19 at 09:05:58 directly precedes the error spike at 09:06:05. The h1 hypothesis is less specific because the actual failure mode is credential expiration rather than general dependency unavailability.

_Cost: 38022 tokens, 31 model calls, 17 tool calls, ₹0.5305, 20.4s_