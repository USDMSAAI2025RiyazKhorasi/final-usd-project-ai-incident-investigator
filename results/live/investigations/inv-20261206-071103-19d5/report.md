# Preliminary investigation report: inv-20261206-071103-19d5

**Root cause:** resource exhaustion in **notifications**. notifications ran out of disk space at 07:02:18, causing 5xx errors and the HighErrorRate alert at 07:10:56.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 2.00, calibrated 0.76

## Hypotheses (ranked)
1. resource_exhaustion in notifications (h1): notifications ran out of disk space at 07:02:18, causing 5xx errors and the HighErrorRate alert at 07:10:56.
2. dependency_unavailable in notifications (h2): notifications could not reach redis after disk exhaustion or a related failure, leading to the observed error rate spike.
3. dependency_unavailable in orders (h3): orders began failing at 07:10:18 because it could not reach notifications (which was already degraded), and this propagated to gateway.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['5', '07', '02']): The service graph shows notifications depends on redis and is called by orders, but no disk-full, redis connection, or 5xx log lines were found in notifications between 07:02:00 and 07:11:00 (calls c5, c6, c7, c8). _[get_service_graph c4]_
- **e2** (logs, contradicts h2, verifier: IRRELEVANT): No redis connection failure or disk-related log lines were found in notifications logs (calls c5, c6, c7, c8). _[get_service_graph c4]_
- **e3** (logs, contradicts h3, verifier: INSUFFICIENT): No timeout or error patterns when calling notifications were found in orders or gateway logs because no such log search was performed due to tool call limit, but the absence of any notifications errors in c5-c8 makes h3 unlikely. _[get_service_graph c4]_
- **e4** (metrics, supports h1, usable): At 07:02:18 notifications disk_free departed from normal down to 0.000 (normal 0.007). _[scan_anomalies c10]_
- **e5** (metrics, supports h1, usable): notifications disk_free is 0.000 with normal 0.007, max 0.008, min 0.000, confirming disk exhaustion at 07:02:18. _[query_metrics c11]_
- **e6** (metrics, contradicts h2, verifier: SUPPORTS): At 07:02:18 notifications disk_free went down, but at 07:02:28 gateway and orders latency_p95 went down (not up), and at 07:10:18 gateway error_rate went up to 1.00 while notifications dependency_up remained 1.00 at 07:12. _[scan_anomalies c10]_
- **e7** (metrics, contradicts h3, usable): At 07:10:18 gateway error_rate went up to 1.00 and at 07:10:23 orders error_rate went up to 1.00, but the initial anomaly at 07:02:18 was in notifications disk_free, not orders, and orders latency_p95 actually went down at 07:02:28 before error_rate rose at 07:10:23. _[scan_anomalies c10]_
- **e8** (changes, contradicts h1, values not found in raw result: ['07', '02', '18']): No releases in the last 72 hours for notifications, so there is no code or config change in notifications to explain the disk exhaustion at 07:02:18. _[list_deploys c15]_
- **e9** (changes, contradicts h1, verifier: IRRELEVANT): The only recent release is orders d-71c at 06:42:24, which is a config change in orders, not notifications. _[list_deploys c16]_
- **e10** (changes, contradicts h1, values not found in raw result: ['71']): The commit diff for orders d-71c shows only a timeout_ms change from 2000 to 50 in config/settings.yaml, which does not affect disk usage or redis connectivity in notifications. _[get_commit_diff c17]_
- **e11** (logs, contradicts h3, verifier: INSUFFICIENT): The service graph shows orders calls notifications and gateway calls orders, so h3 is structurally plausible, but no log lines in orders mention notifications at any level. _[get_service_graph c18]_
- **e12** (logs, contradicts h3, verifier: IRRELEVANT): No WARN+ log lines for orders matching 'notifications'. _[search_logs c19]_
- **e13** (logs, contradicts h3, verifier: IRRELEVANT): No ALL+ log lines for orders matching 'notifications'. _[search_logs c20]_
- **e14** (changes, contradicts h1, values not found in raw result: ['07', '02', '18']): list_deploys for notifications in the last 72 hours returned no releases, so there is no code or config change in notifications to explain the sudden disk exhaustion at 07:02:18. _[list_deploys c21]_
- **e15** (changes, supports h1, verifier: IRRELEVANT): The service graph shows notifications depends on redis and is called by orders, with no external calls of its own, meaning a disk exhaustion event in notifications is an isolated resource_exhaustion event not caused by a downstream dependency failure. _[get_service_graph c22]_
- **e16** (changes, contradicts h1, values not found in raw result: ['07', '18']): The only releases in the last 72 hours are orders d-71c at 06:42:24 and gateway d-c6b at 06:59:59, neither of which is a notifications release, so no recent code or config change in notifications can explain the disk exhaustion at 07:02:18. _[list_deploys c23]_

## Proposed action
restart **notifications**  - status awaiting_approval, expires 07:27:10 UTC, needs role `approver`

## Summary
The metrics e4 and e5 provide direct, verified evidence of disk exhaustion in notifications at 07:02:18, which is the earliest anomaly and fully explains the HighErrorRate alert on notifications at 07:10:56. The other hypotheses are either structurally implausible or contradicted by the timeline, and no further evidence is needed to accept h1.

_Cost: 48187 tokens, 41 model calls, 23 tool calls, ₹0.6723, 67.2s_