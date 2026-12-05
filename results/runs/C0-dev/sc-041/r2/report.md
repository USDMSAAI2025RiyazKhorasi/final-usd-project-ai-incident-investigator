# Preliminary investigation report: C0-sc-041-r2

**Root cause:** resource exhaustion in **payments**. payments experienced a latency spike starting at 23:01:20 due to request queue depth approaching its limit and elevated CPU, causing downstream orders timeouts and gateway 5xx errors.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 5.00, calibrated 0.83

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments experienced a latency spike starting at 23:01:20 due to request queue depth approaching its limit and elevated CPU, causing downstream orders timeouts and gateway 5xx errors.
2. dependency_unavailable in orders (h2): orders error rate rose at 23:02:20 due to upstream timeout from payments, but this is a downstream symptom rather than the root cause.
3. code_change in gateway (h3): gateway had a dependency bump at 22:00:00, but the latency and error anomalies started in payments at 23:01:20, well after the deploy, making this unlikely.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments latency_p95 departed at 23:01:20, the earliest anomaly before orders at 23:01:25 and gateway at 23:01:30. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics confirmed payments latency_p95 was 4.64s at 23:01:20, up from normal 0.133s. _[query_metrics c4]_
- **e3** (single, supports h1, usable): orders logs showed 10x ERROR 'gave up on payments after upstream timeout' starting at 23:02:25, confirming payments slowness caused downstream failures. _[search_logs c14]_
- **e4** (single, supports h1, usable): payments logs showed 12x WARN 'request queue depth 171 exceeds limit 200' from 23:01:45 to 23:04:35, indicating resource pressure. _[search_logs c6]_
- **e5** (single, supports h1, usable): query_metrics showed payments cpu rose to 0.831 at 23:02:05 from normal 0.223, supporting resource exhaustion. _[query_metrics c7]_
- **e6** (single, contradicts h3, usable): list_deploys showed payments release d-92c at 20:00:00, well before the 23:01:20 incident, and the commit diff was a minor cart fix unlikely to cause this. _[list_deploys c10]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 07:36:10 UTC, needs role `approver`

## Summary
The earliest anomaly was payments latency_p95 at 23:01:20, followed by orders error_rate at 23:02:20 and gateway error_rate at 23:02:25. Payments logs show request queue depth approaching its limit and CPU elevated to 0.831, indicating resource exhaustion. The gateway 5xx alert is a downstream symptom of payments slowness.

_Cost: 79321 tokens, 27 model calls, 25 tool calls, ₹0.9906, 20.7s_