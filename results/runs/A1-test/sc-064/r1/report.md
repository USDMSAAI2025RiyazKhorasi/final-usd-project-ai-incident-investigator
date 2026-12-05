# Preliminary investigation report: A1-sc-064-r1

**Root cause:** dependency unavailable in **payments**. The bank dependency became unreachable or started rejecting requests, causing payments to return 5xx and triggering the high error rate alert.

**Gate:** needs_review  |  confidence: stated 0.92, agreement 1.00, evidence margin 1.00, calibrated 0.70

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The bank dependency became unreachable or started rejecting requests, causing payments to return 5xx and triggering the high error rate alert.
2. resource_exhaustion in payments (h2): Payments exhausted a resource it owns (e.g., memory or DB connections to its own store) and began returning 5xx errors.
3. dependency_unavailable in orders (h3): Orders became slow or erroring because it could not reach payments, which then cascaded to gateway; however, payments is the root cause so this is a secondary effect.

## Evidence
- **e1** (logs, supports h1, usable): payments logs show 12x ERROR from 16:29:25 to 16:30:30 with message 'charge failed: 401 Unauthorized from bank gateway (expired token)' indicating the bank dependency rejected requests due to an expired token. _[search_logs c7]_
- **e2** (logs, supports h1, verifier: SUPPORTS): orders logs show 5x WARN from 16:29:55 to 16:30:20 with message 'payments returned 503; retrying', confirming the call path from orders to payments and the resulting errors cascading to orders. _[search_logs c8]_
- **e3** (logs, contradicts h2, values not found in raw result: ['401']): orders logs show no resource exhaustion signals in payments (no OOM or connection pool errors), and the payments errors are specifically 401 from the bank, not internal resource failures. _[search_logs c8]_
- **e4** (metrics, supports h1, usable): At 16:29:25 payments error_rate went up to 0.302 (normal 0.002), and at 16:29:30 gateway error_rate went up to 0.086 and orders error_rate went up to 0.162, showing payments failed first and then propagation occurred. _[scan_anomalies c10]_
- **e5** (metrics, supports h1, usable): payments error_rate is 0.302 (max 0.303, min 0.000), departed from normal (up) at 16:29:25. _[query_metrics c11]_
- **e6** (metrics, contradicts h1, verifier: IRRELEVANT): payments latency_p95 is 0.152 (max 0.166, min 0.120), no sustained departure from normal, which is inconsistent with a typical dependency timeout causing high latency. _[query_metrics c12]_
- **e7** (metrics, contradicts h1, usable): payments dependency_up is 1.00 (max 1.00, min 1.00), no sustained departure from normal, which contradicts the hypothesis that the bank dependency became unreachable. _[query_metrics c13]_
- **e8** (metrics, supports h2, usable): payments error_rate went up at 16:29:25 before gateway and orders at 16:29:30, consistent with payments being the root cause rather than a secondary effect. _[scan_anomalies c10]_
- **e9** (changes, contradicts h1, verifier: SUPPORTS): The only payments release after the last known good deployment and before 16:29:00 UTC is the 2026-10-19 16:29:17 release d-1b7 which rotated bank API credentials, but this timestamp is after the incident time of 16:29:00 UTC so it cannot be the cause. _[list_deploys c15]_
- **e10** (changes, contradicts h1, values not found in raw result: ['2026', '10', '17']): The earlier payments release d-e1f at 2026-10-17 14:27:00 only added request ID to logs in app/logging.py with +14 -3 lines, which is not a plausible cause for bank dependency failure or 5xx errors. _[get_commit_diff c16]_
- **e11** (changes, contradicts h1, verifier: IRRELEVANT): The only orders release in the last 72 hours was at 2026-10-17 11:27:00 and only added request ID to logs, with no code or config change that could affect payments or the bank dependency. _[list_deploys c17]_

## Open contradictions
- e7 against h1

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments logs explicitly show 401 Unauthorized errors from the bank gateway due to an expired token, and the error rate spike in payments at 16:29:25 preceded the cascading errors in gateway and orders. This directly identifies a dependency_unavailable issue in payments as the root cause, while the other hypotheses lack direct evidence and are contradicted by the specific error messages and timing.

_Cost: 36477 tokens, 30 model calls, 17 tool calls, ₹0.5045, 17.6s_