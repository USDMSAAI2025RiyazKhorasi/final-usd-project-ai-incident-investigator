# Preliminary investigation report: C2-sc-035-r1

**Root cause:** resource exhaustion in **gateway**. Gateway ran out of a resource it owns (e.g., memory or CPU) at 05:21:10, causing its 5xx error rate to spike and triggering the alert.

**Gate:** needs_review  |  confidence: stated 0.15, agreement 1.00, evidence margin -4.00, calibrated 0.12

## Hypotheses (ranked)
1. resource_exhaustion in gateway (h1): Gateway ran out of a resource it owns (e.g., memory or CPU) at 05:21:10, causing its 5xx error rate to spike and triggering the alert.
2. database_performance in orders (h2): Orders' PostgreSQL queries became slow around 05:21:10, causing gateway to time out or receive errors when calling orders.
3. dependency_unavailable in orders (h3): Orders could not reach one of its dependencies (payments, inventory, or notifications) at 05:21:10, causing downstream errors that propagated to gateway.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['05', '19', '00']): Gateway logs from 05:19:00 to 05:22:24 show no OOM kills, connection pool exhaustion, thread pool saturation, or upstream timeout errors from orders; only a TypeError in pricing.py at 05:21:25 and two 500 errors at 05:21:40 and 05:22:15. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, usable): No ALL+ log lines for gateway matching OOM, out of memory, connection pool, thread pool, timeout, or upstream in the incident window. _[search_logs c5]_
- **e3** (logs, contradicts h1, usable): Gateway error patterns are a TypeError in app/pricing.py at 05:21:25 and POST /checkout 500 at 05:21:40 and POST /cart 500 at 05:22:15, with no resource exhaustion indicators. _[search_logs c6]_
- **e4** (logs, contradicts h2, verifier: INSUFFICIENT): Orders logs show only one warning at 05:19:00 for cache miss ratio above 20% for 1m, and no slow query or connection failure errors in the incident window. _[search_logs c7]_
- **e5** (logs, contradicts h2, verifier: INSUFFICIENT): No ERROR+ log lines for orders in the incident window. _[search_logs c8]_
- **e6** (metrics, supports h1, values not found in raw result: ['0.002', '0.139']): scan_anomalies showed gateway error_rate departed from normal (0.002 to 0.139) at 05:21:10. _[get_alert c1]_
- **e7** (metrics, supports h1, usable): query_metrics confirmed gateway error_rate departed from normal (up) at 05:21:10 with max 0.142 and min 0.001. _[query_metrics c13]_
- **e8** (changes, contradicts h1, verifier: INSUFFICIENT): The gateway release d-461 at 2026-10-11 05:21:03 is after 05:19:00, so it cannot explain the incident at 05:21:10 which started at 05:21:10. _[list_deploys c16]_
- **e9** (changes, contradicts h4, values not found in raw result: ['25']): The gateway release d-461 at 2026-10-11 05:21:03 is after 05:19:00 and the TypeError in app/pricing.py at 05:21:25 is after the incident start at 05:21:10, so it cannot be the root cause. _[list_deploys c16]_
- **e10** (changes, contradicts h2, values not found in raw result: ['05', '05']): The only orders release d-be4 at 2026-10-09 03:19:00 is well before 05:19:00 and is a dependency bump, with no code or config change that would cause slow queries at 05:21:10. _[list_deploys c17]_
- **e11** (changes, contradicts h3, verifier: IRRELEVANT): The orders release d-be4 at 2026-10-09 03:19:00 is well before 05:19:00 and is a dependency bump, with no change to payments, inventory, or notifications that would cause unavailability at 05:21:10. _[list_deploys c16]_
- **e12** (changes, contradicts h4, verifier: SUPPORTS): The list_deploys call showed gateway release d-461 at 2026-10-11 05:21:03 with commit 42ef3403d1, which is the time of the incident. _[list_deploys c18]_
- **e13** (changes, contradicts h4, usable): The get_commit_diff call for commit 42ef3403d1 only modified app/handlers/checkout.py and did not touch app/pricing.py, so there is no evidence in this release of a type mismatch in the pricing module. _[get_commit_diff c19]_
- **e14** (changes, contradicts h4, verifier: SUPPORTS): The repeated get_commit_diff call for the same commit 42ef3403d1 again only showed app/handlers/checkout.py changes, confirming app/pricing.py was not changed in this release. _[get_commit_diff c20]_
- **e15** (logs, contradicts h1, usable): No ERROR+ log lines for gateway matching OOM killer, out of memory, memory full, killed process, thread pool, connection pool, pool exhausted, or max connections terms were found. _[search_logs c21]_
- **e16** (logs, contradicts h1, usable): No WARN+ log lines for gateway matching OOM, out of memory, memory full, killed process, thread pool, connection pool, pool exhausted, max connections, cpu high, or cpu full terms were found. _[search_logs c22]_
- **e17** (logs, contradicts h1, usable): No ALL+ log lines for gateway matching OOM, out of memory, memory full, killed process, thread pool, connection pool, pool exhausted, or max connections terms were found. _[search_logs c23]_
- **e18** (metrics, contradicts h1, verifier: INSUFFICIENT): The earliest anomaly at 05:21:10 is gateway error_rate going up to 0.139 from normal 0.002, but no gateway resource metrics (cpu, memory, file descriptors) were retrieved to confirm a resource threshold was crossed at that time. _[scan_anomalies c25]_
- **e19** (metrics, contradicts h2, values not found in raw result: ['05', '21', '10']): The service graph shows orders depends on postgres and is called by gateway, but no orders metric departure was reported in c25 before the gateway error_rate spike at 05:21:10. _[get_service_graph c24]_
- **e20** (metrics, contradicts h3, values not found in raw result: ['05', '21', '10']): The service graph shows orders calls payments, inventory, and notifications, but no dependency_up or downstream service anomaly was reported before the gateway error_rate spike at 05:21:10. _[get_service_graph c24]_

## Open contradictions
- e2 against h1
- e15 against h1
- e16 against h1
- e17 against h1

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The resource_exhaustion hypothesis h1 is contradicted by multiple log checks showing no OOM or pool exhaustion indicators, and the actual error pattern points to a code issue in pricing.py. The code_change hypothesis h4 is contradicted by the commit diff showing no changes to app/pricing.py in the release at the incident time, so we need the full change history and complete logs to find the true root cause before the final round.

_Cost: 67179 tokens, 53 model calls, 25 tool calls, ₹0.9320, 34.5s_