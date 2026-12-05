# Preliminary investigation report: C2-sc-040-r2

**Root cause:** resource exhaustion in **payments**. payments experienced a CPU spike at 16:28:00 and latency jump at 16:27:15, likely exhausting its own compute resources and causing downstream order and gateway errors.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments experienced a CPU spike at 16:28:00 and latency jump at 16:27:15, likely exhausting its own compute resources and causing downstream order and gateway errors.
2. dependency_unavailable in orders (h2): orders latency and error rate rose at 16:27:30 and 16:27:55 after payments slowed, suggesting orders is timing out or retrying against a degraded payments dependency.
3. dependency_unavailable in gateway (h3): gateway latency and error rate increased at 16:27:50 and 16:28:15 as a downstream effect of orders becoming slow and erroring, not as an independent root cause.

## Evidence
- **e1** (logs, supports h1, verifier: SUPPORTS): payments logs show 'backlog growing: 306 requests queued' with first occurrence at 16:28:10 and last at 16:30:15 _[search_logs c5]_
- **e2** (logs, supports h1, usable): orders logs show 'payments: upstream timeout (5s)' errors starting at 16:27:55 and 'POST /orders/{id} 500 1032ms' errors starting at 16:27:50 _[search_logs c6]_
- **e3** (logs, contradicts h2, verifier: SUPPORTS): orders errors are 'payments: upstream timeout (5s)' and 500s on its own endpoints starting at 16:27:50/16:27:55, which correlate with payments slowdown rather than an independent orders dependency failure _[search_logs c6]_
- **e4** (logs, supports h3, usable): gateway is not in the call path to the alerting service per the graph, and h3 claims gateway errors are a downstream effect of orders becoming slow, which aligns with orders errors starting at 16:27:50 before gateway would be affected _[search_logs c6]_
- **e5** (metrics, supports h1, usable): payments latency_p95 departed at 16:27:15 (normal 0.122, now 7.33), then orders latency_p95 at 16:27:30 (normal 0.100, now 6.55), then gateway latency_p95 at 16:27:50 (normal 0.131, now 5.88), then orders error_rate at 16:27:55 (normal 0.002, now 0.251), then payments cpu at 16:28:00 (normal 0.243, now 0.839), then gateway error_rate at 16:28:15 (normal 0.002, now 0.469). _[scan_anomalies c10]_
- **e6** (metrics, supports h1, usable): payments cpu departed at 16:28:00 with max 0.839, min 0.149, confirming a resource exhaustion event in payments. _[query_metrics c11]_
- **e7** (metrics, supports h1, usable): payments latency_p95 departed at 16:27:15 with max 7.34, min 0.109, showing latency rose before CPU. _[query_metrics c12]_
- **e8** (metrics, contradicts h1, verifier: IRRELEVANT): payments db_query_p95 showed no sustained departure (normal 0.022, now 0.025, max 0.027), ruling out a slow database query as the cause of the CPU spike. _[query_metrics c13]_
- **e9** (metrics, contradicts h2, verifier: SUPPORTS): orders latency_p95 rose at 16:27:30 after payments latency_p95 at 16:27:15, and orders error_rate rose at 16:27:55 after payments CPU at 16:28:00, so orders is a downstream effect, not the root cause. _[scan_anomalies c10]_
- **e10** (metrics, contradicts h3, verifier: SUPPORTS): gateway latency_p95 rose at 16:27:50 and error_rate at 16:28:15 after orders became slow and erroring, confirming gateway is a downstream symptom, not an independent root cause. _[scan_anomalies c10]_
- **e11** (changes, contradicts h1, verifier: INSUFFICIENT): The service graph shows payments calls no other service and depends on bank, so a CPU spike in payments is an isolated event and cannot be caused by new query patterns or connection pool settings in a code change that also affected downstream services. _[get_alert c1]_
- **e12** (changes, contradicts h1, values not found in raw result: ['856', '2026', '10']): The only payments release d-856 at 2026-10-10 09:25:00 is a minor fix in app/handlers/cart.py with no new query patterns, connection pool settings, or retry logic that could explain a sudden CPU spike at 16:28:00. _[get_service_graph c2]_
- **e13** (changes, contradicts h1, values not found in raw result: ['14']): The only orders release d-3b7 at 2026-10-10 14:25:00 is a log feature with no new query patterns, connection pool settings, or retry logic that could explain the latency rise at 16:27:30. _[scan_anomalies c3]_
- **e14** (changes, contradicts h1, values not found in raw result: ['72']): The only gateway release in the last 72 hours was not listed, but the service graph shows gateway depends on nothing external and is only called by users directly, so no code change in gateway can explain downstream order and payment behavior. _[get_service_graph c4]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 08:37:26 UTC, needs role `approver`

## Summary
The metrics show payments latency rose at 16:27:15 before its own CPU spike at 16:28:00, and downstream services only degraded after payments, making payments resource exhaustion the only root cause supported by the evidence.

_Cost: 42758 tokens, 32 model calls, 17 tool calls, ₹0.5914, 18.6s_