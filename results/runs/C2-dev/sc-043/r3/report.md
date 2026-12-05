# Preliminary investigation report: C2-sc-043-r3

**Root cause:** database performance in **orders**. Orders' database queries became slow, causing its own latency to spike and propagating to payments and gateway as downstream symptoms.

**Gate:** needs_review  |  confidence: stated 0.35, agreement 1.00, evidence margin 2.00, calibrated 0.65

## Hypotheses (ranked)
1. database_performance in orders (h2): Orders' database queries became slow, causing its own latency to spike and propagating to payments and gateway as downstream symptoms.
2. code_change in orders (h1): A code change in orders introduced a slow or blocking operation that increased its latency and then caused downstream payments to slow down and error.
3. resource_exhaustion in orders (h3): Orders experienced resource exhaustion (CPU or connections), slowing its response and causing cascading latency and errors in payments and gateway.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['payments: upstream timeout (5s)', '500', '13']): The orders service graph shows it calls payments, inventory, and notifications, and the only orders log around the incident is a 500 error at 13:32:50 and a 13:32:40-13:33:20 error pattern showing 'payments: upstream timeout (5s)' from orders, which indicates orders is calling payments and timing out, not that a code change in orders caused the initial latency increase. _[get_service_graph c4]_
- **e2** (logs, contradicts h2, values not found in raw result: ['32', '50']): No WARN log lines for orders matching '13:30:55' were found, and the earliest error in orders is at 13:32:50, which is after the requested 13:30:55 window, with no database timeout patterns observed in the orders logs searched. _[search_logs c5]_
- **e3** (logs, contradicts h3, verifier: INSUFFICIENT): The only resource-related log found in orders is a single 500 error at 13:32:50 for POST /orders taking 688ms, and no CPU, memory, or connection exhaustion warnings or errors were found in the orders logs searched. _[search_logs c6]_
- **e4** (metrics, supports h2, usable): At 13:31:05 orders latency_p95 went up to 1.65 (normal 0.071), and at 13:32:35 orders error_rate went up to 0.111 (normal 0.001), with no earlier error_rate departure. _[scan_anomalies c10]_
- **e5** (metrics, supports h2, usable): orders latency_p95 departed from normal (up) at 13:31:05 with max 1.66 and min 0.061. _[query_metrics c11]_
- **e6** (metrics, contradicts h3, usable): orders cpu departed from normal (up) at 13:31:15 with max 0.243 and min 0.164, but c10 shows no sustained CPU departure and c11 shows latency already up at 13:31:05 before CPU rose. _[query_metrics c12]_
- **e7** (metrics, contradicts h1, verifier: INSUFFICIENT): orders error_rate departed from normal (up) at 13:32:35 with max 0.112 and min 0.000, which is after latency already spiked at 13:31:05, so a code change causing immediate slow operation is less likely than a database performance issue. _[query_metrics c13]_
- **e8** (changes, contradicts h1, values not found in raw result: ['13', '32', '40']): The service graph shows orders calls payments, inventory, and notifications, but the incident timeline shows orders experiencing upstream timeout from payments from 13:32:40 to 13:33:20, which is inconsistent with orders being the root cause of a code_change-induced slowdown. _[get_service_graph c14]_
- **e9** (changes, supports h1, values not found in raw result: ['13', '30']): The only orders release before 13:30:00 is d-614 at 2026-10-11 11:29:00, which is a settings loader refactor in app/settings.py. _[list_deploys c15]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The diff only shows a 22-line change in app/settings.py with no details of a slow or blocking operation, making it unlikely to directly introduce a slow or blocking operation that increased latency. _[get_commit_diff c16]_
- **e11** (changes, contradicts h2, values not found in raw result: ['13', '32', '40']): The service graph shows orders depends on postgres, but the incident shows orders timing out due to upstream payments from 13:32:40 to 13:33:20, suggesting the problem is not orders' own database queries. _[get_service_graph c14]_
- **e12** (changes, contradicts h3, values not found in raw result: ['13', '32', '40']): The service graph shows orders depends on postgres, but the incident shows orders timing out due to upstream payments from 13:32:40 to 13:33:20, suggesting the problem is not orders' own resource exhaustion. _[get_service_graph c14]_
- **e13** (changes, supports h4, values not found in raw result: ['5', '13', '32']): The service graph shows orders calls payments, and the incident shows orders experiencing upstream timeout (5s) from 13:32:40 to 13:33:20, consistent with a dependency_unavailable in orders caused by payments or its bank dependency becoming unavailable or slow. _[get_service_graph c14]_
- **e14** (logs, contradicts h2, verifier: IRRELEVANT): No WARN+ log lines for orders matching 'slow query OR connection pool OR timeout OR postgres OR database' were found. _[search_logs c19]_
- **e15** (logs, contradicts h2, verifier: INSUFFICIENT): The only WARN in orders was a cache miss ratio above 20% at 13:29:30, and the first errors were payments upstream timeouts at 13:32:40, with no database slow-query or connection pool warnings around 13:31:05. _[search_logs c20]_
- **e16** (metrics, contradicts h2, values not found in raw result: ['0.018', '0.014']): At 13:31:05 orders latency_p95 went up to 1.65 (normal 0.071), but c23 shows orders db_query_p95 never departed from normal (max 0.018 vs normal 0.014). _[scan_anomalies c22]_
- **e17** (metrics, contradicts h1, verifier: INSUFFICIENT): The earliest latency departure on the call path to gateway was at 13:30:55 in payments and gateway, before orders latency rose at 13:31:05, so orders was not the initial source of the latency spike. _[scan_anomalies c22]_
- **e18** (metrics, contradicts h3, usable): No orders resource metric (cpu, memory, db_pool_in_use) departed before 13:31:05 in the anomaly scan, and c23 shows db_query_p95 was normal, making resource exhaustion unlikely as the initial cause. _[scan_anomalies c22]_
- **e19** (metrics, contradicts h4, values not found in raw result: ['40']): The anomaly scan shows orders error_rate only rose at 13:32:35, well after payments latency rose at 13:30:55 and orders latency at 13:31:05, so orders did not time out from payments at 13:32:40 as h4 claims. _[scan_anomalies c22]_
- **e20** (logs, contradicts h2, values not found in raw result: ['13', '31', '00']): No WARN+ log lines for orders matching 'database slow query timeout connection' were found in the 13:31:00 to 13:31:30 window. _[search_logs c24]_
- **e21** (logs, contradicts h2, verifier: INSUFFICIENT): The only WARN-level entry in orders during the relevant period was a cache miss ratio warning at 13:29:30, and the database-related errors (upstream timeout from payments) appeared at 13:32:40, outside the 13:31:00-13:31:30 window. _[search_logs c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The initial latency spike at 13:31:05 in orders and payments is not supported by any database performance metric departure, and the only available evidence for h2 is orders latency and error rate without a confirmed root cause in its own database. We need metrics to determine whether the latency was due to an upstream dependency or another factor before accepting h2.

_Cost: 69968 tokens, 52 model calls, 25 tool calls, ₹0.9723, 38.5s_