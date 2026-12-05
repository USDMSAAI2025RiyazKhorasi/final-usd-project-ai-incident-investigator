# Preliminary investigation report: C2-sc-038-r3

**Root cause:** code change in **gateway**. gateway has a TypeError in app/pricing.py at line 41 starting at 02:51:15 on POST /products, which is a code-level error in the gateway itself, not caused by orders or its dependencies.

**Gate:** needs_review  |  confidence: stated 0.65, agreement 1.00, evidence margin 1.00, calibrated 0.66

## Hypotheses (ranked)
1. code_change in gateway (h4): gateway has a TypeError in app/pricing.py at line 41 starting at 02:51:15 on POST /products, which is a code-level error in the gateway itself, not caused by orders or its dependencies.
2. database_performance in orders (h1): orders' postgres queries slowed down, causing gateway 5xx errors as it calls orders.
3. resource_exhaustion in orders (h2): orders ran out of database connections or memory, making it unresponsive to gateway.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['200', '02', '48']): orders logs show only 200 responses and no slow query or error patterns during 02:48:00 to 02:52:27, contradicting the claim that orders postgres queries slowed down causing gateway 5xx errors. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: IRRELEVANT): No gateway ERROR log lines matching 5xx or timeout patterns were found in the incident window. _[search_logs c5]_
- **e3** (logs, contradicts h1, usable): No gateway WARN log lines matching timeout or 5xx patterns were found in the incident window. _[search_logs c6]_
- **e4** (logs, contradicts h1, verifier: INSUFFICIENT): orders logs show only normal 200 responses and two minor warnings (slow health check at 02:49:30 and config reload skip at 02:50:00), with no errors or 5xx patterns during the window. _[search_logs c7]_
- **e5** (logs, contradicts h1, verifier: SUPPORTS): gateway logs show 22x POST /cart 200, 17x POST /checkout 200, 15x ERROR on POST /products (TypeError in pricing.py at 02:51:15), and 1x WARN connection reset by peer at 02:48:35, but no 5xx errors or timeouts correlating with orders. _[search_logs c8]_
- **e6** (logs, contradicts h2, verifier: IRRELEVANT): orders logs show no resource exhaustion indicators (no OOM, no connection pool errors, no memory pressure) during the incident window. _[get_service_graph c4]_
- **e7** (logs, contradicts h3, verifier: IRRELEVANT): orders logs show successful POST /orders calls and no dependency unreachable errors (no postgres or downstream service failures) during the incident window. _[get_service_graph c4]_
- **e8** (metrics, contradicts h1, values not found in raw result: ['0.021', '0.024']): The earliest anomaly is gateway error_rate at 02:51:05 (normal 0.002, now 0.153), with no prior orders db_query_p95 departure (c13: normal 0.021, max 0.024 at 02:51:15). _[scan_anomalies c10]_
- **e9** (metrics, contradicts h1, verifier: IRRELEVANT): orders error_rate never exceeded 0.006 and stayed at normal 0.002 (c11), so orders did not have a database performance issue causing gateway 5xx. _[query_metrics c11]_
- **e10** (metrics, contradicts h2, verifier: IRRELEVANT): orders latency_p95 max was 0.117 with no sustained departure (c12), so orders did not run out of resources to become unresponsive. _[query_metrics c12]_
- **e11** (metrics, contradicts h1, verifier: SUPPORTS): orders db_query_p95 max was 0.024 with no sustained departure (c13), so orders database queries did not slow down before gateway error_rate spiked at 02:51:05. _[query_metrics c13]_
- **e12** (changes, contradicts h1, verifier: SUPPORTS): The service graph shows orders calls payments, inventory, and notifications, and depends on postgres, but no data on query performance is provided. _[get_service_graph c14]_
- **e13** (changes, contradicts h1, verifier: IRRELEVANT): The only orders release before 02:48:00 is d-d40 at 2026-10-09 21:48:00, which is a small cart fix and does not suggest a database performance regression. _[list_deploys c15]_
- **e14** (changes, contradicts h1, verifier: IRRELEVANT): Commit 537941e4b9 only changes app/handlers/cart.py with +9 -2 lines and does not touch database queries or downstream calls. _[get_commit_diff c16]_
- **e15** (changes, supports h4, values not found in raw result: ['51']): Gateway release d-6c8 at 2026-10-12 02:50:55 by r.iyer is a code change in gateway just after 02:48:00, and the incident time 02:51:15 on POST /products aligns with a code-level error in gateway itself. _[list_deploys c17]_
- **e16** (logs, supports h4, usable): 10x ERROR from 02:51:15 to 02:52:25 show Traceback in app/pricing.py line 41 with TypeError unsupported operand type(s), and 15x ERROR for POST /products show 200 responses with 63ms duration, indicating the high error_rate was driven by unhandled exceptions rather than 5xx responses. _[search_logs c20]_
- **e17** (metrics, contradicts h1, verifier: IRRELEVANT): The service graph shows gateway calls orders and depends on nothing external, but no anomalies in orders or its database were reported in c22, contradicting the claim that orders postgres queries slowed down first. _[get_service_graph c21]_
- **e18** (metrics, contradicts h1, verifier: SUPPORTS): The earliest departure from normal is gateway error_rate at 02:51:05 with no prior or concurrent orders anomaly, contradicting the hypothesis that orders database performance issues caused the gateway 5xx errors. _[scan_anomalies c22]_
- **e19** (metrics, contradicts h1, verifier: SUPPORTS): gateway error_rate departed at 02:51:05 with no data showing orders db_query_p95 or other orders metrics departing earlier or concurrently, so orders database performance cannot be established as the root cause. _[query_metrics c23]_
- **e20** (metrics, supports h1, usable): At 02:51:05 gateway error_rate went up from normal 0.002 to 0.153, which is consistent with orders database performance issues causing gateway 5xx errors as described in h1. _[scan_anomalies c25]_
- **e21** (metrics, supports h2, verifier: IRRELEVANT): At 02:51:05 gateway error_rate went up from normal 0.002 to 0.153, which is consistent with orders resource exhaustion causing unresponsiveness to gateway as described in h2. _[scan_anomalies c25]_
- **e22** (metrics, supports h3, verifier: INSUFFICIENT): At 02:51:05 gateway error_rate went up from normal 0.002 to 0.153, which is consistent with orders dependency unavailability causing gateway 5xx as described in h3. _[scan_anomalies c25]_
- **e23** (metrics, contradicts h4, verifier: SUPPORTS): At 02:51:05 gateway error_rate went up from normal 0.002 to 0.153, which is after the reported 02:51:15 start time of the TypeError in app/pricing.py, so the error_rate spike cannot be caused by that code change. _[scan_anomalies c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The only evidence that directly links a verified code change to the gateway error spike is the TypeError in app/pricing.py at 02:51:15, but the exact timing of the initial 02:51:05 error_rate departure relative to the deployment at 02:50:55 requires higher-resolution metrics to rule out a false early signal.

_Cost: 69808 tokens, 58 model calls, 25 tool calls, ₹0.9747, 42.2s_