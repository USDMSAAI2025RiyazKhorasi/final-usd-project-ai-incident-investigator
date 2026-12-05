# Preliminary investigation report: C0-sc-032-r1

**Root cause:** config change in **payments**. A config change in the 08:16:54 UTC release reduced bank_timeout_ms from 2000 to 50 ms, causing bank call timeouts and 5xx errors starting at 08:17:00.

**Gate:** pass  |  confidence: stated 0.98, agreement n/a, evidence margin 4.00, calibrated 0.86

## Hypotheses (ranked)
1. config_change in payments (h1): A config change in the 08:16:54 UTC release reduced bank_timeout_ms from 2000 to 50 ms, causing bank call timeouts and 5xx errors starting at 08:17:00.
2. dependency_unavailable in payments (h2): The bank dependency could be seen as unavailable due to the aggressive 50ms timeout, but the root cause is the config change that made it appear so.
3. code_change in orders (h3): Orders error rate rose at 08:17:10, but this is a downstream symptom of payments failing, not an independent root cause.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on payments fired at 08:17:45 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate departed from normal (0.002 to 0.195) at 08:17:00, before gateway and orders at 08:17:10. _[scan_anomalies c3]_
- **e3** (single, supports h1, usable): payments release d-3d3 at 2026-10-10 08:16:54 by asha.k is the most recent deploy, with commit 669a68b0c8. _[list_deploys c7]_
- **e4** (single, supports h1, usable): Commit 669a68b0c8 changed bank_timeout_ms from 2000 to 50 in config/settings.yaml. _[get_commit_diff c8]_
- **e5** (single, supports h1, usable): payments logs show 4x ERROR 'timeout after 50ms calling bank' from first 08:17:05 to last 08:18:00. _[search_logs c9]_
- **e6** (single, contradicts h1, usable): payments latency_p95 remained normal (0.105-0.157) with no sustained departure, indicating the issue is not slowness but errors. _[query_metrics c5]_

## Open contradictions
- e6 against h1

## Proposed action
rollback **payments** {'to_deploy': 'd-f54'} - status awaiting_approval, expires 07:18:51 UTC, needs role `approver`

## Summary
The root cause is a config_change in the payments service: a release at 08:16:54 UTC changed bank_timeout_ms from 2000 to 50 ms. This caused bank call timeouts starting at 08:17:05, leading to a spike in payments error_rate to 0.195 at 08:17:00 and triggering the HighErrorRate alert at 08:17:45. Gateway and orders errors at 08:17:10 are downstream symptoms.

_Cost: 20712 tokens, 12 model calls, 10 tool calls, ₹0.2756, 9.4s_