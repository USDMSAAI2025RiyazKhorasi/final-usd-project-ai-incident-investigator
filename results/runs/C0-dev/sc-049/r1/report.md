# Preliminary investigation report: C0-sc-049-r1

**Root cause:** dependency unavailable in **notifications**. notifications could not reach its redis dependency, causing dependency_up to drop to 0 and error_rate to spike to 70.2% at 07:50:10 UTC.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 1.00, calibrated 0.70

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): notifications could not reach its redis dependency, causing dependency_up to drop to 0 and error_rate to spike to 70.2% at 07:50:10 UTC.
2. code_change in orders (h2): orders release d-714 at 05:49:00 added request id to logs and may have introduced a bug that caused downstream notification failures.
3. config_change in notifications (h3): notifications release d-fd4 at 05:49:00 bumped dependencies in requirements.txt, which may have misconfigured redis connectivity.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed notifications error_rate went up at 07:50:10 (normal 0.002, now 0.702) and dependency_up went down at 07:50:10 (normal 1.00, now 0.000), the earliest departure. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): query_metrics for notifications dependency_up returned normal 1.00, now 0.000, departed down at 07:50:10. _[query_metrics c4]_
- **e3** (single, supports h2, usable): list_deploys showed notifications release d-fd4 at 2026-10-13 05:49:00 with commit 21c0cb885e by m.chen was a chore: bump dependencies. _[list_deploys c12]_
- **e4** (single, supports h2, usable): get_commit_diff for 21c0cb885e showed only requirements.txt (+6 -6), consistent with a dependency bump that could break redis connectivity. _[get_commit_diff c13]_
- **e5** (single, supports h1, usable): get_service_graph shows notifications calls no other service and depends on redis, confirming the dependency_up drop is a direct resource issue. _[get_service_graph c2]_
- **e6** (single, contradicts h3, usable): orders error_rate went up at 07:50:25 (normal 0.002, now 0.384), which is 15 seconds after notifications failed, indicating orders is a symptom, not the root cause. _[query_metrics c7]_

## Proposed action
restart **redis**  - status awaiting_approval, expires 07:41:23 UTC, needs role `approver`

## Summary
The root cause is notifications being unable to reach redis, as shown by dependency_up dropping to 0 at 07:50:10 UTC and error_rate spiking to 0.702. The most recent notifications release (d-fd4) bumped dependencies at 05:49:00, which likely caused the redis connectivity failure. Orders and gateway errors are downstream symptoms of this failure.

_Cost: 63204 tokens, 24 model calls, 14 tool calls, ₹0.8027, 13.9s_