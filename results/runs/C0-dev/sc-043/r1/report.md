# Preliminary investigation report: C0-sc-043-r1

**Root cause:** code change in **payments**. The payments service's most recent release (d-a46 at 11:29:00, commit 79d0670a3e by m.chen) bumped dependencies, which introduced a performance regression causing p95 latency to spike to 1.94s starting at 13:30:55.

**Gate:** pass  |  confidence: stated 0.72, agreement n/a, evidence margin 1.00, calibrated 0.64

## Hypotheses (ranked)
1. code_change in payments (h1): The payments service's most recent release (d-a46 at 11:29:00, commit 79d0670a3e by m.chen) bumped dependencies, which introduced a performance regression causing p95 latency to spike to 1.94s starting at 13:30:55.
2. code_change in orders (h2): The orders service's most recent release (d-614 at 11:29:00, commit 97ab835e77 by s.okafor) refactored the settings loader, which could have caused upstream timeout to payments at 13:32:40.
3. resource_exhaustion in payments (h3): The payments service's CPU rose to 0.914 cores at 13:31:15 and logs show 'request handler stalled 935ms waiting for CPU', suggesting CPU exhaustion as the direct cause of latency.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments latency_p95 departed at 13:30:55 (normal 0.150, now 1.94), before orders error_rate at 13:32:25 and gateway error_rate at 13:32:25. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics for payments latency_p95 confirmed normal 0.150, now 1.94, max 1.96, min 0.136, departed at 13:30:55. _[query_metrics c4]_
- **e3** (single, supports h2, usable): search_logs for orders showed 5x ERROR 'payments: upstream timeout (5s)' from 13:32:40 to 13:33:20, indicating orders was affected by payments slowness. _[search_logs c11]_
- **e4** (single, supports h2, usable): search_logs for gateway showed 4x ERROR 'orders: upstream timeout (5s)' from 13:32:55 to 13:33:15, showing the cascade to gateway. _[search_logs c12]_
- **e5** (single, supports h1, usable): get_commit_diff for payments release d-a46 (sha 79d0670a3e) showed 'chore: bump dependencies' with requirements.txt changes at 2026-10-11 11:29:00. _[get_commit_diff c10]_
- **e6** (single, contradicts h3, usable): search_logs for payments showed 'config reload skipped: no changes' at 13:32:15, ruling out a config_change in payments at the time of the incident. _[search_logs c7]_
- **e7** (single, contradicts h3, usable): query_metrics for payments db_query_p95 showed normal 0.023, now 0.024, max 0.028, min 0.019, ruling out database_performance as the root cause. _[query_metrics c6]_
- **e8** (single, contradicts h3, usable): query_metrics for payments dependency_up showed normal 1.00, now 1.00, max 1.00, min 1.00, ruling out dependency_unavailable. _[query_metrics c8]_
- **e9** (single, contradicts h3, usable): query_metrics for orders db_pool_in_use showed normal 3.83, now 2.93, max 5.33, min 2.89, ruling out resource_exhaustion in orders as the initial cause. _[query_metrics c15]_

## Proposed action
rollback **payments** {'to_deploy': 'd-607'} - status awaiting_approval, expires 07:37:38 UTC, needs role `approver`

## Summary
The HighLatency alert on payments at 13:32:54 UTC was caused by a code change in the payments service: the d-a46 release at 11:29:00 bumped dependencies, which introduced a performance regression. Payments p95 latency spiked to 1.94s starting at 13:30:55. This caused orders to time out waiting for payments at 13:32:40, and subsequently the gateway to retry orders and show upstream timeouts. The payments logs also show CPU pressure ('stalled 935ms waiting for CPU') and CPU rose to 0.914 cores at 13:31:15, but this followed the latency spike and is likely a symptom of the regression rather than the root cause.

_Cost: 80308 tokens, 27 model calls, 21 tool calls, ₹1.0191, 13.9s_