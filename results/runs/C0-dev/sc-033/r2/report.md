# Preliminary investigation report: C0-sc-033-r2

**Root cause:** config change in **payments**. The payments service had its bank_timeout_ms config reduced from 2000 to 50 in a release at 15:46:11, causing all bank calls to time out and return 5xx errors starting at 15:46:20.

**Gate:** pass  |  confidence: stated 0.99, agreement n/a, evidence margin 7.00, calibrated 0.87

## Hypotheses (ranked)
1. config_change in payments (h1): The payments service had its bank_timeout_ms config reduced from 2000 to 50 in a release at 15:46:11, causing all bank calls to time out and return 5xx errors starting at 15:46:20.
2. code_change in orders (h2): Orders could be considered a secondary cause because its error rate rose at 15:46:25 due to calling the failing payments service, but it is not the root cause as it only fails because of payments.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on payments fired at 15:46:56 UTC for payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate went up at 15:46:20 (normal 0.002, now 0.562), orders at 15:46:25, gateway at 15:46:45. _[scan_anomalies c3]_
- **e3** (single, supports h1, usable): payments error_rate is now 0.562 with max 0.563, departed at 15:46:20. _[query_metrics c4]_
- **e4** (single, supports h1, usable): payments latency_p95 is normal at 0.169 with no sustained departure, indicating the service itself is not slow but failing due to external timeout. _[query_metrics c5]_
- **e5** (single, supports h1, usable): payments dependency_up is 1.00 with no sustained departure, but the bank dependency is timing out (see logs), so the metric may not reflect the specific bank API. _[query_metrics c6]_
- **e6** (single, supports h1, usable): The most recent payments release d-a60 at 2026-10-10 15:46:11 by m.chen is a config change. _[list_deploys c7]_
- **e7** (single, supports h1, usable): Commit 3ac90dc483 changed bank_timeout_ms from 2000 to 50 in config/settings.yaml. _[get_commit_diff c8]_
- **e8** (single, supports , unknown hypothesis): 10x ERROR logs in payments from 15:46:25 to 15:47:25 show 'timeout after 50ms calling bank', directly matching the new config value. _[search_logs c9]_

## Proposed action
rollback **payments** {'to_deploy': 'd-7a4'} - status awaiting_approval, expires 07:22:07 UTC, needs role `approver`

## Summary
The root cause is a config_change in the payments service: a release at 15:46:11 reduced bank_timeout_ms from 2000 to 50, causing all bank calls to time out and return 5xx errors starting at 15:46:20. The orders and gateway error spikes are downstream symptoms. No code change or resource exhaustion is involved.

_Cost: 18534 tokens, 12 model calls, 10 tool calls, ₹0.2437, 6.4s_