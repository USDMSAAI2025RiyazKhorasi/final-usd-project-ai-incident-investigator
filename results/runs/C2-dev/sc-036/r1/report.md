# Preliminary investigation report: C2-sc-036-r1

**Root cause:** database performance in **orders**. orders' postgres queries slowed down, causing downstream timeouts and 5xx errors in gateway.

**Gate:** needs_review  |  confidence: stated 0.15, agreement 0.67, evidence margin -1.00, calibrated 0.18

## Hypotheses (ranked)
1. database_performance in orders (h1): orders' postgres queries slowed down, causing downstream timeouts and 5xx errors in gateway.
2. resource_exhaustion in orders (h2): orders exhausted a resource it owns (e.g., DB connections or memory), leading to request failures that propagate to gateway.
3. dependency_unavailable in orders (h3): orders could not reach one of its dependencies (postgres, notifications/redis, or payments/bank), causing cascading errors to gateway.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['200', '5']): orders logs show only 200 responses and no database error or timeout patterns, contradicting the claim that orders' postgres queries slowed down causing downstream gateway 5xx errors. _[get_service_graph c4]_
- **e2** (logs, contradicts h2, verifier: IRRELEVANT): orders logs show no resource exhaustion indicators (no OOM, no connection pool errors, no memory pressure), contradicting the claim that orders exhausted a resource it owns. _[get_service_graph c4]_
- **e3** (logs, contradicts h3, verifier: IRRELEVANT): orders logs show no dependency unavailable errors for payments, inventory, or notifications, and no timeout patterns, contradicting the claim that orders could not reach a dependency causing cascading errors to gateway. _[get_service_graph c4]_
- **e4** (metrics, contradicts h1, usable): orders db_query_p95 max was 0.025 with no sustained departure from normal (normal 0.021, now 0.021), contradicting the claim that orders' postgres queries slowed down. _[query_metrics c12]_
- **e5** (metrics, contradicts h2, usable): orders db_pool_in_use max was 7.00 with no sustained departure from normal (normal 5.90, now 4.47), contradicting the claim that orders exhausted a resource it owns like DB connections. _[query_metrics c13]_
- **e6** (metrics, contradicts h3, verifier: IRRELEVANT): The earliest anomaly is gateway error_rate at 12:13:25 (normal 0.002, now 0.153), and no earlier anomalies were found in orders, payments, inventory, or notifications, contradicting the claim that a downstream service failed first. _[scan_anomalies c10]_
- **e7** (changes, contradicts h1, values not found in raw result: ['09', '07', '9']): The orders release d-6a3 (2026-10-09 07:11:00) only added 9 lines to app/handlers/cart.py to handle empty cart, with no database query changes, so it does not support a database_performance root cause in orders. _[get_alert c1]_
- **e8** (changes, contradicts h2, values not found in raw result: ['09', '07', '9']): The orders release d-6a3 (2026-10-09 07:11:00) only added 9 lines to app/handlers/cart.py to handle empty cart, with no resource allocation or connection pool changes, so it does not support a resource_exhaustion root cause in orders. _[get_alert c1]_
- **e9** (changes, contradicts h3, values not found in raw result: ['09', '07', '9']): The orders release d-6a3 (2026-10-09 07:11:00) only added 9 lines to app/handlers/cart.py to handle empty cart, with no dependency call changes, so it does not support a dependency_unavailable root cause in orders. _[get_alert c1]_
- **e10** (changes, contradicts h1, values not found in raw result: ['99', '2026', '10']): The notifications release d-99f (2026-10-11 12:11:20) only refactored app/settings.py with +22 -18 lines and no query changes, so it does not support a database_performance root cause in orders. _[get_service_graph c2]_
- **e11** (changes, contradicts h2, values not found in raw result: ['99', '2026', '10']): The notifications release d-99f (2026-10-11 12:11:20) only refactored app/settings.py with +22 -18 lines and no resource allocation changes, so it does not support a resource_exhaustion root cause in orders. _[get_service_graph c2]_
- **e12** (changes, contradicts h3, values not found in raw result: ['99', '2026', '10']): The notifications release d-99f (2026-10-11 12:11:20) only refactored app/settings.py with +22 -18 lines and no dependency call changes, so it does not support a dependency_unavailable root cause in orders. _[get_service_graph c2]_
- **e13** (changes, contradicts h1, values not found in raw result: ['895']): The gateway release d-895 (2026-10-11 12:13:14) only added a discount code feature and is not on the call path to orders, so it does not support a database_performance root cause in orders. _[scan_anomalies c3]_
- **e14** (changes, contradicts h2, values not found in raw result: ['895']): The gateway release d-895 (2026-10-11 12:13:14) only added a discount code feature and is not on the call path to orders, so it does not support a resource_exhaustion root cause in orders. _[scan_anomalies c3]_
- **e15** (changes, contradicts h3, values not found in raw result: ['895']): The gateway release d-895 (2026-10-11 12:13:14) only added a discount code feature and is not on the call path to orders, so it does not support a dependency_unavailable root cause in orders. _[scan_anomalies c3]_
- **e16** (metrics, contradicts h1, verifier: INSUFFICIENT): At 12:13:25, gateway error_rate went up to 0.153 (normal 0.002), but no prior or concurrent anomaly was reported for orders db_query_p95 or any other orders metric in the scan_anomalies output. _[scan_anomalies c19]_
- **e17** (logs, contradicts h3, values not found in raw result: ['1', '12', '13']): orders had no WARN+ log lines matching timeout, connection reset, retry, or unavailable in the 1-minute window around 12:13:25. _[search_logs c22]_
- **e18** (metrics, contradicts h1, verifier: INSUFFICIENT): The earliest anomaly at 12:13:25 is gateway error_rate going up to 0.153, with no prior orders or database metric departure shown in the scan results. _[scan_anomalies c25]_
- **e19** (metrics, contradicts h1, values not found in raw result: ['12', '13', '25']): The service graph shows orders depends on postgres, but the scan did not show any prior database_query_p95 or db_pool_in_use anomaly before the gateway error_rate spike at 12:13:25. _[get_service_graph c24]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
All three hypotheses for orders are contradicted by metrics or logs showing no prior orders anomaly, no resource exhaustion, and no dependency unavailability before the gateway error spike. The evidence does not support any orders-side root cause, so we need gateway-side logs and a complete pre-incident orders metric scan to find the true origin.

_Cost: 58199 tokens, 47 model calls, 25 tool calls, ₹0.8120, 28.9s_