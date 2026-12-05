# Preliminary investigation report: C0-sc-044-r2

**Root cause:** code change in **payments**. The settings loader refactor in commit 9aaa2bdf72 deployed at 15:08:00 caused a performance regression that spiked p95 latency to 1.72s at 20:11:05.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 1.00, calibrated 0.70

## Hypotheses (ranked)
1. code_change in payments (h1): The settings loader refactor in commit 9aaa2bdf72 deployed at 15:08:00 caused a performance regression that spiked p95 latency to 1.72s at 20:11:05.
2. resource_exhaustion in inventory (h2): Inventory CPU rose to 0.811 at 20:10:55, but inventory is not on the call path to payments and its database metrics remain normal.
3. dependency_unavailable in orders (h3): Orders error_rate rose to 0.097 at 20:14:20, but this is a downstream symptom of the payments latency and not the root cause.

## Evidence
- **e1** (single, supports h1, usable): Alert HighLatency on payments fired at 20:14:00 UTC with p95 latency above 1s for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments latency_p95 departed from normal (0.162 to 1.72) at 20:11:05, the earliest anomaly on the call path. _[scan_anomalies c3]_
- **e3** (single, supports h1, usable): payments release d-327 (commit 9aaa2bdf72) by asha.k at 2026-10-11 15:08:00 is the only recent code change to payments. _[list_deploys c11]_
- **e4** (single, supports h1, usable): Commit 9aaa2bdf72 is a refactor of app/settings.py in the payments service. _[get_commit_diff c12]_
- **e5** (single, supports h1, usable): payments latency_p95 is now 1.72 with max 1.74 and min 0.136, confirming sustained high latency. _[query_metrics c4]_
- **e6** (single, contradicts h1, usable): payments dependency_up is 1.00 with no sustained departure, ruling out dependency_unavailable. _[query_metrics c5]_
- **e7** (single, contradicts h1, usable): payments db_query_p95 is 0.025 with no sustained departure, ruling out database_performance. _[query_metrics c9]_
- **e8** (single, contradicts h1, usable): payments error_rate is 0.003 with no sustained departure, ruling out a general failure mode. _[query_metrics c20]_
- **e9** (single, contradicts h1, usable): payments request_rate is 23.69 with no sustained departure, ruling out traffic-induced latency. _[query_metrics c21]_
- **e10** (single, contradicts h2, usable): inventory cpu is 0.811 at 20:10:55 but inventory is not on the call path to payments and its db_query_p95 is normal. _[query_metrics c16]_

## Open contradictions
- e6 against h1
- e7 against h1
- e8 against h1
- e9 against h1

## Proposed action
rollback **payments** {'to_deploy': 'd-37a'} - status awaiting_approval, expires 07:38:31 UTC, needs role `approver`

## Summary
The payments service experienced a p95 latency spike to 1.72s starting at 20:11:05, well after its only recent change (a settings loader refactor at 15:08:00). No database, dependency, error rate, or request rate anomalies support an alternative cause, making the code_change the most likely root cause. Downstream services (orders, gateway) show latency and error symptoms only after the payments anomaly.

_Cost: 81781 tokens, 27 model calls, 22 tool calls, ₹1.0352, 13.2s_