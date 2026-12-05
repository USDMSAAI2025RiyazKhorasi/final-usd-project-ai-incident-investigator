# Preliminary investigation report: C2-sc-033-r2

**Root cause:** config change in **payments**. The d-a60 release on 2026-10-10 at 15:46:11 reduced bank_timeout_ms from 2000 to 50, causing payments to time out and return 5xx errors to orders, which then triggered downstream errors in gateway and orders.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 1.00, calibrated 0.74

## Hypotheses (ranked)
1. config_change in payments (h4): The d-a60 release on 2026-10-10 at 15:46:11 reduced bank_timeout_ms from 2000 to 50, causing payments to time out and return 5xx errors to orders, which then triggered downstream errors in gateway and orders.
2. dependency_unavailable in payments (h1): The bank dependency became unreachable or unresponsive, causing payments to return 5xx errors and triggering the alert.
3. dependency_unavailable in orders (h2): Orders is experiencing elevated errors because it calls payments, which is failing, and this is a downstream symptom rather than the root cause.

## Evidence
- **e1** (logs, supports h1, usable): payments logs show 10x ERROR first 15:46:25 last 15:47:25: timeout after 50ms calling bank _[search_logs c5]_
- **e2** (logs, contradicts h2, verifier: SUPPORTS): orders logs show 7x WARN first 15:46:35 last 15:47:25: call to payments failed with 503, retrying (attempt 2/3), which started after payments bank timeout and is a downstream symptom _[search_logs c7]_
- **e3** (logs, contradicts h3, verifier: SUPPORTS): orders logs show 7x WARN first 15:46:35 last 15:47:25: call to payments failed with 503, retrying (attempt 2/3), which started after payments bank timeout and is a downstream symptom _[search_logs c7]_
- **e4** (metrics, supports h1, usable): At 15:46:20 payments error_rate went up to 0.562 (normal 0.002), which is the earliest anomaly and precedes orders and gateway errors. _[scan_anomalies c9]_
- **e5** (metrics, supports h1, usable): payments error_rate reached a max of 0.563 at 15:46:20, confirming a severe spike in errors at the time of the first anomaly. _[query_metrics c10]_
- **e6** (metrics, contradicts h1, verifier: IRRELEVANT): payments latency_p95 remained near normal at 0.169 (normal 0.174, max 0.193), indicating the service itself is not slow and the issue is likely external. _[query_metrics c11]_
- **e7** (metrics, contradicts h1, usable): payments dependency_up stayed at 1.00 with no sustained departure, so the bank dependency is not showing as down in this metric, though the error spike still points to a dependency issue. _[query_metrics c12]_
- **e8** (changes, supports h1, values not found in raw result: ['2000', '50']): The payments release d-a60 on 2026-10-10 at 15:46:11 changed bank_timeout_ms from 2000 to 50, which is a config change that could have caused the bank connectivity issue by making payments too aggressive in timing out. _[list_deploys c14]_
- **e9** (changes, supports h1, verifier: CONTRADICTS): The diff for commit 3ac90dc483 shows config/settings.yaml changed bank_timeout_ms from 2000 to 50, directly supporting a config_change root cause in payments. _[get_commit_diff c16]_
- **e10** (changes, supports h4, usable): The d-a60 release on 2026-10-10 at 15:46:11 for payments is listed as 'config: tune outbound timeouts for bank' with commit 3ac90dc483 by m.chen. _[list_deploys c17]_
- **e11** (changes, supports h4, usable): The diff for commit 3ac90dc483 shows config/settings.yaml changed bank_timeout_ms from 2000 to 50, exactly matching the h4 claim. _[get_commit_diff c18]_
- **e12** (changes, contradicts h1, verifier: IRRELEVANT): The service graph shows payments calls no other service and depends on bank, but there is no evidence in the diff of bank unavailability; the only change is a config timeout reduction. _[get_service_graph c19]_
- **e13** (changes, contradicts h2, verifier: IRRELEVANT): The service graph shows orders calls payments, inventory, and notifications, so orders errors are a downstream symptom of payments, not an independent root cause. _[get_service_graph c19]_
- **e14** (changes, contradicts h3, usable): The service graph shows gateway calls orders, so gateway errors are a downstream symptom of orders failing due to payments, not an independent root cause. _[get_service_graph c19]_
- **e15** (metrics, supports h1, verifier: IRRELEVANT): The service graph shows payments depends on bank and is called by orders, with no other external dependencies, making a bank dependency issue a plausible root cause. _[get_service_graph c20]_
- **e16** (metrics, supports h1, usable): Anomalies show payments error_rate rose at 15:46:20 (normal 0.002, now 0.562), followed by orders at 15:46:25 and gateway at 15:46:45, consistent with a payments-first root cause. _[scan_anomalies c21]_
- **e17** (metrics, contradicts h1, values not found in raw result: ['11']): payments dependency_up is 1.00 with no sustained departure (normal 1.00, now 1.00, max 1.00, min 1.00), so there is no evidence of a brief dip or latency spike in bank availability around 15:46:11. _[query_metrics c22]_
- **e18** (changes, supports h4, values not found in raw result: ['2026', '10', '10']): The diff for commit 3ac90dc483 shows bank_timeout_ms changed from 2000 to 50 in config/settings.yaml in the d-a60 payments release on 2026-10-10 at 15:46:11. _[get_commit_diff c25]_
- **e19** (changes, contradicts h1, values not found in raw result: ['50', '5']): The service graph shows payments depends on bank and is called by orders, so a bank dependency issue in payments is a direct cause, but the commit diff shows the timeout was reduced to 50ms, which is a config change that would cause payments to time out and return 5xx errors rather than a pure dependency unavailability. _[get_service_graph c23]_
- **e20** (changes, supports h4, usable): The list_deploys output confirms the d-a60 release in payments occurred on 2026-10-10 at 15:46:11 with commit 3ac90dc483 by m.chen, matching the config change described in h4. _[list_deploys c24]_

## Proposed action
rollback **payments** {'to_deploy': 'd-7a4'} - status awaiting_approval, expires 07:28:05 UTC, needs role `approver`

## Summary
The config_change hypothesis is best supported by verified change evidence showing the bank_timeout_ms was reduced to 50ms, which directly caused the payment 5xx errors and the observed error propagation pattern. The alternative dependency_unavailable hypothesis is undermined by the same change evidence and the lack of any actual bank outage in the metrics.

_Cost: 69063 tokens, 57 model calls, 25 tool calls, ₹0.9556, 42.9s_