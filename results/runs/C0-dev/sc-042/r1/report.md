# Preliminary investigation report: C0-sc-042-r1

**Root cause:** resource exhaustion in **payments**. payments experienced a request queue backlog of 188 queued requests starting at 06:15:50, causing extreme latency (4.66s) and high CPU (0.824), which cascaded to gateway and orders errors.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 5.00, calibrated 0.83

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments experienced a request queue backlog of 188 queued requests starting at 06:15:50, causing extreme latency (4.66s) and high CPU (0.824), which cascaded to gateway and orders errors.
2. dependency_unavailable in orders (h2): orders logged upstream timeout to payments (5s) from 06:16:55, but this is a downstream effect of the payments queue buildup.
3. code_change in gateway (h3): gateway deployed a logging feature at 04:13:00, but this is unlikely to cause the observed latency and error patterns.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments latency_p95 departed at 06:15:15 (normal 0.136, now 4.66). _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): payments error_rate was normal (0.001) despite high latency, indicating a queue/backlog rather than outright failure. _[query_metrics c11]_
- **e3** (single, supports h1, usable): payments logs showed 'backlog growing: 188 requests queued' from 06:15:50 to 06:18:25. _[search_logs c16]_
- **e4** (single, supports h1, usable): payments latency_p95 was 4.66s with max 4.66 and min 0.112, departed at 06:15:15. _[query_metrics c10]_
- **e5** (single, supports h1, usable): payments cpu was 0.824 (normal 0.227) starting at 06:16:00, max 0.824. _[query_metrics c12]_
- **e6** (single, contradicts h2, usable): orders logs showed 'payments: upstream timeout (5s)' from 06:16:55, which is after the payments latency spike and thus a downstream symptom. _[search_logs c19]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 07:36:41 UTC, needs role `approver`

## Summary
The root cause is in payments, which developed a request queue backlog of 188 queued requests starting at 06:15:50, causing extreme latency (4.66s) and high CPU (0.824). This cascaded to orders and gateway errors. The recent dependency bumps in payments and orders are the only code changes, but the backlog pattern points to resource exhaustion in payments.

_Cost: 100707 tokens, 27 model calls, 24 tool calls, ₹1.2660, 15.4s_