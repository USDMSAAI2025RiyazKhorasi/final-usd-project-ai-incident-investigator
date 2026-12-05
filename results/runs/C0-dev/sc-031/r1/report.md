# Preliminary investigation report: C0-sc-031-r1

**Root cause:** config change in **payments**. The payments service was deployed with a config change that reduced bank_timeout_ms from 2000 to 50 ms, causing all bank calls to time out and produce 5xx errors.

**Gate:** pass  |  confidence: stated 0.99, agreement n/a, evidence margin 4.00, calibrated 0.86

## Hypotheses (ranked)
1. config_change in payments (h1): The payments service was deployed with a config change that reduced bank_timeout_ms from 2000 to 50 ms, causing all bank calls to time out and produce 5xx errors.
2. dependency_unavailable in orders (h2): Orders could be considered affected because it calls payments, but the root issue is the config change in payments, not orders being down.
3. dependency_unavailable in gateway (h3): Gateway error rate rose because it calls orders which calls payments, but this is a downstream symptom of the payments config change.

## Evidence
- **e1** (single, supports h1, usable): The list_deploys call showed a payments release d-3b0 at 2026-10-10 01:14:05 with message 'config: tune outbound timeouts for bank', which is 45 seconds before the alert at 01:14:50. _[list_deploys c13]_
- **e2** (single, supports h1, usable): The get_commit_diff call for commit 0c623877a8 showed config/settings.yaml changed bank_timeout_ms from 2000 to 50 ms. _[get_commit_diff c14]_
- **e3** (single, supports h1, usable): The search_logs call for payments with query 'timeout' and level 'ERROR' found 6x ERROR first 01:14:15 last 01:15:15 with pattern 'timeout after 50ms calling bank', matching the new timeout value exactly. _[search_logs c15]_
- **e4** (single, supports h1, usable): The scan_anomalies call showed payments error_rate departed from normal (up) at 01:14:15, the earliest anomaly, before gateway at 01:14:20 and orders at 01:14:30. _[scan_anomalies c3]_

## Proposed action
rollback **payments** {'to_deploy': 'd-6c5'} - status awaiting_approval, expires 07:18:52 UTC, needs role `approver`

## Summary
The root cause is a config_change in the payments service: a release at 01:14:05 reduced bank_timeout_ms from 2000 to 50 ms, causing all bank calls to time out and generate 5xx errors starting at 01:14:15. This is confirmed by the commit diff and error logs showing 'timeout after 50ms calling bank'. The subsequent error rate spikes in gateway and orders are downstream symptoms because they call payments.

_Cost: 32175 tokens, 17 model calls, 15 tool calls, ₹0.4089, 10.0s_