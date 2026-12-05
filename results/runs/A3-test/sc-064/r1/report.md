# Preliminary investigation report: A3-sc-064-r1

**Root cause:** dependency unavailable in **payments**. payments could not reach the bank API, causing its 5xx rate to spike at 16:29:25.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 5.00, calibrated 0.80

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments could not reach the bank API, causing its 5xx rate to spike at 16:29:25.
2. config_change in payments (h3): a recent config change in payments (e.g., bank timeout or retry settings) caused it to fail and propagate errors upstream.
3. database_performance in payments (h2): payments' own database queries slowed down, leading to 5xx errors and cascading to orders and gateway.

## Evidence
- **e1** (logs, supports h1, usable): 12x ERROR first 16:29:25 last 16:30:30: charge failed: 401 Unauthorized from bank gateway (expired token), and 4x ERROR first 16:29:40 last 16:30:35: POST /charge 500 86ms, 3x ERROR first 16:29:25 last 16:30:25: POST /refund 500 57ms, with a prior WARN at 16:28:55 connection reset by peer (recovered) and a health check slow at 16:27:40. _[search_logs c7]_
- **e2** (logs, contradicts h2, usable): No database query errors or slowness patterns appear in payments logs; the 500 errors on POST /charge and POST /refund have sub-100ms response times and are preceded by bank 401 Unauthorized errors. _[search_logs c7]_
- **e3** (logs, contradicts h3, usable): No config change indicators (e.g., timeout or retry setting changes) are present in the log patterns; the root cause is an expired bank token causing 401 Unauthorized. _[search_logs c7]_
- **e4** (metrics, supports h1, usable): At 16:29:25 payments error_rate went up to 0.302 (normal 0.002), and at 16:29:30 gateway and orders error_rate went up, showing a cascade from payments. _[scan_anomalies c9]_
- **e5** (metrics, contradicts h2, usable): payments latency_p95 only reached 0.166 max (normal 0.137), with no sustained departure, contradicting a database performance or general slowness root cause. _[query_metrics c10]_
- **e6** (metrics, supports h1, usable): payments error_rate departed to 0.302 at 16:29:25, consistent with dependency_unavailable to the bank API causing 5xx errors. _[query_metrics c11]_
- **e7** (metrics, contradicts h2, usable): payments cpu was 0.268 now (normal 0.308) with no sustained departure, contradicting resource_exhaustion as the root cause. _[query_metrics c12]_
- **e8** (changes, supports h1, usable): payments release d-1b7 at 2026-10-19 16:29:17 by dev.patel is 'ops: rotate bank API credentials', which is 13 seconds before the 16:29:25 payments 5xx spike. _[list_deploys c14]_
- **e9** (changes, supports h1, usable): The diff for commit 88e6dacc49 in payments shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6, indicating a credential change that could cause the bank API to reject requests. _[get_commit_diff c15]_
- **e10** (changes, supports h3, usable): The same 2026-10-19 16:29:17 release in payments is a config change (bank API credentials), matching the h3 focus on bank client configuration. _[list_deploys c14]_
- **e11** (changes, contradicts h2, usable): orders had no releases between the last known good deployment and 16:29:00 UTC, with only a 2026-10-17 11:27:00 release, so a database performance issue in orders is unlikely to explain the 16:29:25 incident. _[list_deploys c16]_
- **e12** (changes, contradicts h2, usable): payments had no database query changes in its only recent release (2026-10-19 16:29:17 is a credential rotation, not a query change), so a database performance root cause in payments is unsupported. _[list_deploys c14]_

## Summary
The evidence strongly supports that payments could not reach the bank API due to an expired token from a credential rotation, causing the 5xx spike and subsequent cascade to gateway and orders. The contradictions for h2 and h3 are directly refuted by the logs and metrics, leaving h1 as the only viable root cause.

_Cost: 30862 tokens, 21 model calls, 16 tool calls, ₹0.4405, 12.6s_