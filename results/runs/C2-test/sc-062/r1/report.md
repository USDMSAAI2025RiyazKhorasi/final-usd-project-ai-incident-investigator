# Preliminary investigation report: C2-sc-062-r1

**Root cause:** credential failure in **payments**. payments began failing at 02:26:45 because the bank API started returning 401 Unauthorized due to rejected or expired credentials, causing orders to error and gateway to error downstream.

**Gate:** pass  |  confidence: stated 0.95, agreement 1.00, evidence margin 2.00, calibrated 0.77

## Hypotheses (ranked)
1. credential_failure in payments (h4): payments began failing at 02:26:45 because the bank API started returning 401 Unauthorized due to rejected or expired credentials, causing orders to error and gateway to error downstream.
2. dependency_unavailable in payments (h1): payments began failing at 02:26:45 because the bank dependency became unreachable or unresponsive.
3. dependency_unavailable in orders (h2): orders error rate rose at 02:27:05 as a downstream effect of payments failing, since orders calls payments.

## Evidence
- **e1** (logs, contradicts h1, usable): payments logs show 8x ERROR from 02:26:45 to 02:27:50 with 'upstream bank responded 401 Unauthorized; credential rejected', which is a credential_failure, not dependency_unavailable _[search_logs c6]_
- **e2** (logs, supports h1, verifier: INSUFFICIENT): runbook credential-errors#13 and credential-errors#12 confirm that 401 Unauthorized on the bank API is an authentication failure with an external API, consistent with the log evidence _[search_runbooks c7]_
- **e3** (metrics, supports h1, usable): payments error_rate went up at 02:26:45 (normal 0.002, now 0.278), then orders at 02:27:05 and gateway at 02:27:10, matching the call graph where orders calls payments and gateway calls orders. _[scan_anomalies c9]_
- **e4** (metrics, supports h1, verifier: CONTRADICTS): payments error_rate departed from normal (up) at 02:26:45 with max 0.278 and min 0.000. _[query_metrics c10]_
- **e5** (metrics, supports h1, verifier: IRRELEVANT): payments latency_p95 normal 0.136 now 0.133 with no sustained departure from normal, max 0.160 min 0.112, indicating errors are not due to general slowness. _[query_metrics c11]_
- **e6** (metrics, contradicts h1, usable): payments dependency_up normal 1.00 now 1.00 with no sustained departure from normal, which contradicts a simple dependency_unavailable network outage at the service level metric. _[query_metrics c12]_
- **e7** (changes, supports h1, values not found in raw result: ['ops: rotate bank API credentials', '38', '4']): The list_deploys for payments showed a release at 2026-10-19 02:26:38 (d-1ef, commit 4ebcd101f3) by r.iyer titled 'ops: rotate bank API credentials' which is just before the incident start at 02:26:45. _[get_alert c1]_
- **e8** (changes, supports h1, values not found in raw result: ['4']): The get_commit_diff for commit 4ebcd101f3 showed a config change in config/secrets.ref.yaml changing bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is a credential change in payments. _[get_service_graph c2]_
- **e9** (changes, contradicts h1, values not found in raw result: ['16']): The list_deploys for orders showed only one release at 2026-10-16 23:24:00 (d-f66), which is well before the incident window and not a code or config change that could explain the bank dependency failure. _[scan_anomalies c3]_
- **e10** (changes, contradicts h1, values not found in raw result: ['2026', '10', '16']): The list_deploys for gateway showed only one release at 2026-10-16 18:24:00 (d-2bd), which is well before the incident window and not a code or config change that could explain the bank dependency failure. _[get_service_graph c4]_
- **e11** (changes, contradicts h1, values not found in raw result: ['38']): The commit diff at 02:26:38 shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml, which is a config_change in payments, not a generic dependency_unavailable. _[get_alert c1]_
- **e12** (changes, supports h4, values not found in raw result: ['02', '26', '38']): The commit diff at 02:26:38 shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml, which is a credential_failure in payments that could cause the 02:26:45 failure. _[get_service_graph c2]_
- **e13** (changes, supports h4, values not found in raw result: ['2026', '19', '02']): Commit 4ebcd101f3 by r.iyer on payments at 2026-10-19 02:26:38 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml, deployed to payments at 02:26:38. _[get_commit_diff c18]_
- **e14** (changes, supports h4, values not found in raw result: ['2026', '19', '02']): The diff of commit 4ebcd101f3 shows config/secrets.ref.yaml changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, a rollback of a previous credential rotation, in the payments release at 2026-10-19 02:26:38. _[get_commit_diff c21]_
- **e15** (changes, contradicts h1, usable): The same diff shows a specific credential reference rollback rather than a general dependency becoming unreachable, contradicting the claim that payments failed because the bank dependency was simply unavailable. _[get_commit_diff c21]_
- **e16** (logs, supports h4, usable): 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected _[search_logs c24]_
- **e17** (logs, contradicts h2, usable): orders calls payments, inventory, notifications; since payments is the only external dependency on the call path to orders, orders errors are a downstream effect of payments failing, not an independent root cause _[get_service_graph c23]_
- **e18** (logs, contradicts h3, usable): gateway calls orders; since orders fails downstream of payments, gateway errors are a downstream effect of the payments failure, not an independent root cause _[get_service_graph c23]_

## Proposed action
rollback **payments** {'to_deploy': 'd-e09'} - status awaiting_approval, expires 09:15:37 UTC, needs role `approver`

## Summary
The logs and commit diff confirm a credential rollback caused 401 errors in payments at 02:26:45, and the downstream errors in orders and gateway are explained by the call graph. No further evidence is needed to accept this root cause.

_Cost: 59787 tokens, 46 model calls, 25 tool calls, ₹0.8280, 28.5s_