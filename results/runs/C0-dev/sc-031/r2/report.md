# Preliminary investigation report: C0-sc-031-r2

**Root cause:** config change in **payments**. The payments service had a config change that reduced bank_timeout_ms from 2000ms to 50ms, causing all bank calls to time out and produce 5xx errors starting at 01:14:15.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. config_change in payments (h1): The payments service had a config change that reduced bank_timeout_ms from 2000ms to 50ms, causing all bank calls to time out and produce 5xx errors starting at 01:14:15.
2. dependency_unavailable in orders (h2): Orders could be seen as affected because it calls payments, but the actual failure originates in payments.

## Evidence
- **e1** (single, supports h1, usable): The latest deploy for payments at 2026-10-10 01:14:05 by r.iyer was 'config: tune outbound timeouts for bank'. _[list_deploys c4]_
- **e2** (single, supports h1, usable): The commit diff shows bank_timeout_ms changed from 2000 to 50 in config/settings.yaml. _[get_commit_diff c5]_
- **e3** (single, supports h1, usable): payments error_rate departed from normal (up) at 01:14:15, matching the deploy time of 01:14:05. _[scan_anomalies c2]_
- **e4** (single, supports h1, usable): payments logs show 6x ERROR 'timeout after 50ms calling bank' from first 01:14:15 to last 01:15:15. _[search_logs c8]_
- **e5** (single, contradicts h1, usable): payments dependency_up is 1.00 with no sustained departure, contradicting a dependency_unavailable root cause. _[query_metrics c7]_

## Open contradictions
- e5 against h1

## Proposed action
rollback **payments** {'to_deploy': 'd-6c5'} - status awaiting_approval, expires 07:18:49 UTC, needs role `approver`

## Summary
The root cause is a config change in the payments service that reduced the bank timeout from 2000ms to 50ms at 01:14:05, which immediately caused a spike in 5xx errors at 01:14:15 as all bank calls timed out. The gateway and orders error spikes are secondary symptoms from calling the failing payments service.

_Cost: 16952 tokens, 10 model calls, 9 tool calls, ₹0.2208, 7.3s_