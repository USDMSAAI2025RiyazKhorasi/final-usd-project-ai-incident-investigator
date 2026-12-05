# Preliminary investigation report: C2-sc-034-r3

**Root cause:** dependency unavailable in **payments**. payments could not reach the bank API, causing its own 5xx rate to spike and propagate back to orders and gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments could not reach the bank API, causing its own 5xx rate to spike and propagate back to orders and gateway.
2. resource_exhaustion in payments (h2): payments ran out of a local resource (e.g., memory or DB connections) and started returning 5xx errors to orders.
3. dependency_unavailable in orders (h3): orders could not reach payments (or another downstream service), causing it to error and propagate to gateway.

## Evidence
- **e1** (logs, supports h1, usable): payments logs show 12x ERROR timeout after 50ms calling bank from 22:09:45 to 22:10:45, plus a 500 error at 22:09:30 and another at 22:10:00 _[search_logs c6]_
- **e2** (logs, supports h1, usable): orders logs show 5x WARN retrying payments request after 5xx from 22:09:45 to 22:10:35, matching the payments bank timeout window _[search_logs c8]_
- **e3** (logs, contradicts h1, usable): payments logs returned no ERROR+ lines matching 'bank API connection failure timeout 5xx' when searched with a specific query, but broader search in c6 found the actual timeout errors _[search_logs c5]_
- **e4** (logs, contradicts h3, values not found in raw result: ['5', '5']): orders logs returned no ERROR+ lines matching 'payment', but c8 found 5x WARN retrying payments after 5xx, so orders is affected by payments not the other way around _[search_logs c7]_
- **e5** (logs, contradicts h2, verifier: IRRELEVANT): service graph shows payments calls no other service and depends on bank, so a local resource exhaustion in payments is less likely than a bank API dependency failure given the timeout pattern _[get_service_graph c4]_
- **e6** (metrics, supports h1, usable): At 22:09:25 payments error_rate went up to 0.211 (normal 0.001), at 22:09:30 orders error_rate went up to 0.113 (normal 0.003), and at 22:09:55 gateway error_rate went up to 0.090 (normal 0.032). _[scan_anomalies c10]_
- **e7** (metrics, supports h1, usable): payments error_rate departed from normal (up) at 22:09:25 with now 0.211, max 0.214, min 0.000. _[query_metrics c11]_
- **e8** (metrics, contradicts h2, verifier: INSUFFICIENT): payments latency_p95 had no sustained departure from normal (now 0.173, max 0.183, min 0.134, normal 0.154). _[query_metrics c12]_
- **e9** (metrics, contradicts h3, verifier: IRRELEVANT): orders latency_p95 had no sustained departure from normal (now 0.087, max 0.113, min 0.075, normal 0.089). _[query_metrics c13]_
- **e10** (changes, supports h1, values not found in raw result: ['2026', '10', '10']): The commit diff for payments release d-d5c (2026-10-10 22:09:15) shows bank_timeout_ms changed from 2000 to 50, which could cause the bank API to be unreachable and trigger dependency_unavailable in payments. _[get_commit_diff c16]_
- **e11** (changes, contradicts h2, verifier: IRRELEVANT): The only orders release in the last 72 hours (2026-10-08 18:07:00) is a log feature with no code or config changes that would cause resource exhaustion in orders or payments. _[list_deploys c17]_
- **e12** (changes, supports h1, usable): The payments release d-d5c on 2026-10-10 22:09:15 is a config change that tunes outbound timeouts for the bank API. _[list_deploys c15]_

## Summary
The evidence shows a clear temporal sequence of bank API timeouts in payments followed by propagated retries in orders and gateway, and the only config change in the release directly reduced the bank timeout to 50ms. The contradiction in e3 is resolved by the broader log search confirming the errors exist.

_Cost: 36903 tokens, 32 model calls, 17 tool calls, ₹0.5051, 11.3s_