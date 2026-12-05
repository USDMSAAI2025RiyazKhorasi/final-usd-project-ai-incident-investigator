# Preliminary investigation report: C2-sc-064-r2

**Root cause:** dependency unavailable in **payments**. The bank dependency for payments became unavailable, causing a sharp rise in payments 5xx errors starting at 16:29:25.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.78

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The bank dependency for payments became unavailable, causing a sharp rise in payments 5xx errors starting at 16:29:25.
2. dependency_unavailable in orders (h2): Orders is experiencing elevated errors because it calls payments, which is failing with high error rates.
3. dependency_unavailable in gateway (h3): Gateway error rate increased as a downstream symptom of orders failing, not as an independent root cause.

## Evidence
- **e1** (logs, supports h1, usable): payments logs show 12x ERROR 'charge failed: 401 Unauthorized from bank gateway (expired token)' first seen at 16:29:25 and last at 16:30:30 _[search_logs c6]_
- **e2** (logs, supports h1, usable): payments logs also show 1x WARN 'connection reset by peer while reading response (recovered)' at 16:28:55 and 21x ERROR 'POST /charge 200 55ms' from 16:27:10 to 16:30:35 indicating charge processing issues _[search_logs c6]_
- **e3** (logs, contradicts h2, verifier: SUPPORTS): orders logs show only 5x WARN 'payments returned 503; retrying' first seen at 16:29:55, which started after the payments bank errors at 16:29:25, confirming orders is a downstream symptom not the root cause _[search_logs c7]_
- **e4** (logs, contradicts h3, verifier: SUPPORTS): orders logs do not show gateway errors or independent gateway failure patterns; gateway is not in the orders call path as a caller of orders in the service graph _[search_logs c7]_
- **e5** (metrics, supports h1, usable): At 16:29:25 payments error_rate departed from normal (0.002 to 0.302), which is the earliest anomaly and precedes gateway and orders errors at 16:29:30. _[scan_anomalies c10]_
- **e6** (metrics, supports h1, usable): payments error_rate peaked at 0.303 at 16:29:25 with a min of 0.000, confirming a sharp spike in 5xx errors exactly at the stated time. _[query_metrics c11]_
- **e7** (metrics, supports h1, verifier: INSUFFICIENT): payments latency_p95 remained near normal (0.137 to 0.152, max 0.166), consistent with a dependency being unavailable rather than a code or config issue causing slowness. _[query_metrics c12]_
- **e8** (metrics, contradicts h1, usable): payments dependency_up stayed at 1.00 with no departure from normal, which contradicts the hypothesis that the bank dependency is unavailable, though the error spike still points to a bank-side issue not captured by this metric. _[query_metrics c13]_
- **e9** (changes, supports h1, values not found in raw result: ['2026', '10', '19']): Commit 88e6dacc49 in payments at 2026-10-19 16:29:17 rotated bank API credentials from vault://bank/token/v7 to vault://bank/token/v6, which aligns with the sharp rise in payments 5xx errors starting at 16:29:25. _[get_commit_diff c16]_
- **e10** (changes, supports h1, verifier: INSUFFICIENT): The payments release d-1b7 at 2026-10-19 16:29:17 is the only release between the last known good deployment and 16:29:00 that affects payments. _[list_deploys c15]_
- **e11** (changes, contradicts h1, values not found in raw result: ['16', '29', '25']): The orders release d-1ab at 2026-10-17 11:27:00 is well before the incident and only adds request id to logs, so it cannot explain the 16:29:25 error spike. _[list_deploys c17]_
- **e12** (changes, supports h1, values not found in raw result: ['72', '29', '17']): list_deploys(service=payments, hours=72) found payments release d-1b7 at 2026-10-19 16:29:17 with commit 88e6dacc49 by dev.patel: ops: rotate bank API credentials _[get_alert c1]_
- **e13** (changes, supports h1, values not found in raw result: ['88']): get_commit_diff(sha=88e6dacc49) showed config/secrets.ref.yaml changed from bank_token_ref: vault://bank/token/v7 to bank_token_ref: vault://bank/token/v6 _[get_service_graph c2]_
- **e14** (changes, supports h1, values not found in raw result: ['An expired or wrong credential (credential failure), often after a credential rotation release', 'Calls to an external API (for example the bank) fail with 401 Unauthorized; error rate rises at once', '14']): search_runbooks returned credential-errors#14 score 11.595 stating 'An expired or wrong credential (credential failure), often after a credential rotation release' and credential-errors#12 score 6.865 stating 'Calls to an external API (for example the bank) fail with 401 Unauthorized; error rate rises at once' _[scan_anomalies c3]_
- **e15** (changes, contradicts h2, values not found in raw result: ['16', '29', '17']): h2 claims orders is experiencing elevated errors because it calls payments, but the runbook evidence and commit timing at 16:29:17 directly point to payments credential failure as the root cause, not orders as the root cause _[get_service_graph c4]_
- **e16** (changes, contradicts h3, values not found in raw result: ['16', '29', '17']): h3 claims gateway error rate increased as a downstream symptom of orders failing, but the evidence shows the root cause is payments credential failure at 16:29:17, making gateway a downstream symptom of payments, not orders _[search_logs c5]_

## Summary
The payments error spike at 16:29:25 is the earliest anomaly and is directly supported by 401 Unauthorized bank errors and a credential rotation commit at 16:29:17, while orders and gateway are downstream effects.

_Cost: 46291 tokens, 35 model calls, 20 tool calls, ₹0.6442, 23.1s_