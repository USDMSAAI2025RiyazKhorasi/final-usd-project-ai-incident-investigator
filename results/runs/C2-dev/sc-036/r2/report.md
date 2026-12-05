# Preliminary investigation report: C2-sc-036-r2

**Root cause:** database performance in **orders**. orders' postgres queries slowed down starting around 12:13:25, causing it to time out or return errors to gateway and driving the gateway 5xx spike.

**Gate:** needs_review  |  confidence: stated 0.15, agreement 1.00, evidence margin -2.00, calibrated 0.15

## Hypotheses (ranked)
1. database_performance in orders (h1): orders' postgres queries slowed down starting around 12:13:25, causing it to time out or return errors to gateway and driving the gateway 5xx spike.
2. resource_exhaustion in orders (h2): orders exhausted a resource it owns (e.g., database connections or memory) around 12:13:25, leading to slow responses and errors that propagate to gateway.
3. dependency_unavailable in orders (h3): orders could not reach one of its dependencies (postgres, payments, inventory, or notifications) starting around 12:13:25, causing cascading errors to gateway.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['3', '12', '12']): orders had no ERROR logs and only 3 WARN lines (cache miss at 12:12:15, slow health at 12:12:35, config reload at 12:12:40), with no slow query or connection pool exhaustion around 12:13:25. _[get_service_graph c4]_
- **e2** (logs, contradicts h1, values not found in raw result: ['12', '13', '25']): search_logs for orders ERROR level returned no lines, so there were no error spikes in orders at 12:13:25. _[search_logs c5]_
- **e3** (logs, contradicts h1, values not found in raw result: ['13', '25']): orders WARN patterns showed no database performance or timeout patterns around 12:13:25. _[search_logs c6]_
- **e4** (logs, contradicts h1, usable): gateway ERROR logs show a TypeError in app/pricing.py starting at 12:13:25, which is a code issue in gateway itself rather than orders database performance. _[search_logs c7]_
- **e5** (logs, contradicts h1, values not found in raw result: ['13', '25']): search for 'slow' in orders ALL level returned only the same 12:12:35 health check warning, with no slow query logs around 12:13:25. _[search_logs c8]_
- **e6** (metrics, contradicts h1, usable): orders db_query_p95 showed no sustained departure from normal (normal 0.021, max 0.025, min 0.016), contradicting the claim that orders' postgres queries slowed down starting around 12:13:25. _[query_metrics c12]_
- **e7** (metrics, contradicts h2, verifier: INSUFFICIENT): orders db_pool_in_use showed no sustained departure from normal (normal 5.90, now 4.47, max 7.00, min 4.17), contradicting the claim that orders exhausted a resource it owns around 12:13:25. _[query_metrics c13]_
- **e8** (changes, contradicts h1, values not found in raw result: ['07', '7', '13']): The orders release d-6a3 at 07:11:00 only modified app/handlers/cart.py with a 7-line fix for empty cart, which is too minor to cause database slowness starting at 12:13:25. _[get_alert c1]_
- **e9** (changes, contradicts h1, values not found in raw result: ['99', '12', '11']): The notifications release d-99f at 12:11:20 only modified app/settings.py with a settings loader refactor, and notifications depends on redis, not postgres, so it cannot explain orders' postgres query slowdown. _[get_service_graph c2]_
- **e10** (changes, contradicts h4, values not found in raw result: ['895']): The gateway release d-895 at 12:13:14 is a feat to apply discount codes at checkout, and the incident started at 12:13:25, so the gateway code change is after the incident and cannot be the root cause. _[scan_anomalies c3]_
- **e11** (logs, contradicts h4, values not found in raw result: ['No ERROR+ log lines for gateway matching TypeError app/pricing.py']): search_logs for gateway ERROR with query 'TypeError app/pricing.py' returned 'No ERROR+ log lines for gateway matching TypeError app/pricing.py'. _[search_logs c18]_
- **e12** (logs, contradicts h4, values not found in raw result: ['No ERROR+ log lines for gateway matching 12:13:25']): search_logs for gateway ERROR with query '12:13:25' returned 'No ERROR+ log lines for gateway matching 12:13:25'. _[search_logs c19]_
- **e13** (logs, contradicts h1, values not found in raw result: ['No ERROR+ log lines for orders matching 12:13:25']): search_logs for orders ERROR with query '12:13:25' returned 'No ERROR+ log lines for orders matching 12:13:25'. _[search_logs c20]_
- **e14** (metrics, contradicts h4, values not found in raw result: ['12', '13', '25']): The service graph shows gateway calls orders and depends on nothing external, so a TypeError in app/pricing.py in gateway would require an internal code change in gateway itself, but the anomaly scan shows gateway error_rate went up at 12:13:25 with no prior gateway-specific metric departure reported. _[get_service_graph c21]_
- **e15** (logs, contradicts h4, usable): No ERROR+ log lines for gateway matching 'app/pricing.py TypeError' were found. _[search_logs c24]_
- **e16** (logs, contradicts h4, usable): No ERROR+ log lines for gateway matching '12:13:25' were found. _[search_logs c25]_
- **e17** (logs, contradicts h4, provenance incomplete): No ERROR+ log lines for gateway matching '12:13' were found in the ALL-level log search. _[ ]_
- **e18** (logs, contradicts h4, values not found in raw result: ['app/pricing.py', 'app/pricing.py', '13']): search_logs for gateway service with query 'app/pricing.py' at level ALL returned no results, so no ERROR or WARN lines containing 'app/pricing.py' were found around 12:13:25. _[get_alert c1]_

## Open contradictions
- e4 against h1
- e6 against h1

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The h1 hypothesis is contradicted by metrics showing no orders database slowdown and by the absence of any orders error logs at the incident time. The h4 hypothesis is contradicted by the complete lack of gateway ERROR logs for the claimed TypeError, so neither can be accepted without further log and metric validation.

_Cost: 60268 tokens, 45 model calls, 25 tool calls, ₹0.8381, 28.9s_