# Preliminary investigation report: C0-sc-059-r3

**Root cause:** database performance in **inventory**. inventory's database query p95 latency spiked to 1.82s at 05:01:25 due to slow postgres queries, causing downstream orders and gateway latency.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. database_performance in inventory (h1): inventory's database query p95 latency spiked to 1.82s at 05:01:25 due to slow postgres queries, causing downstream orders and gateway latency.
2. dependency_unavailable in orders (h2): orders could appear slow because it calls inventory, but this is a symptom of inventory's database performance issue.
3. resource_exhaustion in inventory (h3): inventory could be out of memory or CPU, but db_pool_in_use and no other resource metrics show sustained departure.

## Evidence
- **e1** (single, supports h1, usable): inventory latency_p95 and db_query_p95 both departed from normal (up) at 05:01:25, before orders at 05:01:35 and gateway at 05:02:00. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): inventory db_query_p95 is now 1.82s (normal 0.023), max 1.82, departed at 05:01:25. _[query_metrics c4]_
- **e3** (single, supports h1, usable): inventory db_pool_in_use is now 6.60 (normal 4.99) with no sustained departure, ruling out resource exhaustion. _[query_metrics c7]_
- **e4** (single, supports h1, usable): Alert HighLatency on orders fired at 05:03:11 UTC for orders p95 latency above 1s for 30s. _[get_alert c1]_
- **e5** (single, supports h1, usable): Service graph shows orders calls inventory, which depends on postgres, confirming the call path. _[get_service_graph c3]_
- **e6** (single, contradicts h1, usable): Only recent deploy for inventory was a dependency bump at 04:00:00 with no code changes, so config_change or code_change is unlikely. _[list_deploys c5]_

## Open contradictions
- e6 against h1

## Proposed action
rollback **inventory** {'to_deploy': 'd-a27'} - status awaiting_approval, expires 07:48:26 UTC, needs role `approver`

## Summary
The inventory service experienced a database performance degradation at 05:01:25, with db_query_p95 rising to 1.82s and latency_p95 to 1.87s. This preceded the orders alert at 05:03:11 and gateway impact at 05:02:00. No resource exhaustion or recent code changes were found, pointing to a database performance issue in inventory as the root cause.

_Cost: 30220 tokens, 15 model calls, 9 tool calls, ₹0.3897, 8.5s_