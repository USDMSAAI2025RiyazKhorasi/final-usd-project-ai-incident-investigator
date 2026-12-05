# Preliminary investigation report: C0-sc-039-r3

**Root cause:** resource exhaustion in **payments**. payments experienced a sudden CPU spike to 0.779 and latency_p95 of 7.35s starting at 09:23:15, with its request queue depth exceeding the limit of 200 at 09:23:40, causing downstream orders and gateway to slow down and error.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 4.00, calibrated 0.82

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments experienced a sudden CPU spike to 0.779 and latency_p95 of 7.35s starting at 09:23:15, with its request queue depth exceeding the limit of 200 at 09:23:40, causing downstream orders and gateway to slow down and error.
2. code_change in orders (h2): orders had a refactor deploy at 08:22:00 that could have altered request patterns to payments, though the anomaly started in payments first.
3. code_change in payments (h3): an unlisted or indirect code change in payments or a dependency could have introduced a performance regression, but no recent deploy beyond a minor logging change was found.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments latency_p95 departed at 09:23:15 and payments cpu at 09:23:40, before orders and gateway anomalies. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics for payments latency_p95 showed normal 0.128 now 7.35 departed at 09:23:15. _[query_metrics c5]_
- **e3** (single, supports h1, usable): query_metrics for payments cpu showed normal 0.182 now 0.779 departed at 09:23:40. _[query_metrics c6]_
- **e4** (single, supports h1, usable): search_logs for payments found 10x WARN 'request queue depth 203 exceeds limit 200' first seen at 09:23:40. _[search_logs c9]_
- **e5** (single, supports h1, usable): query_metrics for payments request_rate showed normal 22.57 now 21.79 with no sustained departure, indicating the queue depth issue is not due to a traffic spike. _[query_metrics c14]_
- **e6** (single, contradicts h1, usable): query_metrics for payments dependency_up showed normal 1.00 with no departure, ruling out the bank API being unreachable. _[query_metrics c7]_
- **e7** (single, contradicts h2, usable): query_metrics for orders error_rate showed it departed at 09:23:55, after payments latency_p95 at 09:23:15, so orders is a victim not the root cause. _[query_metrics c18]_

## Open contradictions
- e6 against h1

## Proposed action
restart **payments**  - status awaiting_approval, expires 07:34:47 UTC, needs role `approver`

## Summary
The earliest anomaly was payments latency_p95 at 09:23:15 and payments CPU at 09:23:40, followed by orders latency and error rate, then gateway error rate. payments had a request queue depth warning (203 > 200) at 09:23:40 with normal request rate and dependency_up, indicating a resource exhaustion or performance bottleneck in payments itself. The only recent deploy in payments was a minor logging change, so the root cause is likely an underlying resource or code issue in payments causing CPU saturation and queue buildup.

_Cost: 75673 tokens, 25 model calls, 23 tool calls, ₹0.9669, 13.8s_