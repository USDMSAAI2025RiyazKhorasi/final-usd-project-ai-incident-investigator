# Preliminary investigation report: C0-sc-032-r2

**Root cause:** config change in **payments**. A config change at 08:16:54 reduced bank_timeout_ms from 2000 to 50 ms, causing all bank calls to time out and produce 5xx errors starting at 08:17:00.

**Gate:** pass  |  confidence: stated 0.98, agreement n/a, evidence margin 5.00, calibrated 0.86

## Hypotheses (ranked)
1. config_change in payments (h1): A config change at 08:16:54 reduced bank_timeout_ms from 2000 to 50 ms, causing all bank calls to time out and produce 5xx errors starting at 08:17:00.
2. dependency_unavailable in payments (h2): The bank dependency became unavailable or slow, causing payments to error out.
3. code_change in payments (h3): A code change in the same release introduced a bug that caused 5xx errors.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments error_rate went up at 08:17:00, the earliest departure, before gateway and orders at 08:17:10. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): list_deploys showed the most recent payments release d-3d3 at 2026-10-10 08:16:54 by asha.k with message 'config: tune outbound timeouts for bank'. _[list_deploys c9]_
- **e3** (single, supports h1, usable): get_commit_diff for commit 669a68b0c8 showed config/settings.yaml changed bank_timeout_ms from 2000 to 50. _[get_commit_diff c10]_
- **e4** (single, supports h1, usable): search_logs for payments level=WARN query=timeout found 4x ERROR first 08:17:05 last 08:18:00: timeout after 50ms calling bank. _[search_logs c11]_
- **e5** (single, supports h1, usable): get_alert confirmed the HighErrorRate alert on payments fired at 08:17:45 UTC for payments 5xx ratio above 5% for 30s. _[get_alert c1]_

## Proposed action
rollback **payments** {'to_deploy': 'd-f54'} - status awaiting_approval, expires 07:18:57 UTC, needs role `approver`

## Summary
The root cause is a config_change in the payments service: a release at 08:16:54 reduced the bank_timeout_ms from 2000 to 50 ms. This caused all bank calls to time out, producing 5xx errors starting at 08:17:00. The gateway and orders service errors are downstream symptoms because they call payments. No resource exhaustion, database performance, or dependency unavailability was observed.

_Cost: 22866 tokens, 13 model calls, 12 tool calls, ₹0.2986, 8.3s_