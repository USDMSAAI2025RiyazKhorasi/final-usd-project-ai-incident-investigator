# Preliminary investigation report: C0-sc-062-r1

**Root cause:** credential failure in **payments**. The payments service deployed a rotated bank API credential (vault://bank/token/v6) that the upstream bank rejected with 401 Unauthorized, causing 5xx errors starting at 02:26:45 UTC.

**Gate:** pass  |  confidence: stated 0.99, agreement n/a, evidence margin 6.00, calibrated 0.82

## Hypotheses (ranked)
1. credential_failure in payments (h1): The payments service deployed a rotated bank API credential (vault://bank/token/v6) that the upstream bank rejected with 401 Unauthorized, causing 5xx errors starting at 02:26:45 UTC.
2. dependency_unavailable in orders (h2): Orders could be seen as failing because it calls payments, but its own error rate only rose after payments and it has no independent anomaly.
3. dependency_unavailable in gateway (h3): Gateway error rate rose after orders and payments, but it is only a downstream symptom with no independent root cause.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on payments fired at 02:27:21 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate departed from normal (up) at 02:26:45, before orders at 02:27:05 and gateway at 02:27:10. _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): The most recent release was payments at 2026-10-19 02:26:38 (commit 4ebcd101f3) by r.iyer: ops: rotate bank API credentials. _[list_deploys c14]_
- **e4** (single, supports h1, usable): Commit diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml. _[get_commit_diff c15]_
- **e5** (single, supports h1, usable): payments logs show 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected. _[search_logs c16]_
- **e6** (single, contradicts h2, usable): Service graph shows orders calls payments, so orders errors are a downstream symptom of payments failure. _[get_service_graph c3]_
- **e7** (single, contradicts h2, usable): orders latency_p95 normal 0.085 now 0.091 with no sustained departure, indicating orders itself is not slow. _[query_metrics c11]_
- **e8** (single, contradicts h2, usable): orders dependency_up normal 1.00 now 1.00 with no sustained departure, so orders dependencies are not down. _[query_metrics c12]_
- **e9** (single, contradicts h3, usable): gateway error_rate departed at 02:27:10, after payments and orders, and it is only a downstream caller. _[query_metrics c13]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e09'} - status awaiting_approval, expires 09:11:44 UTC, needs role `approver`

## Summary
The root cause is a credential failure in the payments service. A release at 02:26:38 rotated the bank API token to v6, which the upstream bank rejected with 401 Unauthorized starting at 02:26:45, causing a spike in payments 5xx errors. The orders and gateway error spikes are downstream symptoms because they call payments. No resource exhaustion, database performance, or config/code logic issues are present.

_Cost: 39648 tokens, 19 model calls, 17 tool calls, ₹0.5047, 7.1s_