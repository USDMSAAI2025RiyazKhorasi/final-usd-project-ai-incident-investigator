# Preliminary investigation report: C0-sc-051-r2

**Root cause:** code change in **orders**. The orders service memory rose from 173MB to 502MB starting at 21:35:05 after the only recent release d-b18 (commit 186c8fd14b) which added request id to logs, and no other service or dependency shows a memory anomaly.

**Gate:** pass  |  confidence: stated 0.75, agreement n/a, evidence margin 3.00, calibrated 0.78

## Hypotheses (ranked)
1. code_change in orders (h1): The orders service memory rose from 173MB to 502MB starting at 21:35:05 after the only recent release d-b18 (commit 186c8fd14b) which added request id to logs, and no other service or dependency shows a memory anomaly.
2. resource_exhaustion in orders (h2): The orders service may have exhausted its memory due to an internal leak or load spike, though no other resource metrics (CPU, db_pool) are abnormal.
3. dependency_unavailable in orders (h3): A dependency issue could have caused orders to hold memory, but dependency_up is normal and no other service shows anomalies.

## Evidence
- **e1** (single, supports h1, usable): Alert HighMemory on orders fired at 21:38:30 UTC with memory above 85% of limit. _[get_alert c1]_
- **e2** (single, supports h1, usable): orders memory departed from normal (up) at 21:35:05 from 173 to 502 MB, and latency_p95 departed at 21:37:45 from 0.086 to 0.182 s. _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): Commit 186c8fd14b by m.chen on orders is feat: add request id to logs with app/logging.py (+14 -3), the only recent change in the last 72 hours. _[get_commit_diff c5]_
- **e4** (single, supports h1, usable): orders logs show WARN gc pause 847ms heap_used=402MB from 21:37:30 to 21:38:50 and one ERROR POST /orders 500 at 21:37:30. _[search_logs c10]_
- **e5** (single, contradicts h1, usable): orders dependency_up is normal at 1.00 with no sustained departure, ruling out a dependency outage as the primary cause. _[query_metrics c11]_
- **e6** (single, contradicts h2, usable): payments memory is normal at 209 MB with no sustained departure, ruling out payments as a source of memory pressure. _[query_metrics c12]_
- **e7** (single, contradicts h2, usable): inventory memory is normal at 166 MB with no sustained departure, ruling out inventory as a source of memory pressure. _[query_metrics c13]_
- **e8** (single, contradicts h2, usable): notifications memory is normal at 166 MB with no sustained departure, ruling out notifications as a source of memory pressure. _[query_metrics c14]_
- **e9** (single, contradicts h2, usable): gateway memory is normal at 167 MB with no sustained departure, ruling out gateway as a source of memory pressure. _[query_metrics c15]_

## Open contradictions
- e5 against h1

## Proposed action
rollback **orders** {'to_deploy': 'd-8c5'} - status awaiting_approval, expires 07:42:47 UTC, needs role `approver`

## Summary
The orders service memory increased from 173MB to 502MB starting at 21:35:05, with no other service or dependency showing memory anomalies. The only recent change to orders is the code change d-b18 (commit 186c8fd14b) at 16:33:00, which added request id to logs. Logs show gc pause warnings and a 500 error, consistent with memory pressure. No config change, dependency failure, or database performance issue is indicated.

_Cost: 43003 tokens, 20 model calls, 18 tool calls, ₹0.5517, 12.8s_