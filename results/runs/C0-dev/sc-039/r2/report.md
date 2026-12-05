# Preliminary investigation report: C0-sc-039-r2

**Root cause:** config change in **orders**. The orders service's settings loader refactor in the 08:22:00 release (commit 1d960239d0) broke a configuration that caused downstream latency in payments starting at 09:23:15, which then cascaded to orders and gateway.

**Gate:** pass  |  confidence: stated 0.65, agreement n/a, evidence margin 5.00, calibrated 0.76

## Hypotheses (ranked)
1. config_change in orders (h1): The orders service's settings loader refactor in the 08:22:00 release (commit 1d960239d0) broke a configuration that caused downstream latency in payments starting at 09:23:15, which then cascaded to orders and gateway.
2. resource_exhaustion in payments (h2): payments experienced a queue depth and CPU spike at 09:23:40, suggesting resource exhaustion, but this followed the initial latency departure and lacks a clear trigger.
3. code_change in payments (h3): The payments release at 05:22:00 (commit de45b10a6e) added request ID logging, but this predates the incident by hours and is unlikely to cause the observed latency.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments latency_p95 departed at 09:23:15 (normal 0.128, now 7.35), the earliest anomaly before orders and gateway. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): get_service_graph shows orders calls payments, so a config change in orders can propagate to payments and then to gateway. _[get_service_graph c3]_
- **e3** (single, supports h1, usable): list_deploys shows the most recent release before the incident is orders at 2026-10-10 08:22:00 (commit 1d960239d0, by s.okafor): refactor: tidy settings loader. _[list_deploys c8]_
- **e4** (single, supports h1, usable): get_commit_diff for 1d960239d0 shows only app/settings.py was changed (+22 -18), indicating a config_change. _[get_commit_diff c9]_
- **e5** (single, contradicts h1, usable): search_logs for orders with query 'settings' returned no WARN lines, so no immediate log evidence of a settings error in orders. _[search_logs c11]_
- **e6** (single, supports h2, usable): search_logs for payments shows a WARN at 09:23:40: request queue depth 203 exceeds limit 200, and query_metrics shows payments cpu rose to 0.779 at 09:23:40. _[search_logs c12]_
- **e7** (single, supports h1, usable): orders latency_p95 departed at 09:23:35 (normal 0.070, now 6.52), after payments latency, showing propagation from payments to orders. _[query_metrics c15]_
- **e8** (single, supports h1, usable): search_logs for orders shows ERROR first at 09:23:55: payments: upstream timeout (5s), confirming orders failed because payments was slow. _[search_logs c17]_
- **e9** (single, supports h1, usable): gateway error_rate departed at 09:24:00 (normal 0.002, now 0.469), the final step in the cascade from payments through orders to gateway. _[query_metrics c22]_

## Open contradictions
- e5 against h1

## Proposed action
rollback **orders** {'to_deploy': 'd-4d5'} - status awaiting_approval, expires 07:34:33 UTC, needs role `approver`

## Summary
The incident began with a payments latency_p95 spike at 09:23:15, followed by orders latency at 09:23:35 and errors at 09:23:55 due to payments upstream timeouts, then gateway errors at 09:24:00. The most recent change on the call path is the orders config_change at 08:22:00 (settings loader refactor), which is the most likely root cause, though direct log evidence in orders is absent. An alternative is resource exhaustion in payments, but the latency departure preceded the queue depth and CPU warnings.

_Cost: 104950 tokens, 27 model calls, 24 tool calls, ₹1.3411, 22.2s_