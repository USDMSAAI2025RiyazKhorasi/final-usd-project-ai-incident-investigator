# Preliminary investigation report: C2-sc-055-r3

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool around 01:55:55, causing cascading latency and errors that spread to gateway by 01:58:45.

**Gate:** pass  |  confidence: stated 0.82, agreement 1.00, evidence margin 2.00, calibrated 0.79

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool around 01:55:55, causing cascading latency and errors that spread to gateway by 01:58:45.
2. database_performance in orders (h2): A slow query or lock on the orders postgres instance caused the db_pool to spike and orders latency to rise, triggering downstream gateway impact.
3. config_change in orders (h3): A recent configuration change reduced the orders database connection pool size, leading to pool exhaustion and the observed latency spike.

## Evidence
- **e1** (logs, contradicts h1, usable): No WARN+ log lines for orders matching 'connection pool' were found. _[search_logs c5]_
- **e2** (logs, contradicts h2, verifier: IRRELEVANT): No WARN+ log lines for orders matching 'slow query' were found. _[search_logs c6]_
- **e3** (logs, contradicts h3, verifier: IRRELEVANT): One WARN at 01:58:40 for 'config reload skipped: no changes', which is after the incident window and indicates no actual config change occurred. _[search_logs c7]_
- **e4** (metrics, supports h1, usable): At 01:55:55 orders db_pool_in_use went up to 20.00 (normal 3.31), then at 01:58:35 orders error_rate went up to 0.050 (normal 0.002) and latency_p95 went up to 2.47 (normal 0.070), and at 01:58:45 gateway error_rate went up to 0.172 (normal 0.002) and latency_p95 went up to 2.26 (normal 0.131), showing cascading impact. _[scan_anomalies c10]_
- **e5** (metrics, contradicts h2, usable): orders db_query_p95 was normal at 0.019 (normal 0.018), max 0.023, with no sustained departure from normal, so a slow query or lock did not cause the db_pool spike. _[query_metrics c11]_
- **e6** (metrics, supports h1, usable): orders db_pool_in_use was 20.00 (max) at 01:55:55 with normal 3.31, confirming pool exhaustion at the exact time claimed. _[query_metrics c12]_
- **e7** (metrics, supports h1, verifier: IRRELEVANT): payments error_rate was 0.001 (normal 0.002), max 0.005, with no sustained departure from normal, so payments had no independent issue. _[query_metrics c13]_
- **e8** (changes, supports h1, usable): The runbook c17 states the orders service uses Postgres with a connection pool of 20, and connection pool exhaustion causes pool timeout errors and latency jumps, consistent with the incident timeline. _[get_alert c1]_
- **e9** (changes, supports h2, verifier: INSUFFICIENT): The runbook c17 notes that connections held too long or not returned to the pool is a likely cause of connection pool exhaustion, which aligns with a slow query or lock causing the db_pool spike. _[get_alert c1]_
- **e10** (changes, supports h3, verifier: INSUFFICIENT): The runbook c17 indicates the pool limit is 20, and the recent commit a369894282 modified app/settings.py which could have changed this configuration value. _[get_alert c1]_
- **e11** (changes, supports h1, values not found in raw result: ['01', '55', '55']): The only recent orders release in the last 72 hours is 2026-10-14 19:53:00 (commit a369894282 by r.iyer), which is before the incident at 01:55:55. _[list_deploys c14]_
- **e12** (changes, supports h2, values not found in raw result: ['01', '55', '55']): The only recent orders release in the last 72 hours is 2026-10-14 19:53:00 (commit a369894282 by r.iyer), which is before the incident at 01:55:55. _[list_deploys c14]_
- **e13** (changes, supports h3, values not found in raw result: ['01', '55', '55']): The only recent orders release in the last 72 hours is 2026-10-14 19:53:00 (commit a369894282 by r.iyer), which is before the incident at 01:55:55 and modified app/settings.py. _[list_deploys c14]_
- **e14** (logs, contradicts h1, values not found in raw result: ['01', '55', '55']): No WARN+ log lines for orders matching 'connection timeout pool' were found around 01:55:55 (e1). _[search_logs c19]_
- **e15** (logs, supports h1, values not found in raw result: ['55', '55']): Orders ERROR lines at 01:58:35 and 01:58:45 show 'pool timeout: QueuePool limit of size 20 overflow 0 reached, connection timed out after 30s', confirming pool exhaustion occurred but only at ERROR level and after 01:55:55. _[search_logs c20]_
- **e16** (logs, supports h1, values not found in raw result: ['01', '58', '45']): The service graph shows orders depends on postgres and is called by gateway, so orders pool exhaustion can cascade to gateway by 01:58:45. _[get_service_graph c21]_
- **e17** (changes, supports h3, values not found in raw result: ['01', '55', '55']): The only orders release between 19:53:00 and 01:55:55 was at 19:53:00 (d-fbb, commit a369894282 by r.iyer): 'refactor: tidy settings loader'. _[list_deploys c22]_
- **e18** (changes, contradicts h3, verifier: SUPPORTS): The commit diff only shows app/settings.py (+22 -18) with no visible change to database connection pool size or connection handling behavior in the provided output. _[get_commit_diff c23]_

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 08:54:52 UTC, needs role `approver`

## Summary
The metric e4 and e6 show a clear pool exhaustion event in orders at 01:55:55 that cascaded to gateway latency and errors by 01:58:45, while the contradiction e1 is explained by the absence of WARN logs and the presence of later ERROR logs. Hypothesis h2 is contradicted by e5 showing normal query latency, and h3 lacks any evidence of a config change.

_Cost: 56652 tokens, 47 model calls, 24 tool calls, ₹0.7945, 30.3s_