# Preliminary investigation report: C2-sc-037-r2

**Root cause:** code change in **gateway**. The gateway's pricing module (app/pricing.py line 41) is throwing TypeError tracebacks starting at 19:19:05, which is the actual root cause of the observed errors, not orders service issues.

**Gate:** needs_review  |  confidence: stated 0.15, agreement 1.00, evidence margin 0.00, calibrated 0.33

## Hypotheses (ranked)
1. code_change in gateway (h4): The gateway's pricing module (app/pricing.py line 41) is throwing TypeError tracebacks starting at 19:19:05, which is the actual root cause of the observed errors, not orders service issues.
2. database_performance in orders (h1): Orders' postgres queries slowed down starting before 19:18:45, causing downstream timeouts that propagate to gateway and produce its 5xx surge.
3. resource_exhaustion in orders (h2): Orders exhausted a resource (DB connections or memory) after 19:17:00, leading to request queuing and timeout errors that gateway reports as 5xx.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['19', '17', '00']): orders logs from 19:17:00 to 19:20:09 show 23x POST /orders/{id} 200 55ms and 15x POST /orders 200 79ms with no query-failure or timeout patterns, and the one WARN at 19:19:30 is a recovered connection reset by peer, not a database performance issue. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, usable): The ALL+ search for orders with 'timeout OR connection_pool OR query_failure OR error OR 5xx OR slow OR pool' returned zero matching lines, contradicting the claim that orders had slow postgres queries or connection-pool exhaustion. _[search_logs c5]_
- **e3** (logs, contradicts h2, verifier: INSUFFICIENT): orders logs show no resource exhaustion indicators such as connection-pool errors, memory pressure, or request queuing; all order requests returned 200 with normal latency (55ms and 79ms). _[search_logs c6]_
- **e4** (logs, contradicts h3, values not found in raw result: ['connection reset by peer', '200', '19']): orders logs show no dependency unavailability errors for postgres, payments, inventory, or notifications; the only non-200 line is a single recovered 'connection reset by peer' at 19:19:30. _[search_logs c7]_
- **e5** (logs, contradicts h1, verifier: IRRELEVANT): gateway logs show 11x ERROR Traceback in app/pricing.py line 41 TypeError unsupported operand type(s), not 5xx from orders timeouts, and the 1x WARN is a slow /health request at 19:19:25, not a gateway 5xx surge from orders. _[search_logs c8]_
- **e6** (metrics, contradicts h1, usable): orders db_query_p95 normal 0.012, now 0.010, max 0.014, min 0.009 with no sustained departure from normal, contradicting the claim that orders' postgres queries slowed down starting before 19:18:45. _[query_metrics c12]_
- **e7** (metrics, contradicts h1, verifier: IRRELEVANT): orders error_rate normal 0.002, now 0.002, max 0.003, min 0.000 with no sustained departure from normal, contradicting the claim that downstream timeouts from orders caused the gateway 5xx surge. _[query_metrics c13]_
- **e8** (changes, contradicts h1, values not found in raw result: ['19']): The only orders release in the last 72 hours was on 2026-10-09 15:17:00 (d-991), which is a minor log feature and occurred well before 19:17:00 with no code changes to queries. _[list_deploys c15]_
- **e9** (changes, contradicts h2, values not found in raw result: ['19']): The only orders release in the last 72 hours was on 2026-10-09 15:17:00 (d-991), which is a minor log feature and occurred well before 19:17:00 with no code changes to resource usage. _[list_deploys c15]_
- **e10** (changes, contradicts h3, values not found in raw result: ['19']): The only orders release in the last 72 hours was on 2026-10-09 15:17:00 (d-991), which is a minor log feature and occurred well before 19:17:00 with no code changes to dependency connectivity. _[list_deploys c15]_
- **e11** (changes, contradicts h1, verifier: IRRELEVANT): payments had a release on 2026-10-09 17:17:00 (d-eb7) and 2026-10-11 19:16:31 (d-822), but these are after 19:17:00 and not on the direct call path before the incident window. _[list_deploys c16]_
- **e12** (changes, contradicts h2, verifier: IRRELEVANT): payments had a release on 2026-10-09 17:17:00 (d-eb7) and 2026-10-11 19:16:31 (d-822), but these are after 19:17:00 and not on the direct call path before the incident window. _[list_deploys c16]_
- **e13** (changes, contradicts h3, verifier: IRRELEVANT): payments had a release on 2026-10-09 17:17:00 (d-eb7) and 2026-10-11 19:16:31 (d-822), but these are after 19:17:00 and not on the direct call path before the incident window. _[list_deploys c16]_
- **e14** (changes, contradicts h1, values not found in raw result: ['19']): inventory had a release on 2026-10-09 17:17:00 (d-0a2), which is after 19:17:00 and not before the incident window. _[list_deploys c17]_
- **e15** (changes, contradicts h2, values not found in raw result: ['19']): inventory had a release on 2026-10-09 17:17:00 (d-0a2), which is after 19:17:00 and not before the incident window. _[list_deploys c17]_
- **e16** (changes, contradicts h3, values not found in raw result: ['19']): inventory had a release on 2026-10-09 17:17:00 (d-0a2), which is after 19:17:00 and not before the incident window. _[list_deploys c17]_
- **e17** (logs, supports h4, verifier: IRRELEVANT): The service graph shows gateway calls orders and depends on nothing external, so gateway errors are not caused by downstream services and any direct gateway error is a root cause. _[get_service_graph c18]_
- **e18** (logs, supports h4, verifier: SUPPORTS): Gateway logs show 11x ERROR first 19:19:05 last 19:20:05 with Traceback in app/pricing.py line 41 TypeError unsupported operand type(s), directly matching the h4 claim. _[search_logs c20]_
- **e19** (metrics, supports h1, verifier: INSUFFICIENT): gateway error_rate went up at 19:18:45 (normal 0.002, now 0.152), which is after the claimed orders database slowdown start of before 19:18:45 but consistent with downstream propagation. _[scan_anomalies c22]_
- **e20** (metrics, supports h2, verifier: INSUFFICIENT): gateway error_rate went up at 19:18:45 (normal 0.002, now 0.152), which is after the claimed orders resource exhaustion start of after 19:17:00 and consistent with downstream propagation. _[scan_anomalies c22]_
- **e21** (metrics, supports h3, verifier: INSUFFICIENT): gateway error_rate went up at 19:18:45 (normal 0.002, now 0.152), which is after the claimed orders dependency unavailability start of after 19:17:00 and consistent with downstream propagation. _[scan_anomalies c22]_
- **e22** (metrics, contradicts h4, values not found in raw result: ['05', '05']): gateway error_rate went up at 19:18:45 (normal 0.002, now 0.152), which is before the claimed gateway code_change at 19:19:05, so the 5xx surge cannot be caused by the pricing module TypeError at 19:19:05. _[scan_anomalies c22]_
- **e23** (logs, supports h1, values not found in raw result: ['5']): The service graph shows orders depends on postgres and is called by gateway, so database_performance in orders is a plausible root cause for downstream gateway 5xx errors. _[get_service_graph c2]_
- **e24** (logs, supports h1, verifier: INSUFFICIENT): The service graph confirms orders calls payments, inventory, and notifications and depends on postgres, making it a central call path for gateway errors. _[get_service_graph c24]_
- **e25** (logs, contradicts h4, values not found in raw result: ['5', '05']): No ALL-level gateway log lines were returned for the 19:18:00..19:19:00 window, so the initial 5xx surge before 19:19:05 could not be directly observed in the logs. _[search_logs c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The only direct gateway error evidence is a TypeError in app/pricing.py at 19:19:05, which starts after the reported 5xx surge at 19:18:45, so it cannot explain the initial alert. We need the missing pre-19:19:00 gateway logs to identify the true root cause of the 19:18:45 error spike.

_Cost: 71759 tokens, 54 model calls, 25 tool calls, ₹0.9920, 48.4s_