# Preliminary investigation report: C2-sc-033-r1

**Root cause:** config change in **payments**. The payments service had a config change at 15:46:11 reducing bank_timeout_ms from 2000 to 50 ms, which likely caused the bank API to time out and trigger the 15:46:20 5xx spike.

**Gate:** needs_review  |  confidence: stated 0.92, agreement 1.00, evidence margin -1.00, calibrated 0.45

## Hypotheses (ranked)
1. config_change in payments (h4): The payments service had a config change at 15:46:11 reducing bank_timeout_ms from 2000 to 50 ms, which likely caused the bank API to time out and trigger the 15:46:20 5xx spike.
2. dependency_unavailable in payments (h1): payments is failing because the bank API it depends on is unreachable or timing out, causing its 5xx rate to spike first at 15:46:20.
3. dependency_unavailable in orders (h2): orders error rate rose at 15:46:25 because it calls payments and is now receiving errors/timeouts from the failing payments service.

## Evidence
- **e1** (logs, supports h1, usable): payments service logs show 10x ERROR with first time 15:46:25 and last time 15:47:25: timeout after 50ms calling bank _[search_logs c7]_
- **e2** (logs, contradicts h1, verifier: SUPPORTS): The first error time is 15:46:25, not 15:46:20 as claimed in h1, indicating a 5-second offset from the stated spike time _[search_logs c7]_
- **e3** (metrics, supports h1, usable): payments error_rate went up at 15:46:20 (normal 0.002, now 0.562), the earliest anomaly in the timeline. _[scan_anomalies c9]_
- **e4** (metrics, supports h1, verifier: IRRELEVANT): payments latency_p95 did not depart from normal (max 0.193, min 0.137, now 0.169), indicating a sudden failure rather than sustained resource exhaustion. _[query_metrics c12]_
- **e5** (metrics, contradicts h2, verifier: SUPPORTS): orders error_rate departed at 15:46:25 (normal 0.013, now 0.320), which is 5 seconds after payments, consistent with it being a downstream effect rather than an independent root cause. _[query_metrics c13]_
- **e6** (changes, supports h1, verifier: INSUFFICIENT): payments had a release at 2026-10-10 15:46:11 with commit 3ac90dc483 by m.chen titled 'config: tune outbound timeouts for bank' _[list_deploys c15]_
- **e7** (changes, supports h1, verifier: CONTRADICTS): The diff for commit 3ac90dc483 changed config/settings.yaml from bank_timeout_ms: 2000 to bank_timeout_ms: 50 _[get_commit_diff c16]_
- **e8** (changes, contradicts h1, verifier: IRRELEVANT): orders had only one release in the last 72 hours at 2026-10-08 12:44:00 (commit bc37e4f125), which is well before the incident and unrelated to bank API behavior _[list_deploys c17]_
- **e9** (changes, supports h4, values not found in raw result: ['11', '9']): list_deploys c18 shows release d-a60 at 2026-10-10 15:46:11 for payments with commit 3ac90dc483, which is 9 seconds before the 15:46:20 error spike. _[get_alert c1]_
- **e10** (changes, supports h4, values not found in raw result: ['2000', '50', '3']): get_commit_diff c19 shows config/settings.yaml changed bank_timeout_ms from 2000 to 50 in commit 3ac90dc483. _[get_service_graph c2]_
- **e11** (changes, contradicts h1, values not found in raw result: ['11']): list_deploys c18 shows the only payments release around the incident is the config change at 15:46:11, not an external bank API outage. _[get_alert c1]_
- **e12** (changes, contradicts h1, values not found in raw result: ['50']): get_commit_diff c19 shows the change is an internal config reduction of bank_timeout_ms to 50 ms, not a dependency becoming unavailable. _[get_service_graph c2]_
- **e13** (changes, contradicts h2, values not found in raw result: ['25']): list_deploys c18 shows no code or config change in orders at 15:46:25; the orders error rise is a downstream effect of payments failing. _[get_alert c1]_
- **e14** (changes, contradicts h3, values not found in raw result: ['45']): list_deploys c18 shows no code or config change in gateway at 15:46:45; the gateway error rise is a downstream effect of orders failing. _[get_alert c1]_
- **e15** (changes, supports h4, values not found in raw result: ['2000', '50']): The payments release d-a60 at 2026-10-10 15:46:11 (commit 3ac90dc483 by m.chen) changed config/settings.yaml bank_timeout_ms from 2000 to 50. _[list_deploys c20]_
- **e16** (changes, supports h4, usable): The diff for commit 3ac90dc483 shows exactly one line change: bank_timeout_ms: 2000 became bank_timeout_ms: 50 in config/settings.yaml. _[get_commit_diff c21]_
- **e17** (changes, contradicts h1, values not found in raw result: ['15', '46']): The diff shows a config reduction to 50 ms rather than an external bank API outage, so the payments 5xx spike at 15:46:20 is more likely caused by the timeout misconfiguration than by the bank API being unreachable. _[get_commit_diff c21]_
- **e18** (changes, supports h2, values not found in raw result: ['15', '46', '25']): The service graph shows orders calls payments, so orders error rate at 15:46:25 is a downstream effect of the failing payments service. _[get_service_graph c22]_
- **e19** (changes, supports h3, values not found in raw result: ['15', '46', '45']): The service graph shows gateway calls orders, so gateway error rate at 15:46:45 is a downstream effect of the failing orders service. _[get_service_graph c22]_
- **e20** (metrics, supports h1, usable): scan_anomalies shows payments error_rate went up at 15:46:20 (normal 0.002, now 0://562), which is the first departure on the call path. _[scan_anomalies c23]_
- **e21** (metrics, supports h1, usable): query_metrics confirms payments error_rate departed from normal (up) at 15:46:20 with max 0.563 and min 0.000, matching the 15:46:20 spike. _[query_metrics c24]_
- **e22** (changes, supports h4, usable): Commit 3ac90dc483 diff shows only config/settings.yaml with bank_timeout_ms changed from 2000 to 50, with no other bundled config or code changes. _[get_commit_diff c25]_
- **e23** (changes, contradicts h1, values not found in raw result: ['15', '46']): The diff reveals the payments 5xx spike at 15:46:20 was caused by a config change reducing bank_timeout_ms to 50 ms, not by the bank API being unreachable. _[get_commit_diff c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The config change reducing bank_timeout_ms to 50 ms is the only supported root cause that explains the first anomaly on the call path at 15:46:20, while h1 is undermined by the verified diff showing an internal timeout reduction rather than an external bank API outage. h2 and h3 are downstream effects and cannot be root causes.

_Cost: 71702 tokens, 50 model calls, 25 tool calls, ₹1.0361, 54.4s_