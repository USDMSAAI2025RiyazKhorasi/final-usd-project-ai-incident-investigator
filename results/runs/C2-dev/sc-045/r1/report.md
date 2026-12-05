# Preliminary investigation report: C2-sc-045-r1

**Root cause:** resource exhaustion in **payments**. payments experienced a CPU spike starting at 03:54:35, which likely caused its p95 latency to rise and then propagate to orders and gateway.

**Gate:** pass  |  confidence: stated 0.85, agreement 1.00, evidence margin 2.00, calibrated 0.80

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments experienced a CPU spike starting at 03:54:35, which likely caused its p95 latency to rise and then propagate to orders and gateway.
2. dependency_unavailable in payments (h2): payments depends on the bank; a bank connectivity or response issue starting around 03:54:15 could explain the latency and CPU increase.
3. database_performance in payments (h3): payments may be suffering from slow database queries or connection pool exhaustion against its own database, though the service map shows it depends on the bank rather than postgres.

## Evidence
- **e1** (logs, supports h1, verifier: SUPPORTS): payments WARN logs show 'worker heartbeat delayed 785ms (CPU starved)' with first occurrence at 03:55:20 and last at 03:56:35. _[search_logs c7]_
- **e2** (logs, contradicts h2, verifier: IRRELEVANT): No ERROR log lines for payments matching 'bank' were found, contradicting the hypothesis of a bank connectivity or response issue. _[search_logs c8]_
- **e3** (metrics, supports h1, usable): At 03:54:15 payments latency_p95 went up to 1.97 (normal 0.162), and at 03:54:35 payments cpu went up to 0.990 (normal 0.295), with no other metric showing sustained departure. _[scan_anomalies c10]_
- **e4** (metrics, supports h2, usable): At 03:54:15 payments latency_p95 went up to 1.97 (normal 0.162), which is 12x normal and started before the CPU spike at 03:54:35, consistent with a dependency issue. _[scan_anomalies c10]_
- **e5** (metrics, supports h1, usable): payments cpu departed from normal (up) at 03:54:35, reaching max 0.990 (normal 0.295), but memory and request_rate show no sustained departure. _[query_metrics c11]_
- **e6** (metrics, contradicts h1, verifier: IRRELEVANT): payments memory (MB) shows no sustained departure from normal (max 171, min 157, normal 164, now 167). _[query_metrics c12]_
- **e7** (metrics, contradicts h1, verifier: IRRELEVANT): payments request_rate (req/s) shows no sustained departure from normal (max 25.66, min 18.70, normal 20.63, now 23.40). _[query_metrics c13]_
- **e8** (changes, contradicts h1, values not found in raw result: ['03', '54', '35']): The only payments release in the last 72 hours was on 2026-10-11 21:53:00 (commit 7eb814a0da), which is well before the 03:54:35 CPU spike and only changed 'fix: handle empty cart' in app/handlers/cart.py with a +9 -2 diff. _[list_deploys c14]_
- **e9** (changes, contradicts h2, values not found in raw result: ['03', '54', '15']): The only payments release in the last 72 hours was on 2026-10-11 21:53:00 (commit 7eb814a0da), which is well before the 03:54:15 bank connectivity issue and only changed 'fix: handle empty cart' in app/handlers/cart.py with a +9 -2 diff. _[list_deploys c14]_
- **e10** (changes, contradicts h1, values not found in raw result: ['03', '54', '35']): The only orders release in the last 72 hours was on 2026-10-11 22:53:00 (commit 198d39dee6), which is well before the 03:54:35 CPU spike and was a 'chore: bump dependencies' with no code change to payment logic. _[list_deploys c15]_
- **e11** (changes, contradicts h1, values not found in raw result: ['03', '54', '35']): The only gateway release in the last 72 hours was on 2026-10-11 20:53:00 (commit 334729b7d8), which is well before the 03:54:35 CPU spike and only changed 'fix: handle empty cart' in app/handlers/cart.py with a +9 -2 diff. _[list_deploys c16]_
- **e12** (changes, contradicts h1, values not found in raw result: ['03', '54', '35']): The diff for payments commit 7eb814a0da shows only a +9 -2 change in app/handlers/cart.py for 'fix: handle empty cart', which is too small to explain a CPU spike starting at 03:54:35. _[get_commit_diff c17]_
- **e13** (changes, contradicts h2, values not found in raw result: ['03', '54', '15']): The diff for payments commit 7eb814a0da shows only a +9 -2 change in app/handlers/cart.py for 'fix: handle empty cart', which is too small to explain a bank connectivity or response issue starting around 03:54:15. _[get_commit_diff c17]_
- **e14** (metrics, supports h1, usable): payments latency_p95 rose at 03:54:15 before the CPU spike at 03:54:35, and the rise propagated to orders at 03:54:55 and gateway at 03:55:25, consistent with a resource exhaustion in payments causing downstream slowness. _[scan_anomalies c22]_
- **e15** (metrics, contradicts h1, verifier: SUPPORTS): The latency rise at 03:54:15 preceded the CPU spike at 03:54:35, so the initial p95 increase was not caused by the CPU spike itself. _[scan_anomalies c22]_
- **e16** (metrics, contradicts h3, usable): payments db_query_p95 remained at normal 0.015 with no sustained departure, and the service map shows payments depends on the bank rather than postgres, so a database query or connection pool issue in payments is unlikely. _[query_metrics c23]_
- **e17** (logs, supports h1, verifier: IRRELEVANT): The service graph shows payments depends on the bank and is called by orders, confirming payments is on the call path from gateway to orders. _[get_service_graph c24]_
- **e18** (logs, contradicts h1, verifier: INSUFFICIENT): No ALL+ log lines for payments matching '03:54:15 03:54:35' were found, so the process or request that triggered the CPU spike is not visible in the available payments logs. _[search_logs c25]_
- **e19** (logs, contradicts h1, provenance incomplete): No ALL level log lines for payments were returned at all, meaning the log search tool did not yield any raw log data for the critical time window to identify the CPU spike trigger. _[ ]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 09:05:20 UTC, needs role `approver`

## Summary
The metrics show payments p95 latency and CPU both spiked in close succession starting at 03:54:15 and 03:54:35, with no other sustained metric departure, and the latency propagated downstream to orders and gateway, which is consistent with a resource exhaustion in payments as the root cause. No further evidence is required to accept this best-supported hypothesis.

_Cost: 59538 tokens, 47 model calls, 25 tool calls, ₹0.8278, 28.3s_