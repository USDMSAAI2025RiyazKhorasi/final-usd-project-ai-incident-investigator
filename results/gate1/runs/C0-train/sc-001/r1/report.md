# Preliminary investigation report: C0-sc-001-r1

**Root cause:** config change in **orders**. config change in orders

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 4.00, calibrated 0.82

## Hypotheses (ranked)
1. config_change in orders (h1): config change in orders
2. code_change in payments (h2): next earliest anomaly
3. code_change in inventory (h3): next earliest anomaly

## Evidence
- **e1** (single, supports h1, usable): orders error_rate went up at 07:02:25 (normal 0.002, now 0.353) _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): orders logged "request to payments failed: timeout after 50ms" 10 times from 07:02:30 _[search_logs c4]_
- **e3** (single, supports h1, usable): release d-81a on orders at 07:02:15: config: tune outbound timeouts for payments _[list_deploys c5]_
- **e4** (single, supports h1, usable): orders error_rate normal 0.002, now 0.353, departed at 07:02:25 _[query_metrics c6]_

## Proposed action
rollback **orders** {'to_deploy': 'd-2c9'} - status awaiting_approval, expires 06:52:08 UTC, needs role `approver`

## Summary
orders departed from normal first on the alert's call path; signals point to config change.

_Cost: 7389 tokens, 7 model calls, 6 tool calls, US$0.0026, 0.1s_