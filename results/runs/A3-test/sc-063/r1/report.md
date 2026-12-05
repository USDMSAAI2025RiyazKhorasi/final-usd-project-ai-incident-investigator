# Preliminary investigation report: A3-sc-063-r1

**Root cause:** config change in **payments**. The payments release d-483 rotated bank API credentials from vault://bank/token/v7 to vault://bank/token/v6, which likely caused a credential_failure with the bank dependency, leading to the error_rate spike at 09:06:05.

**Gate:** needs_review  |  confidence: stated 0.92, agreement 1.00, evidence margin 1.00, calibrated 0.70

## Hypotheses (ranked)
1. config_change in payments (h5): The payments release d-483 rotated bank API credentials from vault://bank/token/v7 to vault://bank/token/v6, which likely caused a credential_failure with the bank dependency, leading to the error_rate spike at 09:06:05.
2. dependency_unavailable in payments (h1): The bank dependency became unreachable, causing payments to return 5xx errors and triggering the high error rate alert.
3. dependency_unavailable in orders (h2): Orders is experiencing elevated errors because it calls the now-failing payments service, making it a downstream symptom rather than the root cause.

## Evidence
- **e1** (logs, supports h1, usable): payments service logs show 9x ERROR first 09:06:10 last 09:07:05: charge failed: 401 Unauthorized from bank gateway (expired token), directly indicating a bank dependency failure at the incident time. _[search_logs c5]_
- **e2** (logs, contradicts h2, usable): payments service has its own direct bank dependency failure starting at 09:06:10, so orders errors are a downstream symptom rather than the root cause. _[search_logs c5]_
- **e3** (logs, contradicts h3, usable): gateway errors are downstream of orders and payments, and the root cause is the bank dependency failure in payments, not gateway itself. _[search_logs c5]_
- **e4** (metrics, contradicts h1, usable): At 09:06:05 payments error_rate went up to 0.802 (normal 0.002), at 09:06:10 orders error_rate went up to 0.450 (normal 0.014), and at 09:06:30 gateway error_rate went up to 0.243 (normal 0.003), showing payments departed first and is the root cause, not a downstream symptom. _[scan_anomalies c10]_
- **e5** (metrics, contradicts h1, usable): payments dependency_up remained 1.00 with no sustained departure from normal, contradicting the claim that the bank dependency became unreachable. _[query_metrics c11]_
- **e6** (metrics, contradicts h1, usable): payments latency_p95 remained 0.162 with no sustained departure from normal (normal 0.168), contradicting the claim that the bank became slow. _[query_metrics c12]_
- **e7** (metrics, contradicts h1, usable): payments db_pool_in_use remained 2.64 with no sustained departure from normal (normal 3.12), ruling out resource exhaustion as the cause of the error spike. _[query_metrics c13]_
- **e8** (changes, supports h1, usable): The payments release d-483 at 2026-10-19 09:05:58 by dev.patel is an 'ops: rotate bank API credentials' change, which directly relates to a potential credential_failure with the bank dependency. _[list_deploys c15]_
- **e9** (changes, supports h1, usable): The commit diff for 5174884d20 shows config/secrets.ref.yaml changed from bank_token_ref: vault://bank/token/v7 to bank_token_ref: vault://bank/token/v6, indicating a config_change in payments that could cause a credential_failure with the bank. _[get_commit_diff c16]_
- **e10** (changes, contradicts h2, usable): The service graph shows orders calls payments, so orders errors are a downstream symptom of payments failure, not the root cause. _[get_alert c1]_
- **e11** (changes, contradicts h3, usable): The service graph shows gateway calls orders which calls payments, so gateway errors are a downstream symptom of the payments failure, not the root cause. _[get_alert c1]_
- **e12** (changes, supports h1, usable): The d-483 release for payments on 2026-10-19 09:05:58 is by dev.patel with commit 5174884d20 and message 'ops: rotate bank API credentials', which directly changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6. _[list_deploys c19]_
- **e13** (changes, supports h1, usable): The diff for commit 5174884d20 shows only one file changed (config/secrets.ref.yaml) with a single line change: bank_token_ref: vault://bank/token/v7 to bank_token_ref: vault://bank/token/v6. _[get_commit_diff c20]_
- **e14** (changes, supports h5, usable): The diff confirms the config_change in payments d-483 rotated bank API credentials from vault://bank/token/v7 to vault://bank/token/v6, which is consistent with a credential_failure causing the error_rate spike at 09:06:05. _[get_commit_diff c20]_
- **e15** (metrics, contradicts h1, usable): payments dependency_up was 1.00 with no sustained departure from normal in the window 09:05:50 to 09:06:15. _[query_metrics c22]_
- **e16** (metrics, contradicts h1, usable): payments latency_p95 was 0.162 with no sustained departure from normal in the window 09:05:50 to 09:06:15. _[query_metrics c23]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The config_change in h5 directly explains the 401 Unauthorized log and the error_rate spike, while the dependency_up and latency metrics are consistent with a credential rejection rather than an unavailable or slow dependency. The downstream errors in orders and gateway are explained as symptoms of the payments failure.

_Cost: 45589 tokens, 30 model calls, 23 tool calls, ₹0.6455, 16.7s_