# Preliminary investigation report: C0-sc-034-r3

**Root cause:** config change in **payments**. The bank_timeout_ms config was reduced from 2000ms to 50ms in a release at 22:09:15 UTC, causing all bank calls to time out and produce 5xx errors starting at 22:09:25 UTC.

**Gate:** pass  |  confidence: stated 0.98, agreement n/a, evidence margin 4.00, calibrated 0.86

## Hypotheses (ranked)
1. config_change in payments (h1): The bank_timeout_ms config was reduced from 2000ms to 50ms in a release at 22:09:15 UTC, causing all bank calls to time out and produce 5xx errors starting at 22:09:25 UTC.
2. dependency_unavailable in payments (h2): The bank external API could be considered unavailable due to the 50ms timeout, but the actual issue is the misconfigured timeout value, not a network outage.
3. code_change in orders (h3): Orders error rate rose after payments, but orders has no recent deploy and its errors are a direct symptom of payments failing.

## Evidence
- **e1** (single, supports h1, usable): The most recent payments release d-d5c was deployed at 2026-10-10 22:09:15 UTC by dev.patel with message 'config: tune outbound timeouts for bank'. _[list_deploys c11]_
- **e2** (single, supports h1, usable): The commit diff shows config/settings.yaml changed bank_timeout_ms from 2000 to 50. _[get_commit_diff c12]_
- **e3** (single, supports h1, usable): Payments logs show 12x ERROR 'timeout after 50ms calling bank' from 22:09:45 to 22:10:45. _[search_logs c13]_
- **e4** (single, supports h1, usable): scan_anomalies shows payments error_rate went up at 22:09:25, before orders at 22:09:30 and gateway at 22:09:55. _[scan_anomalies c3]_

## Proposed action
rollback **payments** {'to_deploy': 'd-a7b'} - status awaiting_approval, expires 07:22:35 UTC, needs role `approver`

## Summary
The root cause is a config_change in the payments service: a release at 22:09:15 UTC reduced bank_timeout_ms from 2000ms to 50ms. This caused all bank calls to time out, producing 5xx errors starting at 22:09:25 UTC. The orders and gateway error spikes are downstream symptoms. No resource exhaustion, database performance, or dependency unavailability issues were found.

_Cost: 29125 tokens, 16 model calls, 14 tool calls, ₹0.3733, 6.8s_