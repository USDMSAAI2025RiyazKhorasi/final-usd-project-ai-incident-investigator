# Preliminary investigation report: C0-sc-032-r3

**Root cause:** config change in **payments**. A config change reduced the bank outbound timeout from 2000ms to 50ms, causing bank call timeouts and 500 errors.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 11.00, calibrated 0.86

## Hypotheses (ranked)
1. config_change in payments (h1): A config change reduced the bank outbound timeout from 2000ms to 50ms, causing bank call timeouts and 500 errors.
2. code_change in payments (h2): The commit that changed the timeout could be considered a code change, but the diff shows only a config file edit, so config_change is more accurate.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on payments fired at 08:17:45 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate departed from normal (up) at 08:17:00 with normal 0.002 and now 0.195. _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): Service graph shows orders calls payments, and payments depends on bank and calls no other service. _[get_service_graph c3]_
- **e4** (single, supports h1, usable): payments error_rate is now 0.195 with max 0.195 and min 0.000, departed at 08:17:00. _[query_metrics c4]_
- **e5** (single, supports h1, usable): payments latency_p95 is now 0.130 with max 0.157 and min 0.105, no sustained departure from normal. _[query_metrics c5]_
- **e6** (single, supports h1, usable): payments dependency_up is 1.00 with no sustained departure from normal, so the bank is reachable. _[query_metrics c6]_
- **e7** (single, supports h1, usable): payments logs show 4x ERROR 'timeout after 50ms calling bank' from 08:17:05 to 08:18:00 and 4x ERROR 'POST /refund 500'. _[search_logs c7]_
- **e8** (single, supports h1, usable): payments had a release at 2026-10-10 08:16:54 titled 'config: tune outbound timeouts for bank'. _[list_deploys c8]_
- **e9** (single, supports h1, usable): Commit 669a68b0c8 changed config/settings.yaml bank_timeout_ms from 2000 to 50. _[get_commit_diff c9]_
- **e10** (single, supports h1, usable): orders error_rate departed from normal (up) at 08:17:10 with normal 0.015 and now 0.115, after payments. _[query_metrics c10]_
- **e11** (single, supports h1, usable): orders error_rate is now 0.115 with max 0.118 and min 0.012, consistent with being a downstream symptom. _[query_metrics c11]_

## Proposed action
rollback **payments** {'to_deploy': 'd-f54'} - status awaiting_approval, expires 07:22:00 UTC, needs role `approver`

## Summary
The root cause is a config change in the payments service that reduced the bank outbound timeout from 2000ms to 50ms in a release at 08:16:54 UTC. This caused bank call timeouts and 500 errors starting at 08:17:00, which then propagated to orders and gateway as symptoms. The bank dependency remains up (dependency_up 1.0), and latency is normal, confirming the issue is the overly aggressive timeout configuration.

_Cost: 23073 tokens, 13 model calls, 11 tool calls, ₹0.3050, 6.9s_