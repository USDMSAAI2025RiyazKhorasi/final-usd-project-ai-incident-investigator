# Preliminary investigation report: C0-sc-051-r1

**Root cause:** code change in **orders**. The orders service memory spiked to 502 MB (from a normal 173 MB) at 21:35:05 following the release d-b18 at 16:33:00 which added request id logging in app/logging.py (+14 -3 lines), and no other service or dependency shows anomalies.

**Gate:** pass  |  confidence: stated 0.55, agreement n/a, evidence margin 3.00, calibrated 0.70

## Hypotheses (ranked)
1. code_change in orders (h1): The orders service memory spiked to 502 MB (from a normal 173 MB) at 21:35:05 following the release d-b18 at 16:33:00 which added request id logging in app/logging.py (+14 -3 lines), and no other service or dependency shows anomalies.
2. resource_exhaustion in orders (h2): orders could be experiencing a memory leak or heap growth due to an unclosed data structure or object accumulation, though no specific code change is definitively identified beyond the recent logging commit.
3. dependency_unavailable in orders (h3): orders calls payments, inventory, and notifications; if one of these dependencies became slow or unresponsive, orders might accumulate in-flight requests and grow memory, but all dependency_up and error_rate metrics remain normal.

## Evidence
- **e1** (single, supports h1, usable): orders memory went up at 21:35:05 (normal 173, now 502) and latency_p95 went up at 21:37:45 (normal 0.086, now 0.182). _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): orders release d-b18 at 2026-10-13 16:33:00 (commit 186c8fd14b) is the only recent deploy for orders in the last 72 hours. _[list_deploys c2]_
- **e3** (single, supports h1, usable): Commit 186c8fd14b only changes app/logging.py (+14 -3 lines), adding request id to logs. _[get_commit_diff c3]_
- **e4** (single, contradicts h2, usable): orders db_pool_in_use is normal (3.05 now 2.65, max 3.87), ruling out database connection exhaustion. _[query_metrics c5]_
- **e5** (single, contradicts h2, usable): orders request_rate is normal (39.39 now 40.40, max 48.76), ruling out traffic surge as cause. _[query_metrics c6]_
- **e6** (single, contradicts h2, usable): orders error_rate is normal (0.014 now 0.012, max 0.017), ruling out error-induced memory growth. _[query_metrics c7]_
- **e7** (single, contradicts h2, usable): orders db_query_p95 is normal (0.019 now 0.018, max 0.024), ruling out slow database queries. _[query_metrics c11]_
- **e8** (single, contradicts h2, usable): orders dependency_up is normal (1.00), meaning postgres is up and reachable. _[query_metrics c13]_
- **e9** (single, contradicts h2, usable): notifications dependency_up is normal (1.00), meaning redis is up and reachable. _[query_metrics c15]_
- **e10** (single, contradicts h2, usable): payments dependency_up is normal (1.00), meaning bank is up and reachable. _[query_metrics c14]_
- **e11** (single, contradicts h2, usable): gateway error_rate is normal (0.004), indicating the alert is not a symptom of gateway failure. _[query_metrics c19]_

## Proposed action
rollback **orders** {'to_deploy': 'd-8c5'} - status awaiting_approval, expires 07:42:35 UTC, needs role `approver`

## Summary
The only anomaly is orders memory jumping to 502 MB at 21:35:05, with latency_p95 also rising at 21:37:45. All dependent services and their dependencies show normal metrics, and the only recent deploy for orders is a small logging change (d-b18, +14 -3 lines in app/logging.py). No other service or metric shows a sustained departure from normal, so the root cause is likely the code change in orders, though the exact mechanism (e.g., a memory leak from the new logging) is not fully confirmed by logs or other metrics.

_Cost: 88921 tokens, 27 model calls, 25 tool calls, ₹1.1415, 19.2s_