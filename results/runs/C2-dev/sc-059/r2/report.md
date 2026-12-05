# Preliminary investigation report: C2-sc-059-r2

**Root cause:** database performance in **inventory**. inventory's postgres queries became slow around 05:01:25, which then caused orders to slow down and eventually error as it waited on inventory.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. database_performance in inventory (h1): inventory's postgres queries became slow around 05:01:25, which then caused orders to slow down and eventually error as it waited on inventory.
2. resource_exhaustion in inventory (h2): inventory may have exhausted a resource such as database connections or memory, leading to the observed query latency spike and subsequent orders degradation.
3. dependency_unavailable in orders (h3): orders may be experiencing timeouts or errors from inventory and/or notifications, but because inventory already showed anomalies first, this is more likely a downstream symptom than the root cause.

## Evidence
- **e1** (logs, supports h1, verifier: SUPPORTS): orders logs show 7x ERROR at first 05:02:55 last 05:03:35 with pattern 'inventory: upstream timeout (5s)' _[search_logs c8]_
- **e2** (logs, contradicts h1, values not found in raw result: ['05', '01', '00']): inventory logs from 05:01:00 to 05:03:00 show no WARN+ lines matching 'connection pool|timeout|OOM|exhausted|database connection' _[search_logs c5]_
- **e3** (logs, contradicts h2, values not found in raw result: ['05', '01', '00']): inventory logs from 05:01:00 to 05:03:00 show no WARN+ lines matching 'timeout' _[search_logs c7]_
- **e4** (logs, supports h3, verifier: IRRELEVANT): service graph shows orders calls inventory and notifications, and inventory depends on postgres, so orders errors are downstream of inventory _[get_service_graph c4]_
- **e5** (metrics, supports h1, usable): inventory latency_p95 and db_query_p95 both departed from normal (up) at 05:01:25 with values 1.87 and 1.82 respectively, while orders latency_p95 only departed at 05:01:35. _[scan_anomalies c10]_
- **e6** (metrics, supports h1, usable): inventory db_query_p95 shows normal 0.023, now 1.82, max 1.82, min 0.019, confirming a database query latency spike at 05:01:25. _[query_metrics c11]_
- **e7** (metrics, supports h1, usable): inventory latency_p95 shows normal 0.052, now 1.87, max 1.88, min 0.044, confirming the service-level latency spike at 05:01:25. _[query_metrics c12]_
- **e8** (metrics, contradicts h2, values not found in raw result: ['0.004', '0.000']): inventory error_rate never sustained a departure from normal (normal 0.002, now 0.002, max 0.004, min 0.000), and no resource metrics (cpu, memory, db_pool_in_use) were provided in the available observations to show exhaustion. _[scan_anomalies c10]_
- **e9** (metrics, contradicts h3, usable): orders error_rate and latency_p95 departures occurred after inventory's 05:01:25 anomaly, making orders a downstream symptom rather than the root cause. _[scan_anomalies c10]_
- **e10** (changes, supports h1, values not found in raw result: ['05', '01', '25']): inventory had 1 release in the last 72 hours on 2026-10-16 04:00:00 (d-d85, commit 32a9db1b3e) which is just before the incident at 05:01:25 _[list_deploys c15]_
- **e11** (changes, supports h1, verifier: IRRELEVANT): orders had 1 release in the last 72 hours on 2026-10-16 03:00:00 (d-6d2, commit c7754cb80f) which is before the incident and only adds request id to logs _[list_deploys c16]_
- **e12** (changes, supports h1, verifier: IRRELEVANT): the inventory release d-d85 only changed requirements.txt with a dependency bump (+6 -6), which could introduce a database performance regression or resource exhaustion if a bumped dependency changed query behavior or connection pooling _[get_commit_diff c17]_
- **e13** (changes, contradicts h3, values not found in raw result: ['05', '01', '25']): the service graph shows orders calls inventory and notifications, and inventory showed anomalies first at 05:01:25, so orders errors are a downstream symptom rather than the root cause _[get_service_graph c14]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-a27'} - status awaiting_approval, expires 08:59:29 UTC, needs role `approver`

## Summary
The metrics e5 through e7 show inventory's database query and service latency spiked at 05:01:25, which directly preceded the orders latency alert at 05:01:35, establishing inventory database performance as the root cause. The orders errors are a downstream symptom as confirmed by e9, and the lack of explicit log warnings in e3 is explained by the clear metric-based performance degradation.

_Cost: 38160 tokens, 29 model calls, 17 tool calls, ₹0.5514, 19.2s_