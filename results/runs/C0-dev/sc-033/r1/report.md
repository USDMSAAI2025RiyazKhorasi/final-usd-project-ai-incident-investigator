# Preliminary investigation report: C0-sc-033-r1

**Root cause:** config change in **payments**. The bank_timeout_ms was reduced from 2000 to 50 in a config change, causing all bank calls to time out and return 500 errors.

**Gate:** pass  |  confidence: stated 0.98, agreement n/a, evidence margin 7.00, calibrated 0.87

## Hypotheses (ranked)
1. config_change in payments (h1): The bank_timeout_ms was reduced from 2000 to 50 in a config change, causing all bank calls to time out and return 500 errors.
2. dependency_unavailable in payments (h2): The bank API could be down or unreachable, but dependency_up shows 1.00 and the logs show timeouts at exactly 50ms matching the new config.
3. code_change in orders (h3): Orders could be the root cause if a recent deploy changed how it calls payments, but the only recent deploy was in payments itself at 15:46:11.

## Evidence
- **e1** (single, supports h1, usable): Alert fired at 15:46:56 UTC for payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate departed at 15:46:20, orders at 15:46:25, gateway at 15:46:45, showing payments is earliest. _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): payments calls no other service and depends on bank, so it is the origin of the failure. _[get_service_graph c3]_
- **e4** (single, supports h1, usable): payments error_rate is now 0.562, max 0.563, departed at 15:46:20. _[query_metrics c4]_
- **e5** (single, supports h1, usable): 10x ERROR timeout after 50ms calling bank, 5x POST /charge 500 178ms, 2x POST /refund 500 151ms. _[search_logs c8]_
- **e6** (single, supports h1, usable): release d-a60 at 2026-10-10 15:46:11 by m.chen: config: tune outbound timeouts for bank. _[list_deploys c9]_
- **e7** (single, supports h1, usable): config/settings.yaml bank_timeout_ms changed from 2000 to 50 in commit 3ac90dc483. _[get_commit_diff c10]_

## Proposed action
rollback **payments** {'to_deploy': 'd-7a4'} - status awaiting_approval, expires 07:19:09 UTC, needs role `approver`

## Summary
The root cause is a config change in the payments service at 15:46:11 UTC that reduced bank_timeout_ms from 2000 to 50 ms. This caused all bank API calls to time out after 50 ms, producing 10x timeout errors and 5x 500 errors on /charge and /refund, which raised the payments error_rate to 0.562 starting at 15:46:20. The subsequent error_rate spikes in orders (15:46:25) and gateway (15:46:45) are symptoms because they call payments.

_Cost: 23911 tokens, 13 model calls, 11 tool calls, ₹0.3155, 17.0s_