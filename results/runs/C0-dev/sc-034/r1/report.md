# Preliminary investigation report: C0-sc-034-r1

**Root cause:** config change in **payments**. A config change at 22:09:15 reduced bank_timeout_ms from 2000 to 50, causing repeated bank timeouts and 5xx errors.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 6.00, calibrated 0.86

## Hypotheses (ranked)
1. config_change in payments (h1): A config change at 22:09:15 reduced bank_timeout_ms from 2000 to 50, causing repeated bank timeouts and 5xx errors.
2. dependency_unavailable in payments (h2): The bank API could be down or slow, but dependency_up is 1.00 and logs show timeouts due to the 50ms limit, not unavailability.
3. code_change in orders (h3): Orders error_rate rose at 22:09:30, but it is downstream of payments and the timing follows the payments anomaly, so it is a symptom.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on payments fired at 22:10:17 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate departed from normal (up) at 22:09:25, before orders at 22:09:30 and gateway at 22:09:55. _[scan_anomalies c3]_
- **e3** (single, supports h1, usable): payments dependency_up remained 1.00 with no sustained departure, indicating the bank is reachable but timing out. _[query_metrics c5]_
- **e4** (single, supports h1, usable): list_deploys showed a payments release at 2026-10-10 22:09:15 with message 'config: tune outbound timeouts for bank'. _[list_deploys c8]_
- **e5** (single, supports h1, usable): get_commit_diff showed bank_timeout_ms changed from 2000 to 50 in config/settings.yaml. _[get_commit_diff c9]_
- **e6** (single, supports h1, usable): search_logs found 12x ERROR 'timeout after 50ms calling bank' from 22:09:45 to 22:10:45. _[search_logs c10]_
- **e7** (single, contradicts h2, usable): orders error_rate departed at 22:09:30, after payments at 22:09:25, confirming it is downstream and not the root cause. _[query_metrics c12]_

## Proposed action
rollback **payments** {'to_deploy': 'd-a7b'} - status awaiting_approval, expires 07:22:22 UTC, needs role `approver`

## Summary
The root cause is a config_change in the payments service at 22:09:15 that reduced bank_timeout_ms from 2000 to 50, causing the bank API to time out and generate 5xx errors. The payments error_rate spiked at 22:09:25, followed by orders and gateway as downstream effects. dependency_up remained 1.00, and logs confirm the 50ms timeout.

_Cost: 29451 tokens, 15 model calls, 13 tool calls, ₹0.3848, 7.5s_