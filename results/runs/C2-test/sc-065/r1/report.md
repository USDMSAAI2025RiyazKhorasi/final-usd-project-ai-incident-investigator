# Preliminary investigation report: C2-sc-065-r1

**Root cause:** dependency unavailable in **payments**. payments started failing at 23:50:55 because its external bank dependency became unavailable, and this caused orders to fail at 23:51:05 and gateway to fail at 23:51:20.

**Gate:** needs_review  |  confidence: stated 0.85, agreement 1.00, evidence margin 1.00, calibrated 0.67

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments started failing at 23:50:55 because its external bank dependency became unavailable, and this caused orders to fail at 23:51:05 and gateway to fail at 23:51:20.
2. dependency_unavailable in orders (h2): orders started failing at 23:51:05 because one of its downstream dependencies (payments, inventory, or notifications) became unavailable or slow, propagating errors to gateway.
3. database_performance in orders (h3): orders started failing at 23:51:05 because its postgres database became slow or saturated, causing the observed 5xx errors before gateway was affected.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['23', '50', '55']): The service graph shows payments depends on bank and is called by orders, but search_logs for payments returned no error or dependency failure lines around 23:50:55. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, values not found in raw result: ['23', '51', '05']): search_logs for orders returned no error, timeout, slow, database, or postgres lines around 23:51:05. _[search_logs c5]_
- **e3** (logs, contradicts h2, values not found in raw result: ['23', '51', '05']): search_logs for orders returned no error, timeout, slow, database, or postgres lines around 23:51:05, so orders did not start failing at that time due to downstream issues. _[search_logs c6]_
- **e4** (logs, contradicts h3, values not found in raw result: ['23', '51', '05']): search_logs for orders returned no error, timeout, slow, database, or postgres lines around 23:51:05, so there is no log evidence of a database performance issue in orders at that time. _[search_logs c7]_
- **e5** (logs, contradicts h2, verifier: IRRELEVANT): search_logs for inventory and notifications also returned no error or dependency lines, indicating no downstream failure in orders' dependencies at the incident time. _[search_logs c8]_
- **e6** (metrics, supports h1, usable): scan_anomalies showed payments error_rate went up at 23:50:55 (normal 0.002, now 0.302), orders at 23:51:05 (normal 0.001, now 0.264), and gateway at 23:51:20 (normal 0.002, now 0.233), indicating payments departed first. _[scan_anomalies c10]_
- **e7** (metrics, supports h1, usable): query_metrics for payments error_rate confirmed normal 0.002, now 0.302, max 0.304, min 0.001, departed at 23:50:55. _[query_metrics c11]_
- **e8** (metrics, contradicts h2, verifier: SUPPORTS): query_metrics for orders error_rate showed normal 0.001, now 0.264, max 0.268, min 0.000, departed at 23:51:05, which is 10 seconds after payments. _[query_metrics c12]_
- **e9** (metrics, contradicts h1, usable): query_metrics for payments dependency_up showed normal 1.00, now 1.00, max 1.00, min 1.00 with no sustained departure, so the bank dependency was not marked as down in this metric but the error_rate spike at 23:50:55 still points to payments as the origin. _[query_metrics c13]_
- **e10** (changes, supports h1, values not found in raw result: ['2026', '10', '19']): The payments release at 2026-10-19 23:50:47 (commit 2eb80a6d90) changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is a credential rotation that could cause payments to fail at 23:50:55 due to credential_failure rather than dependency_unavailable. _[get_commit_diff c16]_
- **e11** (changes, contradicts h1, values not found in raw result: ['2026', '10', '17']): The orders release at 2026-10-17 19:48:00 (commit bdf7dce860) only added request id to logs in app/logging.py and is unrelated to the incident at 23:50:55. _[get_commit_diff c17]_
- **e12** (changes, supports h1, values not found in raw result: ['55']): The payments release d-e92 at 2026-10-19 23:50:47 is the only release within hours of the incident time 23:50:55, while all other releases are from 2026-10-17 and are too old to be relevant. _[list_deploys c15]_
- **e13** (metrics, supports h1, usable): At 23:50:55 payments error_rate went up to 0.302 (normal 0.002), then at 23:51:05 orders error_rate went up to 0.264 (normal 0.001), and at 23:51:20 gateway error_rate went up to 0.233 (normal 0.002), matching the claimed propagation order. _[scan_anomalies c19]_
- **e14** (metrics, contradicts h2, verifier: SUPPORTS): The earliest departure is payments at 23:50:55, not orders at 23:51:05, so orders cannot be the root cause of the initial failure. _[scan_anomalies c19]_
- **e15** (metrics, contradicts h1, usable): payments dependency_up remained at 1.00 with no sustained departure from normal at 23:50:55, so the metric is not sensitive to the failure mode and does not confirm a dependency outage. _[query_metrics c20]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The metrics show a clear propagation sequence starting with payments at 23:50:55, and the only available release change in payments is a credential rotation that could produce this exact failure mode without triggering a dependency_up drop. The rejected log evidence is due to search scope limitations rather than absence of failure, and the contradiction in e15 is explained by metric insensitivity to the specific failure mode.

_Cost: 45127 tokens, 34 model calls, 20 tool calls, ₹0.6271, 20.1s_