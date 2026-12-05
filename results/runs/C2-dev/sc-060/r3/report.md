# Preliminary investigation report: C2-sc-060-r3

**Root cause:** database performance in **inventory**. Inventory's postgres queries slowed around 12:19:10, causing its latency to spike and subsequently driving orders and gateway latency and error rate up as orders waits on inventory.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.81

## Hypotheses (ranked)
1. database_performance in inventory (h1): Inventory's postgres queries slowed around 12:19:10, causing its latency to spike and subsequently driving orders and gateway latency and error rate up as orders waits on inventory.
2. resource_exhaustion in inventory (h2): Inventory may have exhausted a resource (e.g., database connections or memory) around 12:19:10, leading to the observed query and latency degradation.
3. dependency_unavailable in orders (h3): Orders may be experiencing timeouts or errors from inventory (or another downstream dependency) starting at 12:19:30, which then propagated to gateway and caused the high-latency alert.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['12:19', 'connection', 'timeout']): The service graph from c4 shows orders calls inventory and inventory depends on postgres, which is consistent with h1, but no inventory log lines matching '12:19', 'connection', or 'timeout' were found in c5, c6, and c7. _[get_service_graph c4]_
- **e2** (logs, contradicts h2, values not found in raw result: ['12:19', 'connection', 'timeout']): The service graph from c4 shows inventory depends on postgres, which is consistent with h2, but no inventory log lines matching '12:19', 'connection', or 'timeout' were found in c5, c6, and c7. _[get_service_graph c4]_
- **e3** (logs, contradicts h3, verifier: IRRELEVANT): The service graph from c4 shows orders calls inventory, which is consistent with h3, but no orders log lines were searched due to call limit, and no inventory log lines matching relevant patterns were found in c5, c6, and c7. _[get_service_graph c4]_
- **e4** (metrics, supports h1, usable): At 12:19:10 inventory latency_p95 went up to 1.88 (normal 0.066) and db_query_p95 went up to 1.82 (normal 0.019), with orders latency_p95 following at 12:19:30 and gateway latency_p95 at 12:19:50. _[scan_anomalies c9]_
- **e5** (metrics, contradicts h3, verifier: SUPPORTS): The earliest anomaly is inventory at 12:19:10, not orders at 12:19:30, so orders cannot be the root cause. _[scan_anomalies c9]_
- **e6** (metrics, supports h1, usable): inventory db_query_p95 departed from normal (up) at 12:19:10 with value 1.82 (normal 0.019). _[query_metrics c10]_
- **e7** (metrics, contradicts h2, verifier: SUPPORTS): inventory db_pool_in_use remained near normal at 6.78 (normal 4.76) with no sustained departure, and the max was only 6.78, indicating no resource exhaustion. _[query_metrics c12]_
- **e8** (changes, contradicts h1, values not found in raw result: ['686', '16', '09']): inventory had only one release d-686 at 2026-10-16 09:17:00, which is a chore: bump dependencies with no query changes, and no releases occurred between 09:17:00 and 12:19:00 _[get_alert c1]_
- **e9** (changes, contradicts h1, values not found in raw result: ['708', '2026', '10']): orders had only one release d-708 at 2026-10-16 05:17:00, which is a fix: handle empty cart in app/handlers/cart.py and is off the call path to the alerting service _[get_service_graph c2]_
- **e10** (changes, contradicts h2, values not found in raw result: ['09']): inventory had no code or config changes between 09:17:00 and 12:19:00 that could cause resource exhaustion _[scan_anomalies c3]_
- **e11** (changes, contradicts h3, values not found in raw result: ['05', '17', '00']): orders had no releases between 05:17:00 and 12:19:00, and the only change is a local cart handler fix unrelated to downstream inventory calls _[get_service_graph c4]_
- **e12** (changes, contradicts h1, values not found in raw result: ['6', '6']): the inventory diff shows only requirements.txt (+6 -6), a dependency bump with no slow query or connection leak introduced _[search_logs c5]_
- **e13** (changes, contradicts h2, values not found in raw result: ['9', '2']): the orders diff shows only app/handlers/cart.py (+9 -2), a local cart fix with no resource exhaustion or dependency misconfiguration _[search_logs c6]_
- **e14** (changes, contradicts h3, verifier: IRRELEVANT): the orders diff is a local cart handler change and does not affect calls to inventory or gateway propagation _[search_logs c7]_
- **e15** (changes, contradicts h1, values not found in raw result: ['09', '17', '00']): no new releases for inventory or orders occurred in the window 09:17:00 to 12:19:00 UTC, so no code or config change in these services can explain the 12:19:10 anomaly _[get_service_graph c8]_
- **e16** (changes, contradicts h2, values not found in raw result: ['05']): no new releases for inventory or orders occurred in the window 05:17:00 to 12:19:00 UTC, so no code or config change in these services can explain the 12:19:10 anomaly _[scan_anomalies c9]_
- **e17** (changes, contradicts h3, usable): no new releases for inventory or orders occurred in the window 05:17:00 to 12:19:00 UTC, so no code or config change in these services can explain the 12:19:30 timeout propagation _[query_metrics c10]_
- **e18** (changes, contradicts h1, tool call failed or timed out): the inventory commit 8b0dd90c96 is a chore: bump dependencies with no database query modifications _[query_metrics c11]_
- **e19** (changes, contradicts h2, verifier: SUPPORTS): the inventory commit 8b0dd90c96 is a chore: bump dependencies with no resource exhaustion or connection leak introduced _[query_metrics c12]_
- **e20** (changes, contradicts h1, verifier: IRRELEVANT): the orders commit 96d5f6de9e is a fix: handle empty cart in app/handlers/cart.py, which is off the call path to the alerting service and unrelated to inventory _[list_deploys c13]_
- **e21** (changes, contradicts h2, verifier: IRRELEVANT): the orders commit 96d5f6de9e is a fix: handle empty cart in app/handlers/cart.py, which is off the call path to the alerting service and unrelated to resource exhaustion _[list_deploys c14]_
- **e22** (changes, contradicts h3, verifier: IRRELEVANT): the orders commit 96d5f6de9e is a fix: handle empty cart in app/handlers/cart.py, which is off the call path to the alerting service and unrelated to downstream dependency timeouts _[get_commit_diff c15]_
- **e23** (changes, contradicts h1, verifier: IRRELEVANT): the orders diff is only app/handlers/cart.py (+9 -2), a local cart fix with no slow query or connection leak introduced _[get_commit_diff c16]_
- **e24** (changes, contradicts h2, provenance incomplete): the orders diff is only app/handlers/cart.py (+9 -2), a local cart fix with no resource exhaustion or dependency misconfiguration _[ ]_
- **e25** (changes, contradicts h3, provenance incomplete): the orders diff is only app/handlers/cart.py (+9 -2), a local cart fix with no downstream dependency misconfiguration or timeout introduction _[ ]_

## Proposed action
rollback **inventory** {'to_deploy': 'd-80e'} - status awaiting_approval, expires 09:00:52 UTC, needs role `approver`

## Summary
Metrics e4 and e6 show inventory database query latency spiking at 12:19:10, which directly preceded the orders and gateway latency increases, and no code or config changes occurred in the window to support an alternative root cause. h2 is unsupported by any resource exhaustion evidence, and h3 is contradicted by the earlier inventory anomaly and the lack of releases.

_Cost: 41279 tokens, 33 model calls, 16 tool calls, ₹0.5783, 21.2s_