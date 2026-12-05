# Preliminary investigation report: A6-sc-065-r1

**Root cause:** config change in **payments**. A config change in payments (release d-e92 at 23:50:47) rolled back the bank API credential to v6 instead of v7, causing 401 Unauthorized errors from 23:50:55 onward. This is a credential_failure caused by a config_change.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.76

## Hypotheses (ranked)
1. config_change in payments (h4): A config change in payments (release d-e92 at 23:50:47) rolled back the bank API credential to v6 instead of v7, causing 401 Unauthorized errors from 23:50:55 onward. This is a credential_failure caused by a config_change.
2. dependency_unavailable in payments (h1): payments began failing at 23:50:55 because its external bank dependency became unavailable, which then caused orders to fail and gateway to fail as downstream effects.
3. dependency_unavailable in orders (h2): orders began failing at 23:51:05 because one of its downstream calls (payments, inventory, or notifications) is timing out or erroring, but the earliest anomaly is in payments so payments is the more likely root cause.

## Evidence
- **e1** (investigator, supports h1, usable): The scan_anomalies call c5 showed payments error_rate went up at 23:50:55, which is the earliest anomaly and supports the timeline in h1. _[scan_anomalies c5]_
- **e2** (investigator, contradicts h1, usable): The query_metrics call c6 for payments dependency_up showed normal 1.00 with no sustained departure, contradicting the claim that the external bank dependency became unavailable. _[query_metrics c6]_
- **e3** (investigator, contradicts h1, usable): The search_logs call c7 for payments showed errors were 'upstream bank responded 401 Unauthorized; credential rejected', not a dependency unavailability. _[search_logs c7]_
- **e4** (investigator, contradicts h1, usable): The list_deploys call c8 showed a payments release d-e92 at 2026-10-19 23:50:47 with message 'ops: rotate bank API credentials', which is a config change just 7 seconds before the error spike. _[list_deploys c8]_
- **e5** (investigator, contradicts h1, usable): The get_commit_diff call c9 showed the commit 2eb80a6d90 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, confirming a credential misconfiguration. _[get_commit_diff c9]_
- **e6** (investigator, contradicts h2, values not found in raw result: ['55']): The search_logs call c10 for orders showed errors starting at 23:51:20, which is after the payments anomaly at 23:50:55, so orders cannot be the root cause. _[search_logs c10]_
- **e7** (investigator, contradicts h3, values not found in raw result: ['0.015', '0.016']): The search_logs call c11 for gateway showed only 1 error at 23:51:40, and the query_metrics call c12 for orders db_query_p95 showed no sustained departure from normal (0.015 to 0.016), contradicting a database performance root cause in orders. _[search_logs c11]_
- **e8** (investigator, supports h1, verifier: IRRELEVANT): The service graph shows payments depends on bank and is called by orders, which is called by gateway, matching the propagation path in h1. _[get_service_graph c13]_
- **e9** (investigator, supports h1, usable): Anomalies show payments error_rate went up at 23:50:55 (normal 0.002, now 0.302), orders at 23:51:05 (normal 0.001, now 0.264), and gateway at 23:51:20 (normal 0.002, now 0.233), confirming payments was first. _[scan_anomalies c14]_
- **e10** (investigator, supports h4, usable): list_deploys shows payments release d-e92 at 2026-10-19 23:50:47 with commit 2eb80a6d90 by dev.patel and message 'ops: rotate bank API credentials', which aligns with the config_change in h4. _[list_deploys c15]_
- **e11** (investigator, supports h1, usable): payments error_rate went up at 23:50:55 (normal 0.002, now 0.302), orders at 23:51:05 (normal 0.001, now 0.264), and gateway at 23:51:20 (normal 0.002, now 0.233), confirming the payments anomaly started first. _[scan_anomalies c17]_
- **e12** (investigator, supports h4, usable): payments release d-e92 at 23:50:47 (commit 2eb80a6d90, by dev.patel) is the only recent deploy before the incident, and its message is 'ops: rotate bank API credentials'. _[list_deploys c18]_
- **e13** (investigator, supports h1, usable): The service graph shows payments depends on bank and is called by orders, so a bank dependency failure in payments would propagate to orders and then gateway. _[get_alert c1]_
- **e14** (investigator, contradicts h2, verifier: INSUFFICIENT): The service graph shows orders calls payments, inventory, and notifications, so orders cannot be the root cause of a payments failure; the earliest anomaly is in payments. _[get_alert c1]_

## Proposed action
rollback **payments** {'to_deploy': 'd-cf7'} - status awaiting_approval, expires 09:32:59 UTC, needs role `approver`

## Summary
Hypothesis h4 is the only one directly supported by deploy and commit evidence showing a credential misconfiguration that explains the 401 errors and the propagation to orders and gateway. The contradictions to h1 are resolved by recognizing that the bank was reachable but rejected the bad credentials, making h1's dependency_unavailable claim invalid.

_Cost: 51698 tokens, 36 model calls, 18 tool calls, ₹0.7081, 23.8s_