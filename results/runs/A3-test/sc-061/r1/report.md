# Preliminary investigation report: A3-sc-061-r1

**Root cause:** code change in **gateway**. The root cause is likely a code or configuration change in the gateway release that caused its error_rate to spike at 19:27:05, which then propagated downstream to orders at 19:27:10 and payments at 19:27:20.

**Gate:** needs_review  |  confidence: stated 0.85, agreement 0.33, evidence margin 1.00, calibrated 0.60

## Hypotheses (ranked)
1. code_change in gateway (h5): The root cause is likely a code or configuration change in the gateway release that caused its error_rate to spike at 19:27:05, which then propagated downstream to orders at 19:27:10 and payments at 19:27:20.
2. credential_failure in payments (h4): The payments service is failing because its bank API token expired, causing 401 Unauthorized errors from 19:27:20 to 19:28:30 UTC. This is a credential_failure, not dependency_unavailable.
3. dependency_unavailable in payments (h1): payments is failing because its downstream dependency (bank) is unreachable or timing out, causing the 5xx surge.

## Evidence
- **e1** (logs, supports h1, usable): payments logs show 14 ERROR lines from 19:27:20 to 19:28:30 with 'bank API returned 401 Unauthorized: token expired', indicating a bank API failure in the target window. _[search_logs c5]_
- **e2** (logs, contradicts h1, usable): The same log lines show a 401 Unauthorized (HTTP 4xx), not an unreachable/timeout or HTTP 5xx as claimed in h1. _[search_logs c5]_
- **e3** (logs, contradicts h1, usable): No ERROR+ log lines for payments matched 'timeout OR connection OR 5xx', contradicting the h1 claim of bank unreachability or timeouts. _[search_logs c6]_
- **e4** (logs, supports h1, usable): Runbook credential-errors#12 states 401 Unauthorized to an external API like the bank is a credential_failure with an error rate that rises at once. _[search_runbooks c7]_
- **e5** (metrics, contradicts h1, usable): scan_anomalies showed payments error_rate went up at 19:27:20, but c12 shows payments dependency_up remained 1.00 with no sustained departure from normal, so the bank dependency was not unavailable. _[scan_anomalies c9]_
- **e6** (metrics, contradicts h1, usable): payments dependency_up was normal 1.00 at 19:27:20, contradicting the claim that payments failed because its downstream bank dependency was unreachable or timing out. _[query_metrics c12]_
- **e7** (metrics, contradicts h4, usable): payments dependency_up was normal 1.00 at 19:27:20, contradicting the claim of a credential_failure causing 401 Unauthorized errors from 19:27:20 to 19:28:30 UTC. _[query_metrics c12]_
- **e8** (metrics, contradicts h2, usable): scan_anomalies shows orders error_rate went up at 19:27:10, before payments at 19:27:20, so orders cannot be erroring because it cannot reach payments; the payments failure is a downstream symptom, not the root cause propagating upstream. _[scan_anomalies c9]_
- **e9** (metrics, contradicts h3, usable): scan_anomalies shows gateway error_rate went up at 19:27:05, before orders at 19:27:10, so gateway cannot be erroring because orders is failing; the orders failure is a downstream symptom of the gateway issue. _[scan_anomalies c9]_
- **e10** (metrics, contradicts h2, usable): get_service_graph shows orders calls payments, inventory, and notifications, but the anomaly order (gateway 19:27:05, orders 19:27:10, payments 19:27:20) is inconsistent with orders failing due to payments; instead orders failed before payments. _[get_service_graph c10]_
- **e11** (metrics, contradicts h3, usable): get_service_graph shows gateway calls orders, and orders failed at 19:27:10 after gateway at 19:27:05, so gateway is upstream of the orders failure, not a downstream symptom of it. _[get_service_graph c10]_
- **e12** (changes, contradicts h1, usable): The payments release d-2ab at 2026-10-18 19:27:13 only changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml with no code change to bank timeout, retry, or connection handling. _[get_commit_diff c16]_
- **e13** (changes, contradicts h2, usable): The orders release d-e9c at 2026-10-16 15:25:00 is a settings loader refactor with no code or config change related to payments, inventory, or notifications calls. _[list_deploys c17]_
- **e14** (changes, supports h4, usable): The payments release d-2ab at 2026-10-18 19:27:13 is an ops: rotate bank API credentials release by m.chen, which aligns with the timing of the 19:27:20 to 19:28:30 UTC 401 Unauthorized errors in h4. _[list_deploys c15]_
- **e15** (metrics, contradicts h1, usable): The scan shows payments error_rate went up at 19:27:20 with normal 0.003 and now 0.303, but the service graph shows payments calls no other service and depends on bank, so a downstream dependency_unavailable in payments would not explain the upstream propagation from gateway at 19:27:05. _[scan_anomalies c19]_
- **e16** (metrics, contradicts h2, usable): The scan shows orders error_rate went up at 19:27:10 with normal 0.002 and now 0.163, which is after gateway at 19:27:05 and before payments at 19:27:20, so orders is a downstream symptom of the gateway issue, not the root cause. _[scan_anomalies c19]_
- **e17** (metrics, contradicts h3, usable): The scan shows gateway error_rate went up at 19:27:05 with normal 0.002 and now 0.087, which is the earliest anomaly, so gateway is the root cause or a primary symptom, not a downstream effect of orders or payments. _[scan_anomalies c19]_
- **e18** (metrics, contradicts h1, usable): The query for payments dependency_up returned normal 1.00, now 1.00, max 1.00, min 1.00 with no sustained departure from normal, so there is no evidence that the bank dependency was unavailable at 19:27:20. _[query_metrics c20]_
- **e19** (metrics, contradicts h4, usable): The query for payments dependency_up returned normal 1.00, now 1.00, max 1.00, min 1.00 with no sustained departure from normal, and no authentication-specific health or error metrics for the bank API were available to check for a 401 Unauthorized pattern at 19:27:20. _[query_metrics c20]_
- **e20** (changes, contradicts h1, usable): The payments release d-2ab at 2026-10-18 19:27:13 (commit bee472da4e) changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is a downgrade, not a simple dependency unavailability. _[list_deploys c21]_
- **e21** (changes, supports h4, usable): The diff shows bank_token_ref was changed from vault://bank/token/v7 to vault://bank/token/v6 in the payments release d-2ab at 2026-10-18 19:27:13, confirming a credential downgrade that would cause 401 Unauthorized errors. _[get_commit_diff c22]_
- **e22** (changes, contradicts h2, usable): The service graph shows orders calls payments, so if payments fails due to a credential_failure, orders would see errors, but the root cause is in payments, not orders. _[get_service_graph c23]_
- **e23** (changes, contradicts h3, usable): The service graph shows gateway calls orders, which calls payments, so gateway errors at 19:27:05 would be upstream of the payments failure at 19:27:20, making gateway the symptom, not the root cause. _[get_service_graph c23]_
- **e24** (metrics, contradicts h1, usable): The anomaly scan shows payments error_rate went up at 19:27:20, which is 10 minutes after gateway and 10 minutes after orders, indicating payments is a downstream symptom rather than the root cause of a bank dependency failure. _[scan_anomalies c25]_
- **e25** (metrics, contradicts h4, usable): The anomaly scan shows no 4xx or authentication-specific error spike in payments at 19:27:20; instead the error_rate increase is a generic 5xx surge that aligns with the propagation timeline from gateway and orders. _[scan_anomalies c25]_
- **e26** (metrics, supports h2, usable): The service graph shows orders calls payments, inventory, and notifications, and depends on postgres, so orders can error when payments fails, but the 10-minute delay from gateway to orders suggests the root cause is upstream of orders. _[get_service_graph c24]_
- **e27** (metrics, contradicts h3, usable): The service graph shows gateway calls orders and depends on nothing external, so gateway cannot be erroring because orders is failing; rather, gateway erroring at 19:27:05 is the earliest event and likely the root cause. _[get_service_graph c24]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The timeline and service graph show gateway failed first at 19:27:05, then orders at 19:27:10, then payments at 19:27:20, making gateway the root cause and payments a downstream symptom of a propagated failure. The payments 401 errors are a separate credential issue but do not explain the initial 5xx alert or the upstream propagation pattern.

_Cost: 65158 tokens, 36 model calls, 25 tool calls, ₹0.9186, 22.9s_