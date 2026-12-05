# Preliminary investigation report: C2-sc-034-r2

**Root cause:** dependency unavailable in **payments**. payments could not reach the bank, causing a surge in 5xx errors that then propagated to orders and gateway.

**Gate:** needs_review  |  confidence: stated 0.45, agreement 1.00, evidence margin 2.00, calibrated 0.68

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments could not reach the bank, causing a surge in 5xx errors that then propagated to orders and gateway.
2. config_change in payments (h5): The payments release d-d5c at 2026-10-10 22:09:15 reduced bank_timeout_ms from 2000 to 50, causing the bank dependency to become effectively unavailable and triggering the error spike that propagated to orders and gateway.
3. code_change in payments (h4): payments error_rate spiked at 22:09:25 with no corresponding resource exhaustion (cpu, memory, db_pool) or dependency unavailability (dependency_up=1.00), suggesting a code or configuration change in the release broke payments first, causing the downstream error propagation to orders and gateway.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['22', '09', '00']): payments logs showed no ERROR or WARN lines matching bank timeout, connection fail, or out-of-memory in the 22:09:00–22:10:47 window (c5, c6). _[get_service_graph c4]_
- **e2** (logs, contradicts h1, verifier: IRRELEVANT): gateway errors started at 22:07:00 with cache refresh 503 and metrics exporter deadline exceeded, well before the 22:09:00 window, and show no direct payment-related 5xx surge (c8). _[search_logs c8]_
- **e3** (metrics, contradicts h1, values not found in raw result: ['1.00']): At 22:09:25 payments error_rate went up to 0.211 (normal 0.001), but at 22:09:25 the c11 query shows payments dependency_up was 1.00 with no sustained departure from normal. _[scan_anomalies c10]_
- **e4** (metrics, supports h2, values not found in raw result: ['1.00', '0.271', '163']): At 22:09:25 payments error_rate went up to 0.211 (normal 0.001), which is the earliest anomaly, and c11-c13 show no resource or dependency departure in payments (dependency_up=1.00, cpu max 0.271, memory max 163), suggesting the error spike may be due to an unmeasured resource or a code/config change rather than classic resource exhaustion. _[scan_anomalies c10]_
- **e5** (metrics, contradicts h3, verifier: SUPPORTS): At 22:09:30 orders error_rate went up to 0.113 (normal 0.003), which is after the 22:09:25 payments error_rate spike, so orders was not the first to fail. _[scan_anomalies c10]_
- **e6** (changes, supports h1, values not found in raw result: ['2000', '50']): payments release d-d5c at 2026-10-10 22:09:15 by dev.patel changed bank_timeout_ms from 2000 to 50 in config/settings.yaml, which is a config change that could cause dependency_unavailable to the bank. _[list_deploys c15]_
- **e7** (changes, contradicts h2, verifier: IRRELEVANT): payments release d-d5c at 2026-10-10 22:09:15 is a config change, not a resource exhaustion event, and the commit only touches bank_timeout_ms. _[list_deploys c15]_
- **e8** (changes, contradicts h3, values not found in raw result: ['18']): orders had no release after 2026-10-08 18:07:00, so no orders config or code change could have caused the 22:09:00 error spike. _[list_deploys c15]_
- **e9** (changes, supports h4, values not found in raw result: ['2000', '50']): payments release d-d5c at 2026-10-10 22:09:15 by dev.patel is a config change in the window before 22:09:00 that reduced bank_timeout_ms from 2000 to 50, matching the description of a code or configuration change breaking payments first. _[list_deploys c15]_
- **e10** (changes, supports h1, verifier: IRRELEVANT): service graph shows payments depends on bank and is called by orders, so a bank dependency issue in payments would propagate to orders and then gateway. _[get_service_graph c14]_
- **e11** (metrics, contradicts h1, values not found in raw result: ['1.00']): The earliest anomaly was payments error_rate at 22:09:25, not a prior dependency_unavailable in payments, and payments dependency_up remained 1.00 with no sustained departure from normal (c20). _[scan_anomalies c19]_
- **e12** (metrics, contradicts h3, verifier: SUPPORTS): The earliest anomaly was payments error_rate at 22:09:25, not orders error_rate at 22:09:30, so orders could not have been the first failure. _[scan_anomalies c19]_
- **e13** (metrics, supports h4, values not found in raw result: ['1.00']): payments error_rate spiked at 22:09:25 with no corresponding resource exhaustion or dependency unavailability (dependency_up=1.00), matching the code_change hypothesis. _[scan_anomalies c19]_
- **e14** (metrics, contradicts h5, usable): payments dependency_up remained 1.00 throughout the window, so the bank was not reported as unavailable, which contradicts the claim that a reduced bank_timeout_ms caused the bank to become effectively unavailable. _[query_metrics c20]_
- **e15** (logs, supports h1, usable): The service graph shows payments depends on bank and is called by orders, confirming the call path for downstream error propagation. _[get_alert c1]_
- **e16** (logs, supports h1, usable): payments logs show 12x ERROR from 22:09:45 to 22:10:45 with pattern 'timeout after 50ms calling bank', directly indicating bank request timeouts. _[search_logs c22]_
- **e17** (logs, supports h5, values not found in raw result: ['2000']): The first bank timeout error at 22:09:45 occurs after the config change at 22:09:15 that reduced bank_timeout_ms from 2000 to 50, and no resource exhaustion patterns appear in the same window. _[search_logs c22]_
- **e18** (logs, contradicts h2, values not found in raw result: ['db_pool exhausted']): No 'db_pool exhausted' or other resource exhaustion patterns appear in the payments logs around 22:09:15 to 22:09:30. _[search_logs c22]_
- **e19** (logs, contradicts h4, verifier: SUPPORTS): The error pattern is specifically 'timeout after 50ms calling bank', not a generic code or configuration bug, and the timing aligns with the known config change at 22:09:15. _[search_logs c22]_
- **e20** (metrics, contradicts h1, values not found in raw result: ['1.00', '1.00', '1.00']): payments dependency_up = 1.00 (normal 1.00, now 1.00, max 1.00, min 1.00) with no sustained departure from normal, so the bank was reachable and not unavailable. _[get_alert c1]_
- **e21** (metrics, contradicts h5, values not found in raw result: ['1.00', '2000', '50']): payments dependency_up = 1.00 throughout the window, so the bank was not effectively unavailable due to a reduced bank_timeout_ms from 2000 to 50. _[get_service_graph c2]_
- **e22** (metrics, contradicts h1, values not found in raw result: ['0.173', '0.154', '0.173']): payments latency_p95 = 0.173 (normal 0.154, now 0.173, max 0.183, min 0.134) with no sustained departure from normal, so the bank was not too slow to cause the error spike. _[scan_anomalies c3]_
- **e23** (metrics, contradicts h2, values not found in raw result: ['22', '09', '25']): No resource metrics (cpu, memory, db_pool_in_use) were returned with sustained departure from normal in the critical window, and the error spike at 22:09:25 had no corresponding resource exhaustion. _[get_service_graph c4]_
- **e24** (metrics, supports h4, values not found in raw result: ['22', '09', '25']): payments error_rate spiked at 22:09:25 with no corresponding resource exhaustion (cpu, memory, db_pool) or dependency unavailability (dependency_up=1.00), suggesting a code or configuration change in the release broke payments first, causing downstream error propagation to orders and gateway. _[search_logs c5]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The evidence shows a clear config change to a 50ms bank timeout followed by bank timeout errors, but the bank dependency_up metric remained 1.00, creating a contradiction that must be resolved with bank latency metrics before accepting dependency_unavailable as the root cause.

_Cost: 91194 tokens, 49 model calls, 25 tool calls, ₹1.3684, 43.7s_