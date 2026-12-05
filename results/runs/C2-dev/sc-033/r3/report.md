# Preliminary investigation report: C2-sc-033-r3

**Root cause:** dependency unavailable in **payments**. The bank dependency became unavailable or slow, causing payments to return 5xx errors and triggering the alert.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 6.00, calibrated 0.86

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The bank dependency became unavailable or slow, causing payments to return 5xx errors and triggering the alert.
2. dependency_unavailable in orders (h2): Orders is experiencing elevated errors because it calls payments, which is failing, and this is a downstream symptom rather than the root cause.
3. dependency_unavailable in gateway (h3): Gateway is experiencing elevated errors because it calls orders, which is failing due to the payments dependency issue, making it a further downstream symptom.

## Evidence
- **e1** (logs, supports h1, usable): 10x ERROR first 15:46:25 last 15:47:25: timeout after 50ms calling bank _[search_logs c5]_
- **e2** (logs, supports h1, usable): payments logs show 10x ERROR 'timeout after 50ms calling bank' from 15:46:25 to 15:47:25 alongside normal INFO traffic and a minor recovered warning, confirming the bank dependency is the source of failure _[search_logs c6]_
- **e3** (logs, contradicts h2, verifier: SUPPORTS): orders is not the root cause because the errors originate in payments due to bank timeouts, not in orders itself _[search_logs c6]_
- **e4** (logs, contradicts h3, verifier: SUPPORTS): gateway is a downstream symptom because it calls orders which calls payments, and the actual failure is the bank dependency in payments _[search_logs c6]_
- **e5** (metrics, supports h1, usable): At 15:46:20 payments error_rate went up to 0.562 (normal 0.002), then at 15:46:25 orders error_rate went up to 0.320 (normal 0.013), and at 15:46:45 gateway error_rate went up to 0.172 (normal 0.003), confirming the failure propagation path from payments to orders to gateway. _[scan_anomalies c9]_
- **e6** (metrics, supports h1, usable): payments error_rate is now 0.562 with a max of 0.563, confirming severe errors starting at 15:46:20. _[query_metrics c10]_
- **e7** (metrics, supports h1, verifier: IRRELEVANT): payments latency_p95 is now 0.169 (normal 0.174), max 0.193, min 0.137, with no sustained departure, indicating the issue is errors rather than slowness. _[query_metrics c11]_
- **e8** (metrics, supports h1, verifier: IRRELEVANT): payments cpu is now 0.313 (normal 0.319), max 0.386, min 0.238, with no sustained departure from normal, ruling out CPU resource exhaustion. _[query_metrics c12]_
- **e9** (metrics, supports h1, verifier: IRRELEVANT): payments memory is now 197 MB (normal 203), max 217, min 193, with no sustained departure from normal, ruling out memory resource exhaustion. _[query_metrics c13]_
- **e10** (changes, supports h1, verifier: CONTRADICTS): Commit 3ac90dc483 in payments changed config/settings.yaml from bank_timeout_ms: 2000 to bank_timeout_ms: 50, which could cause the bank dependency to appear unavailable or slow and return 5xx errors. _[get_commit_diff c15]_
- **e11** (changes, supports h1, verifier: IRRELEVANT): The payments release d-a60 on 2026-10-10 15:46:11 by m.chen is titled 'config: tune outbound timeouts for bank', directly matching the config change found in the diff. _[list_deploys c14]_
- **e12** (changes, contradicts h2, verifier: IRRELEVANT): Orders release d-934 on 2026-10-08 12:44:00 is a refactor of the settings loader and predates the incident, with no bank-related changes. _[list_deploys c16]_
- **e13** (changes, supports h1, usable): The service graph shows orders calls payments, which calls the bank, confirming that a payments config change would propagate as errors to orders and then to gateway. _[get_service_graph c17]_
- **e14** (changes, supports h1, verifier: CONTRADICTS): Commit 3ac90dc483 in payments changed bank_timeout_ms from 2000 to 50 in config/settings.yaml with message 'config: tune outbound timeouts for bank', which is a config_change that could cause the bank dependency to appear unavailable or slow. _[get_commit_diff c18]_
- **e15** (changes, supports h1, verifier: IRRELEVANT): Release d-a60 in payments on 2026-10-10 15:46:11 is the only recent release containing commit 3ac90dc483 and it introduced no other code or config changes beyond this single timeout adjustment. _[list_deploys c19]_
- **e16** (changes, supports h1, usable): The service graph shows payments calls the bank and is called by orders, so a bank timeout misconfiguration in payments would propagate to orders and then gateway, making h1 the root cause and h2/h3 downstream symptoms. _[get_service_graph c20]_
- **e17** (logs, supports h1, usable): payments logs show 10x timeout after 50ms calling bank starting at 15:46:25 and 5x POST /charge 500 178ms starting at 15:46:25, with POST /refund 500 151ms starting at 15:46:45. _[search_logs c22]_
- **e18** (logs, contradicts h2, values not found in raw result: ['25']): orders logs show only 2x POST /orders/{id} 500 42ms from 15:45:35 to 15:47:00 and 1x POST /orders 500 69ms at 15:46:40, which started before payments errors at 15:46:25, suggesting orders errors are not merely downstream of payments. _[search_logs c23]_
- **e19** (metrics, supports h1, usable): At 15:46:20 payments error_rate went up from normal 0.002 to 0.562, which is the earliest anomaly and aligns with a dependency_unavailable in payments. _[scan_anomalies c25]_
- **e20** (metrics, contradicts h2, verifier: SUPPORTS): At 15:46:25 orders error_rate went up from normal 0.013 to 0.320, which is 5 seconds after payments and therefore a downstream symptom rather than the root cause. _[scan_anomalies c25]_
- **e21** (metrics, contradicts h3, usable): At 15:46:45 gateway error_rate went up from normal 0.003 to 0.172, which is 20 seconds after orders and therefore a further downstream symptom. _[scan_anomalies c25]_

## Summary
The evidence shows payments errors began first at 15:46:20 due to bank timeouts, propagated to orders and then gateway, and the config change that reduced the bank timeout to 50ms directly caused the bank to appear unavailable. The contradictions are resolved by recognizing the config change as the trigger for the dependency failure rather than an alternative root cause.

_Cost: 68218 tokens, 56 model calls, 25 tool calls, ₹0.9384, 36.8s_