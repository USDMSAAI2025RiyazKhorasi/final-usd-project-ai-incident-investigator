# Preliminary investigation report: C0-sc-060-r2

**Root cause:** database performance in **inventory**. inventory's database query p95 latency spiked to 1.82s at 12:19:10 due to a slow UPDATE stock query, causing orders and gateway latency to rise.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 2.00, calibrated 0.80

## Hypotheses (ranked)
1. database_performance in inventory (h1): inventory's database query p95 latency spiked to 1.82s at 12:19:10 due to a slow UPDATE stock query, causing orders and gateway latency to rise.
2. dependency_unavailable in orders (h2): orders could be seen as having a dependency issue if the slow inventory database were interpreted as unavailable, but the root is inventory's query slowness.
3. code_change in inventory (h3): the inventory release d-686 at 09:17:00 bumped dependencies and could have introduced the slow query, but there is no direct evidence linking the commit to the query.

## Evidence
- **e1** (single, supports h1, usable): inventory latency_p95 and db_query_p95 departed at 12:19:10, before orders at 12:19:30 and gateway at 12:19:50. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): inventory logs show 16x WARN 'slow query detected (297 ms): UPDATE stock SET reserved = reserved + $1' from 12:19:20 to 12:21:35. _[search_logs c15]_
- **e3** (single, supports h1, usable): inventory dependency_up remained 1.00 with no sustained departure, ruling out dependency unavailability. _[query_metrics c12]_
- **e4** (single, contradicts h1, usable): inventory db_pool_in_use was 6.78 with no sustained departure, ruling out resource exhaustion. _[query_metrics c6]_
- **e5** (single, contradicts h3, usable): the only pre-incident deploy on inventory was a dependency bump with no code change evidence linking to the slow query. _[list_deploys c9]_

## Open contradictions
- e4 against h1

## Proposed action
rollback **inventory** {'to_deploy': 'd-80e'} - status awaiting_approval, expires 07:48:41 UTC, needs role `approver`

## Summary
The root cause is inventory database performance degradation: a slow UPDATE stock query caused inventory db_query_p95 to spike to 1.82s at 12:19:10, which then propagated to orders and gateway latency. No resource exhaustion or dependency unavailability was found, and the only prior deploy was a dependency bump with no direct link to the query.

_Cost: 37119 tokens, 18 model calls, 16 tool calls, ₹0.4664, 9.4s_