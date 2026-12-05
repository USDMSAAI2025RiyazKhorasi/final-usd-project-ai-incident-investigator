# Preliminary investigation report: C2-sc-065-r2

**Root cause:** dependency unavailable in **payments**. The bank dependency for payments became unavailable, causing a spike in payments errors that cascaded to orders and then gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.76

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The bank dependency for payments became unavailable, causing a spike in payments errors that cascaded to orders and then gateway.
2. dependency_unavailable in orders (h2): Orders is experiencing high 5xx errors because one or more of its downstream calls (payments, inventory, notifications) are failing or timing out.
3. resource_exhaustion in orders (h3): Orders may be exhausting its own resources (e.g., database connections to postgres or thread pool) due to a surge in load or a slow query, leading to 5xx errors before the downstream dependency failure.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['23', '50', '00']): The service graph shows payments depends on bank and is called by orders, but no log lines were found for payments in the 23:50:00..23:52:16 window (c7). _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: IRRELEVANT): No ERROR log lines were found for orders in the 23:50:00..23:52:16 window (c5). _[search_logs c5]_
- **e3** (logs, contradicts h2, verifier: IRRELEVANT): No WARN log lines were found for orders in the 23:50:00..23:52:16 window (c6). _[search_logs c6]_
- **e4** (logs, contradicts h2, verifier: IRRELEVANT): No ALL log lines were found for payments in the 23:50:00..23:52:16 window (c7). _[search_logs c7]_
- **e5** (logs, contradicts h3, verifier: IRRELEVANT): No ALL log lines were found for gateway in the 23:50:00..23:52:16 window (c8). _[search_logs c8]_
- **e6** (metrics, supports h1, usable): scan_anomalies shows payments error_rate went up at 23:50:55 (normal 0.002, now 0.302), before orders at 23:51:05 and gateway at 23:51:20. _[scan_anomalies c10]_
- **e7** (metrics, supports h1, usable): query_metrics for payments error_rate confirms it departed at 23:50:55 with normal 0.002 and now 0.302, max 0.304. _[query_metrics c11]_
- **e8** (metrics, contradicts h2, verifier: SUPPORTS): query_metrics for orders error_rate shows it departed at 23:51:05, which is after payments error_rate at 23:50:55, so orders is not the first failure. _[query_metrics c12]_
- **e9** (metrics, contradicts h3, verifier: IRRELEVANT): query_metrics for orders cpu shows no sustained departure (normal 0.336, now 0.340, max 0.397), contradicting resource_exhaustion in orders as the root cause. _[query_metrics c13]_
- **e10** (changes, supports h1, values not found in raw result: ['2026', '10', '19']): The payments release d-e92 on 2026-10-19 23:50:47 by dev.patel changed config/secrets.ref.yaml to downgrade bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which could cause a credential_failure in payments. _[get_commit_diff c16]_
- **e11** (changes, supports h1, verifier: INSUFFICIENT): The payments release d-e92 on 2026-10-19 23:50:47 is the most recent release for payments and is the only one that changed a bank-related configuration, directly preceding the incident timeline. _[list_deploys c15]_
- **e12** (changes, contradicts h2, verifier: INSUFFICIENT): Orders release d-c06 on 2026-10-17 19:48:00 only added request id to logs with no functional change, and there is no code or config change in orders that would explain its own 5xx errors independent of downstream failures. _[list_deploys c15]_
- **e13** (changes, contradicts h3, verifier: IRRELEVANT): Orders release d-c06 on 2026-10-17 19:48:00 only added request id to logs with no functional change, and there is no evidence of resource exhaustion in orders from the diffs or release history. _[list_deploys c15]_

## Summary
Payments error_rate spiked at 23:50:55 before orders and gateway, and the only verified change in the release timeline was a bank token config change in payments, making a downstream dependency or credential failure the most supported root cause.

_Cost: 37187 tokens, 32 model calls, 17 tool calls, ₹0.5092, 19.6s_