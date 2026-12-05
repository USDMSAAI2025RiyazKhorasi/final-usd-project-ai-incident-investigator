# Preliminary investigation report: C2-sc-032-r2

**Root cause:** config change in **payments**. The 2026-10-10 08:16:54 release d-3d3 in payments tuned outbound timeouts for the bank dependency, which could have caused the bank to appear unavailable or timed out, leading to 5xx errors and downstream propagation to orders and gateway.

**Gate:** needs_review  |  confidence: stated 0.95, agreement 1.00, evidence margin 0.00, calibrated 0.61

## Hypotheses (ranked)
1. config_change in payments (h4): The 2026-10-10 08:16:54 release d-3d3 in payments tuned outbound timeouts for the bank dependency, which could have caused the bank to appear unavailable or timed out, leading to 5xx errors and downstream propagation to orders and gateway.
2. dependency_unavailable in payments (h1): The bank dependency became unavailable to payments, causing a spike in 5xx errors that then propagated to orders and gateway.
3. resource_exhaustion in payments (h2): Payments exhausted a resource it owns (e.g., memory or database connections) and began returning 5xx errors.

## Evidence
- **e1** (logs, supports h1, usable): 4x ERROR first 08:17:05 last 08:18:00: timeout after 50ms calling bank in payments _[search_logs c6]_
- **e2** (logs, contradicts h2, verifier: IRRELEVANT): No ALL+ log lines for payments matching 'out of memory connection pool' _[search_logs c7]_
- **e3** (logs, contradicts h3, usable): No ALL+ log lines for payments matching 'database slow query' _[search_logs c8]_
- **e4** (metrics, contradicts h1, usable): payments dependency_up was 1.00 with no sustained departure from normal (max 1.00, min 1.00), contradicting the claim that the bank dependency became unavailable to payments. _[query_metrics c11]_
- **e5** (metrics, contradicts h2, verifier: SUPPORTS): payments db_pool_in_use was 5.18 with max 6.99 and min 3.26, showing no sustained departure from normal, contradicting the claim that payments exhausted a resource it owns. _[query_metrics c12]_
- **e6** (metrics, contradicts h2, verifier: IRRELEVANT): payments cpu was 0.264 with max 0.427 and min 0.264, showing no sustained departure from normal, contradicting the claim that payments exhausted a resource it owns. _[query_metrics c13]_
- **e7** (changes, supports h1, verifier: INSUFFICIENT): The 2026-10-10 08:16:54 payments release d-3d3 (commit 669a68b0c8, by asha.k) is a config change: tune outbound timeouts for bank, which directly supports a dependency_unavailable hypothesis in payments. _[list_deploys c15]_
- **e8** (changes, contradicts h2, verifier: IRRELEVANT): The 2026-10-10 08:16:54 payments release d-3d3 is a config change tuning bank timeouts, not a resource exhaustion change, contradicting a resource_exhaustion hypothesis in payments. _[list_deploys c15]_
- **e9** (changes, contradicts h3, verifier: IRRELEVANT): The 2026-10-10 08:16:54 payments release d-3d3 is a config change tuning bank timeouts, not a database performance change, contradicting a database_performance hypothesis in payments. _[list_deploys c15]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The 2026-10-08 00:15:00 orders release d-3a6 is a chore bump dependencies, with no config or code change related to bank or payments timeouts, contradicting a dependency_unavailable hypothesis originating in orders. _[list_deploys c16]_
- **e11** (changes, contradicts h1, verifier: IRRELEVANT): The 2026-10-08 01:15:00 gateway release d-0c3 is a chore bump dependencies, with no config or code change related to bank or payments timeouts, contradicting a dependency_unavailable hypothesis originating in gateway. _[list_deploys c17]_
- **e12** (metrics, contradicts h1, verifier: SUPPORTS): At 08:17:00 payments error_rate went up to 0.195 (normal 0.002), but at 08:17:10 gateway error_rate went up to 0.059 and orders error_rate went up to 0.115, indicating downstream propagation from payments. _[scan_anomalies c19]_
- **e13** (metrics, contradicts h1, usable): The payments dependency_up metric shows normal 1.00, now 1.00, max 1.00, min 1.00 with no sustained departure from normal, so the bank dependency was not unavailable. _[query_metrics c20]_
- **e14** (changes, supports h4, values not found in raw result: ['669', '2000', '50']): The diff for commit 669a68b0c8 shows config/settings.yaml changed bank_timeout_ms from 2000 to 50 ms, which is a config_change in payments that could cause the bank to appear unavailable or time out, leading to 5xx errors and downstream propagation to orders and gateway. _[get_service_graph c2]_
- **e15** (changes, contradicts h1, values not found in raw result: ['50']): The service graph shows payments calls no other service and depends on bank, but the graph does not show the bank as a separate service; the config change to 50 ms directly explains the bank timeout rather than an independent bank unavailability. _[get_service_graph c23]_
- **e16** (changes, contradicts h2, verifier: IRRELEVANT): The service graph shows no evidence of resource exhaustion in payments; the only change in the recent release is the bank timeout config change. _[get_service_graph c23]_
- **e17** (changes, supports h4, values not found in raw result: ['3']): Commit 669a68b0c8 by asha.k changed config/settings.yaml with bank_timeout_ms from 2000 to 50 ms, and the commit message was 'config: tune outbound timeouts for bank', confirming this was a config change in the payments release d-3d3. _[get_commit_diff c25]_
- **e18** (changes, contradicts h1, usable): The same diff shows the bank dependency was not actually unavailable; only the outbound timeout was reduced from 2000 to 50 ms, so the root cause is not a true dependency outage. _[get_commit_diff c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The config change reducing the bank timeout to 50ms directly explains the observed 5xx errors in payments and the subsequent propagation to downstream services. All other hypotheses are contradicted by metrics or lack supporting evidence, and the dependency_unavailable hypothesis is undermined by the same config change which caused the apparent timeout rather than a true bank outage.

_Cost: 64887 tokens, 55 model calls, 25 tool calls, ₹0.8980, 34.6s_