# Preliminary investigation report: C0-sc-040-r2

**Root cause:** code change in **payments**. The payments service began experiencing high latency and CPU starting at 16:27:15 after a release, causing a backlog of 306 queued requests that propagated to orders and gateway.

**Gate:** pass  |  confidence: stated 0.75, agreement n/a, evidence margin 4.00, calibrated 0.79

## Hypotheses (ranked)
1. code_change in payments (h1): The payments service began experiencing high latency and CPU starting at 16:27:15 after a release, causing a backlog of 306 queued requests that propagated to orders and gateway.
2. code_change in orders (h2): The orders service release at 14:25 could have introduced a logging or request handling issue that increased latency and error rate.
3. resource_exhaustion in payments (h3): High CPU in payments (0.839 vs normal 0.243) could indicate resource exhaustion, though memory remains normal.

## Evidence
- **e1** (single, supports h1, usable): payments latency_p95 departed from normal (up) at 16:27:15, the earliest anomaly, followed by orders latency_p95 at 16:27:30 and gateway latency_p95 at 16:27:50. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): payments cpu departed from normal (up) at 16:28:00 to 0.839 from normal 0.243, indicating high resource usage in the service that first showed latency issues. _[query_metrics c16]_
- **e3** (single, supports h1, usable): search_logs on payments with level ALL and query error returned no matching lines, showing the high latency is not due to visible errors but likely a code or performance issue. _[search_logs c19]_
- **e4** (single, supports h1, usable): search_logs on payments with level WARN found 13x WARN of 'backlog growing: 306 requests queued' first at 16:28:10 and last at 16:30:15, confirming a processing bottleneck in payments. _[search_logs c21]_

## Proposed action
rollback **payments** {'to_deploy': 'd-011'} - status awaiting_approval, expires 07:35:14 UTC, needs role `approver`

## Summary
The earliest anomaly was payments latency_p95 at 16:27:15, followed by orders and gateway issues. The payments service shows high CPU (0.839) and a backlog of 306 queued requests, with no error logs. This indicates a code or performance issue in payments that caused a processing bottleneck, which then propagated to orders and gateway. The most recent payments release at 09:25 on 2026-10-10 (commit 7126e7d0cd) is a candidate, though the exact code change is small.

_Cost: 77019 tokens, 27 model calls, 21 tool calls, ₹0.9671, 11.1s_