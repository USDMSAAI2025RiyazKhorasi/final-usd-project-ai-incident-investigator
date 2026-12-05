# Preliminary investigation report: C0-sc-043-r3

**Root cause:** resource exhaustion in **payments**. payments request handlers stalled waiting for CPU, causing p95 latency to spike above 1s starting at 13:30:55 UTC.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 5.00, calibrated 0.83

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments request handlers stalled waiting for CPU, causing p95 latency to spike above 1s starting at 13:30:55 UTC.
2. dependency_unavailable in orders (h2): orders experienced upstream timeouts to payments at 13:32:40, but this is a downstream symptom of the payments issue.
3. resource_exhaustion in gateway (h3): gateway latency_p95 also departed at 13:30:55, but it calls orders which was not yet slow, making it likely a correlated symptom rather than the root cause.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments latency_p95 departed from normal (up to 1.94 from 0.150) at 13:30:55, the earliest in the call path to the alerting service. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): search_logs on payments found a WARN line: 'request handler stalled 935ms waiting for CPU' first seen at 13:32:35 and last at 13:33:15. _[search_logs c16]_
- **e3** (single, contradicts h2, usable): search_logs on orders found ERROR lines 'payments: upstream timeout (5s)' starting at 13:32:40, which is after the payments latency departure and thus a downstream symptom. _[search_logs c17]_
- **e4** (single, supports h1, usable): query_metrics on payments db_query_p95 showed no sustained departure (normal 0.023, now 0.024), ruling out database_performance as the cause. _[query_metrics c11]_
- **e5** (single, supports h1, usable): query_metrics on payments dependency_up showed no departure (normal 1.00, now 1.00), ruling out dependency_unavailable to the bank. _[query_metrics c5]_
- **e6** (single, contradicts h3, usable): query_metrics on orders latency_p95 departed at 13:31:05, which is after payments at 13:30:55, so orders is not the root cause. _[query_metrics c12]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 07:38:02 UTC, needs role `approver`

## Summary
The HighLatency alert on payments originated in the payments service itself. The earliest anomaly in the call path is payments p95 latency departing at 13:30:55. A direct log in payments shows request handlers stalled waiting for CPU. Database and dependency health are normal, and downstream orders only started timing out at 13:32:40 after payments was already slow. Therefore, the root cause is CPU resource exhaustion in payments.

_Cost: 64420 tokens, 22 model calls, 20 tool calls, ₹0.8325, 15.9s_