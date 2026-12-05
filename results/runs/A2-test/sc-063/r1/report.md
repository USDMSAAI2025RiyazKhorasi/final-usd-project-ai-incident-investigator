# Preliminary investigation report: A2-sc-063-r1

**Root cause:** credential failure in **payments**. payments is failing because its bank API token expired, causing 401 Unauthorized errors on charge and refund requests starting at 09:06:10 UTC.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.78

## Hypotheses (ranked)
1. credential_failure in payments (h4): payments is failing because its bank API token expired, causing 401 Unauthorized errors on charge and refund requests starting at 09:06:10 UTC.
2. dependency_unavailable in payments (h1): payments is failing because its downstream dependency (bank) is unreachable or timing out, causing the 5xx surge.
3. dependency_unavailable in orders (h2): orders error rate rose after payments because it calls payments and is now receiving errors/timeouts from it, making it a secondary symptom rather than the root cause.

## Evidence
- **e1** (logs, contradicts h1, usable): payments logs from 09:06:10 to 09:07:05 show 9x ERROR 'charge failed: 401 Unauthorized from bank gateway (expired token)' which is a credential failure, not an unreachable or timing-out dependency. _[search_logs c4]_
- **e2** (logs, contradicts h1, values not found in raw result: ['dependency unavailable']): payments logs show only 9x bank 401 errors and 6x internal POST /refund 500 and 5x POST /charge 500 with no connection timeouts or 'dependency unavailable' messages. _[search_logs c7]_
- **e3** (metrics, supports h1, usable): At 09:06:05 payments error_rate went up to 0.802 (normal 0.002), at 09:06:10 orders error_rate went up to 0.450 (normal 0.014), and at 09:06:30 gateway error_rate went up to 0.243 (normal 0.003). _[scan_anomalies c10]_
- **e4** (metrics, supports h1, usable): payments error_rate maxed at 0.804 and min at 0.000 with a departure at 09:06:05. _[query_metrics c11]_
- **e5** (metrics, contradicts h1, usable): payments latency_p95 max was 0.190 and min 0.149 with no sustained departure from normal (normal 0.168), so the failure is not a latency spike. _[query_metrics c12]_
- **e6** (metrics, contradicts h1, usable): payments dependency_up remained 1.00 with no sustained departure from normal, so the bank is not reported as down in this metric. _[query_metrics c13]_
- **e7** (metrics, contradicts h2, usable): orders error_rate rose at 09:06:10, five seconds after payments, so orders is a secondary symptom rather than the root cause. _[scan_anomalies c10]_
- **e8** (metrics, contradicts h3, usable): gateway error_rate rose at 09:06:30, twenty seconds after payments, so gateway is a secondary symptom rather than the root cause. _[scan_anomalies c10]_
- **e9** (metrics, contradicts h4, values not found in raw result: ['401']): payments latency_p95 shows no sustained departure from normal, which is inconsistent with a sudden credential failure causing 401 errors that would likely produce latency or error patterns not fully captured here. _[query_metrics c12]_
- **e10** (metrics, contradicts h4, values not found in raw result: ['401']): dependency_up remained 1.00 with no sustained departure from normal, which contradicts a bank API token expiration causing 401 Unauthorized errors. _[query_metrics c13]_
- **e11** (changes, supports h4, values not found in raw result: ['06']): The payments release d-483 at 2026-10-19 09:05:58 by dev.patel had message 'ops: rotate bank API credentials' and is the most recent release before the incident start at 09:06:10 UTC. _[list_deploys c14]_
- **e12** (changes, supports h4, usable): The commit diff for 5174884d20 changed config/secrets.ref.yaml from bank_token_ref: vault://bank/token/v7 to bank_token_ref: vault://bank/token/v6, which is a config change that could cause a credential failure on bank API calls. _[get_commit_diff c15]_
- **e13** (changes, contradicts h1, usable): The most recent payments release was a credential rotation at 09:05:58 UTC, not a change that would make the bank dependency unavailable, so a generic dependency_unavailable in payments is less likely than a credential_failure. _[list_deploys c14]_
- **e14** (changes, contradicts h2, usable): The service graph shows orders calls payments, so orders error rate rising after payments is a secondary symptom, not the root cause. _[get_service_graph c16]_
- **e15** (changes, contradicts h1, values not found in raw result: ['483', '09', '05']): The d-483 release at 09:05:58 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is a rollback to the older token version rather than an update to a valid new token. _[get_commit_diff c20]_
- **e16** (changes, supports h4, values not found in raw result: ['483', '09', '05']): The d-483 release at 09:05:58 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, confirming a credential rotation that rolled back to v6 at 09:05:58 UTC. _[get_commit_diff c20]_
- **e17** (logs, contradicts h1, usable): The payments log stream shows no connection or timeout errors before 09:06:10; the first errors at 09:06:10 are 401 Unauthorized from bank gateway (expired token), and the only earlier pattern is a POST /refund 500 at 09:06:20, which is after the 401s began. _[search_logs c23]_
- **e18** (logs, supports h4, usable): The payments log stream shows 9x ERROR from 09:06:10 to 09:07:05 with first and last at 09:06:10 and 09:07:05 stating 'charge failed: 401 Unauthorized from bank gateway (expired token)', matching the h4 claim that the bank API token expired and caused 401 errors starting at 09:06:10 UTC. _[search_logs c23]_

## Proposed action
rollback **payments** {'to_deploy': 'd-3c2'} - status awaiting_approval, expires 09:24:08 UTC, needs role `approver`

## Summary
The evidence directly links the 09:05:58 credential rotation rollback to the 09:06:10 401 errors in payments logs, and the subsequent error rate spikes in orders and gateway are clearly secondary symptoms on the call path. The contradictions are resolved by recognizing that a credential failure causes immediate authentication rejections without latency spikes or dependency unavailability.

_Cost: 46468 tokens, 31 model calls, 23 tool calls, ₹0.6595, 18.4s_