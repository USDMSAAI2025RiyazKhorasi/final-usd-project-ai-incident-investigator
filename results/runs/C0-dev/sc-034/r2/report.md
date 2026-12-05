# Preliminary investigation report: C0-sc-034-r2

**Root cause:** config change in **payments**. The payments service had a config change that reduced bank_timeout_ms from 2000 to 50, causing timeouts to the bank dependency and a spike in 5xx errors.

**Gate:** pass  |  confidence: stated 0.99, agreement n/a, evidence margin 3.00, calibrated 0.85

## Hypotheses (ranked)
1. config_change in payments (h1): The payments service had a config change that reduced bank_timeout_ms from 2000 to 50, causing timeouts to the bank dependency and a spike in 5xx errors.
2. dependency_unavailable in orders (h2): Orders could be seen as affected because it calls payments, but its own error rate and latency are normal, so it is a symptom, not the root cause.
3. dependency_unavailable in gateway (h3): Gateway error rate increased but it is only a downstream symptom of the payments failure, with no independent anomaly.

## Evidence
- **e1** (single, supports h1, usable): The payments release at 2026-10-10 22:09:15 (commit 7fcdc9f79a by dev.patel) changed config/settings.yaml bank_timeout_ms from 2000 to 50. _[list_deploys c10]_
- **e2** (single, supports h1, usable): The HighErrorRate alert on payments fired at 2026-10-10 22:10:17 UTC because payments 5xx ratio exceeded 5% for 30s. _[get_alert c1]_
- **e3** (single, supports h1, usable): payments error_rate departed from normal (0.001 to 0.211) at 2026-10-10 22:09:25, before the alert at 22:10:17. _[scan_anomalies c3]_
- **e4** (single, supports h1, usable): payments logs show 12x ERROR 'timeout after 50ms calling bank' from 2026-10-10 22:09:45 to 2026-1010 22:10:45. _[search_logs c12]_
- **e5** (single, contradicts h1, usable): payments dependency_up remained 1.00 with no sustained departure, indicating the bank is reachable but the timeout is too short. _[query_metrics c5]_

## Open contradictions
- e5 against h1

## Proposed action
rollback **payments** {'to_deploy': 'd-a7b'} - status awaiting_approval, expires 07:22:28 UTC, needs role `approver`

## Summary
The root cause is a config_change in the payments service at 22:09:15 UTC that reduced bank_timeout_ms from 2000 to 50, causing the bank dependency to time out and produce 5xx errors starting at 22:09:25. The HighErrorRate alert on payments at 22:10:17 is a direct symptom. Orders and gateway are downstream symptoms with no independent root cause.

_Cost: 28045 tokens, 16 model calls, 13 tool calls, ₹0.3589, 6.4s_