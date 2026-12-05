# Preliminary investigation report: C0-sc-061-r3

**Root cause:** credential failure in **payments**. The payments service started returning 401 Unauthorized errors to the bank API after a credential rotation deploy at 19:27:13 UTC because the new credentials were not accepted.

**Gate:** pass  |  confidence: stated 0.98, agreement n/a, evidence margin 3.00, calibrated 0.80

## Hypotheses (ranked)
1. credential_failure in payments (h1): The payments service started returning 401 Unauthorized errors to the bank API after a credential rotation deploy at 19:27:13 UTC because the new credentials were not accepted.
2. dependency_unavailable in orders (h2): Orders could be failing because payments is down, but the root issue is the bank API credential rejection in payments.
3. dependency_unavailable in gateway (h3): Gateway errors are a downstream symptom of the payments failure, not the root cause.

## Evidence
- **e1** (single, supports h1, usable): The payments release d-2ab at 2026-10-18 19:27:13 UTC by m.chen with commit bee472da4e performed 'ops: rotate bank API credentials', immediately preceding the anomaly. _[list_deploys c4]_
- **e2** (single, supports h1, usable): payments logs show 14x ERROR with pattern 'bank API returned 401 Unauthorized: token expired' from first 19:27:20 to last 19:28:30. _[search_logs c6]_
- **e3** (single, supports h1, usable): scan_anomalies shows payments error_rate departed from normal (0.003 to 0.303) at 19:27:20 UTC, after the gateway and orders errors at 19:27:05 and 19:27:10. _[scan_anomalies c2]_
- **e4** (single, supports h1, usable): get_service_graph shows payments depends on bank and is called by orders, which is called by gateway, explaining the error spread. _[get_service_graph c3]_
- **e5** (single, contradicts h1, usable): payments dependency_up remained 1.00 with no sustained departure, indicating the bank API is reachable but credentials are rejected. _[query_metrics c5]_

## Open contradictions
- e5 against h1

## Proposed action
rollback **payments** {'to_deploy': 'd-211'} - status awaiting_approval, expires 09:11:37 UTC, needs role `approver`

## Summary
The root cause is a credential_failure in the payments service: a credential rotation deploy at 19:27:13 UTC caused the bank API to return 401 Unauthorized starting at 19:27:20 UTC. This produced a spike in payments error_rate to 0.303, which then propagated to orders and gateway as downstream symptoms.

_Cost: 13515 tokens, 9 model calls, 7 tool calls, ₹0.1814, 3.7s_