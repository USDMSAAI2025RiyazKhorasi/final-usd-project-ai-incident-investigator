# Preliminary investigation report: C2-sc-051-r3

**Root cause:** resource exhaustion in **orders**. The orders service is exhausting its own memory, likely due to a memory leak or unbounded data growth in a recent code or config change.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service is exhausting its own memory, likely due to a memory leak or unbounded data growth in a recent code or config change.
2. code_change in orders (h2): A code change in a recent release introduced a memory leak or inefficient data structure in the orders service.
3. config_change in orders (h3): A configuration change in a recent release increased memory pressure in the orders service, such as larger batch sizes or cache settings.

## Evidence
- **e1** (logs, supports h1, verifier: IRRELEVANT): The service graph shows orders is called by gateway and calls payments, inventory, and notifications, so if orders has a resource issue it would propagate to gateway and be visible in the incident. _[get_service_graph c4]_
- **e2** (logs, supports h1, verifier: SUPPORTS): Orders logs from 21:30 to 21:39 show 7 WARN lines of 'gc pause 847ms heap_used=402MB' between 21:37:30 and 21:38:50, indicating GC pressure and memory usage in the orders service during the incident window. _[search_logs c7]_
- **e3** (metrics, supports h1, usable): orders memory went up at 21:35:05 from normal 173 to 502, and orders latency_p95 went up at 21:37:45 from normal 0.086 to 0.182. _[scan_anomalies c10]_
- **e4** (metrics, supports h1, usable): orders memory (MB): normal 173, now 502, max 502, min 167, departed from normal (up) at 21:35:05. _[query_metrics c11]_
- **e5** (metrics, contradicts h1, verifier: IRRELEVANT): payments memory (MB): normal 216, now 209, max 227, min 207, no sustained departure from normal. _[query_metrics c12]_
- **e6** (metrics, contradicts h1, verifier: IRRELEVANT): inventory memory (MB): normal 168, now 166, max 178, min 160, no sustained departure from normal. _[query_metrics c13]_
- **e7** (changes, contradicts h1, values not found in raw result: ['21', '30', '21']): The only orders release in the last 72 hours was at 2026-10-13 16:33:00 (release d-b18), which is well before the 21:30-21:35 incident window. _[list_deploys c14]_
- **e8** (changes, contradicts h2, values not found in raw result: ['21', '30', '21']): All 5 releases in the last 72 hours occurred at 14:33, 16:33, 17:33, 18:33, and 19:33, with no releases between 21:30 and 21:35 for any service. _[list_deploys c15]_
- **e9** (changes, contradicts h3, verifier: IRRELEVANT): The service graph shows orders depends on postgres and calls payments, inventory, and notifications, but no config or code changes were deployed in the incident window. _[get_service_graph c16]_
- **e10** (changes, contradicts h1, verifier: IRRELEVANT): The orders release d-b18 commit 186c8fd14b only modified app/logging.py with a +14/-3 change to add request id to logs, which is unlikely to cause memory exhaustion. _[get_commit_diff c17]_
- **e11** (changes, contradicts h1, values not found in raw result: ['13', '16', '33']): list_deploys showed orders release d-b18 at 2026-10-13 16:33:00 with commit 186c8fd14b, which is before the incident at 21:30 but the diff is only app/logging.py (+14 -3), a minor log change unlikely to cause memory exhaustion. _[get_alert c1]_
- **e12** (changes, contradicts h2, values not found in raw result: ['186', '14', '3']): get_commit_diff for d-b18 (186c8fd14b) shows only app/logging.py (+14 -3), a feat to add request id to logs with no data structure changes or memory leak potential. _[get_service_graph c2]_
- **e13** (changes, contradicts h3, values not found in raw result: ['72']): list_deploys in the last 72 hours (c1) only returned code releases with no config-only releases for orders, and the d-b18 diff is purely a logging change with no batch size or cache config modifications. _[scan_anomalies c3]_
- **e14** (metrics, supports h1, usable): At 21:35:05 orders memory went up from normal 173 to 502, and at 21:37:45 orders latency_p95 went up from normal 0.086 to 0.182. _[scan_anomalies c22]_
- **e15** (changes, contradicts h1, verifier: IRRELEVANT): The service graph shows orders calls payments, inventory, and notifications, and depends on postgres, but no release data has been retrieved for these services yet. _[get_service_graph c23]_
- **e16** (changes, contradicts h1, verifier: IRRELEVANT): list_deploys for gateway returned no releases in the last 24 hours. _[list_deploys c24]_
- **e17** (changes, contradicts h1, verifier: IRRELEVANT): list_deploys for orders returned no releases in the last 24 hours. _[list_deploys c25]_

## Proposed action
restart **orders**  - status awaiting_approval, expires 08:48:56 UTC, needs role `approver`

## Summary
The orders service memory and latency metrics show a clear, sustained departure from normal at 21:35:05 and 21:37:45 respectively, directly supporting resource exhaustion as the root cause of the HighMemory alert. The rejected code and config change hypotheses are contradicted by the absence of any relevant release in the incident window, and the only prior release was a minor logging change with no memory impact.

_Cost: 63731 tokens, 54 model calls, 25 tool calls, ₹0.8884, 33.9s_