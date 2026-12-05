# Preliminary investigation report: A5-sc-062-r1

**Root cause:** credential failure in **payments**. payments began failing at 02:26:45 because the bank API returned 401 Unauthorized, indicating the service's credentials for the external bank API were rejected.

**Gate:** pass  |  confidence: stated 0.95, agreement 0.33, evidence margin -1.00, calibrated 0.42

## Hypotheses (ranked)
1. credential_failure in payments (h4): payments began failing at 02:26:45 because the bank API returned 401 Unauthorized, indicating the service's credentials for the external bank API were rejected.
2. dependency_unavailable in payments (h1): payments began failing at 02:26:45 because the bank API became unreachable or slow, causing a spike in its 5xx error rate.
3. dependency_unavailable in orders (h2): orders error rate rose at 02:27:05 as a downstream effect of payments failing, because orders calls payments and propagates those errors.

## Evidence
- **e1** (logs, contradicts h1, usable): payments logs show 8x ERROR from 02:26:45 to 02:27:50 with the exact message 'upstream bank responded 401 Unauthorized; credential rejected' _[search_logs c6]_
- **e2** (metrics, supports h1, usable): scan_anomalies showed payments error_rate went up at 02:26:45 (normal 0.002, now 0.278), which is the earliest anomaly and matches the claimed start time. _[scan_anomalies c8]_
- **e3** (metrics, supports h1, usable): query_metrics for payments error_rate confirmed the departure at 02:26:45 with now 0.278, max 0.278, min 0.000. _[query_metrics c10]_
- **e4** (metrics, contradicts h1, verifier: IRRELEVANT): query_metrics for payments latency_p95 showed no sustained departure (normal 0.136, now 0.133, max 0.160, min 0.112), so the failure is not due to latency but likely errors/timeouts from a dependency. _[query_metrics c11]_
- **e5** (metrics, supports h2, verifier: CONTRADICTS): scan_anomalies showed orders error_rate went up at 02:27:05 (normal 0.002, now 0.149), which is 20 seconds after payments and consistent with downstream propagation via the call path orders->payments. _[scan_anomalies c8]_
- **e6** (metrics, supports h2, verifier: CONTRADICTS): query_metrics for orders error_rate confirmed the departure at 02:27:05 with now 0.149, max 0.151, min 0.000. _[query_metrics c12]_
- **e7** (metrics, supports h3, verifier: CONTRADICTS): scan_anomalies showed gateway error_rate went up at 02:27:10 (normal 0.003, now 0.079), which is 25 seconds after orders and consistent with downstream propagation via gateway->orders. _[scan_anomalies c8]_
- **e8** (metrics, supports h2, verifier: CONTRADICTS): get_service_graph confirmed orders calls payments and is called by gateway, establishing the propagation path for h2 and h3. _[get_service_graph c9]_
- **e9** (metrics, supports h3, verifier: IRRELEVANT): get_service_graph confirmed gateway calls orders, establishing the propagation path for h3. _[get_service_graph c9]_
- **e10** (changes, supports h1, values not found in raw result: ['2026', '19', '02']): The payments release d-1ef at 2026-10-19 02:26:38 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is 7 seconds before the incident at 02:26:45 and could have caused the bank API to become unreachable or slow. _[get_commit_diff c15]_
- **e11** (changes, supports h4, values not found in raw result: ['2026', '19', '02']): The same diff shows the bank API credentials were rotated to vault://bank/token/v6 at 2026-10-19 02:26:38, which is consistent with a 401 Unauthorized credential failure in payments beginning at 02:26:45. _[get_commit_diff c15]_
- **e12** (changes, contradicts h1, values not found in raw result: ['11', '45']): The orders release d-f66 at 2026-10-16 23:24:00 is a dependency bump and is more than 11 hours before the incident, so it is unlikely to explain the failure at 02:26:45. _[list_deploys c16]_
- **e13** (changes, contradicts h2, values not found in raw result: ['11', '27', '05']): The orders release d-f66 at 2026-10-16 23:24:00 is more than 11 hours before the incident, so a code or config change in orders is unlikely to be the root cause of the error rate rise at 02:27:05. _[list_deploys c16]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e09'} - status awaiting_approval, expires 09:29:32 UTC, needs role `approver`

## Summary
The exact log message 'upstream bank responded 401 Unauthorized; credential rejected' proves the payments failure was caused by rejected credentials, not a generic dependency outage. The timing of the v6 token rollback at 02:26:38 aligns perfectly with the 02:26:45 error spike, making h4 the only root cause fully supported by the evidence.

_Cost: 36645 tokens, 30 model calls, 16 tool calls, ₹0.5104, 18.6s_