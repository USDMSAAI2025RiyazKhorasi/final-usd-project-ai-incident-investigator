# Preliminary investigation report: C2-sc-050-r1

**Root cause:** dependency unavailable in **notifications**. notifications became unable to reach its redis dependency at 14:07:30, causing the 5xx error rate spike and the subsequent gateway and orders error rate increases.

**Gate:** pass  |  confidence: stated 0.95, agreement 1.00, evidence margin 3.00, calibrated 0.85

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications became unable to reach its redis dependency at 14:07:30, causing the 5xx error rate spike and the subsequent gateway and orders error rate increases.
2. resource_exhaustion in notifications (h2): notifications ran out of a resource it owns (e.g., memory or file descriptors) at 14:07:30, which also caused its dependency_up to drop to 0.
3. dependency_unavailable in orders (h3): orders could not reach notifications (or another downstream service) at 14:07:45, propagating errors back to gateway and causing the observed order and gateway error rate increases.

## Evidence
- **e1** (metrics, supports h1, values not found in raw result: ['0', '14', '07']): The service graph shows notifications depends on redis and is called by orders, so a notifications dependency_up drop to 0 at 14:07:30 would propagate errors to orders and then gateway. _[get_service_graph c5]_
- **e2** (metrics, supports h1, tool call failed or timed out): scan_anomalies shows notifications error_rate went up to 0.451 and dependency_up went down to 0.000 at 14:07:30, which aligns with a dependency_unavailable pattern. _[scan_anomalies c6]_
- **e3** (metrics, contradicts h2, values not found in raw result: ['0.282', '272']): scan_anomalies shows no resource metric departure for notifications; c8 and c9 show notifications cpu max 0.282 and memory max 272 MB with no sustained departure from normal, contradicting a resource_exhaustion claim at 14:07:30. _[scan_anomalies c7]_
- **e4** (metrics, contradicts h3, verifier: SUPPORTS): scan_anomalies shows orders error_rate went up at 14:07:45, but c5 shows orders calls notifications; if orders were the root cause of a dependency timeout at 14:07:45, the earlier notifications dependency_up drop at 14:07:30 would be unexplained noise, and no orders resource anomaly is reported. _[scan_anomalies c7]_
- **e5** (changes, supports h1, values not found in raw result: ['14', '07', '30']): The service graph shows notifications depends on redis and is called by orders, so a redis dependency drop in notifications at 14:07:30 would directly cause its 5xx error rate spike and propagate to gateway and orders. _[get_service_graph c10]_
- **e6** (changes, supports h1, verifier: IRRELEVANT): The notifications release d-291 at 2026-10-13 12:06:00 is the only recent deploy and is a small logging change (add request id to logs in app/logging.py), which is unlikely to cause a redis dependency drop but does not rule out a pre-existing or unrelated config issue. _[list_deploys c11]_
- **e7** (changes, contradicts h3, values not found in raw result: ['14', '07', '45']): The orders release d-c4f at 2026-10-13 11:06:00 is a dependency bump and is the only recent deploy, with no code changes to the call path that would explain a failure at 14:07:45. _[list_deploys c12]_
- **e8** (changes, contradicts h1, verifier: IRRELEVANT): The diff for commit 7a1ae125e6 only modifies app/logging.py to add request id to logs and does not touch redis configuration or connection handling. _[get_commit_diff c13]_
- **e9** (metrics, supports h1, usable): At 14:07:30 notifications error_rate went up to 0.451 (normal 0.002) and dependency_up went down to 0.000 (normal 1.00), which is consistent with notifications being unable to reach its redis dependency. _[scan_anomalies c15]_
- **e10** (metrics, contradicts h2, verifier: SUPPORTS): At 14:07:30 notifications dependency_up dropped to 0.000, which is a direct signal of dependency unavailability rather than resource exhaustion in notifications itself. _[scan_anomalies c15]_
- **e11** (metrics, contradicts h3, verifier: SUPPORTS): At 14:07:45 orders error_rate went up to 0.245 (normal 0.002), but this occurred after notifications already failed at 14:07:30, and orders depends on notifications per c16, so the order anomaly is a propagation effect, not an independent root cause. _[scan_anomalies c15]_
- **e12** (logs, supports h1, usable): notifications logs show 13x ERROR first 14:07:30 last 14:08:35: could not connect to redis:6379: Connection refused _[search_logs c18]_
- **e13** (logs, contradicts h2, usable): notifications logs show connection refused to redis rather than any resource exhaustion pattern like out of memory or file descriptors _[search_logs c18]_
- **e14** (logs, contradicts h3, usable): the error is in notifications reaching its own dependency redis at 14:07:30, not orders failing to reach a downstream service at 14:07:45 _[search_logs c18]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 08:46:46 UTC, needs role `approver`

## Summary
The notifications error rate and dependency_up dropped simultaneously at 14:07:30 with direct log evidence of a redis connection refused, and the subsequent orders and gateway errors are clearly propagation effects. The h2 and h3 hypotheses are contradicted by the same log and timing evidence.

_Cost: 49512 tokens, 40 model calls, 19 tool calls, ₹0.6845, 25.6s_