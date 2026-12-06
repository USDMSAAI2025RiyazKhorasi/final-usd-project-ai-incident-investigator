# Preliminary investigation report: inv-sc-033-48ef

**Root cause:** dependency unavailable in **payments**. payments is failing because its external bank dependency became unavailable or is timing out, causing the 5xx surge.

**Gate:** pass  |  confidence: stated 0.92, agreement 1.00, evidence margin 5.00, calibrated 0.80

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): payments is failing because its external bank dependency became unavailable or is timing out, causing the 5xx surge.
2. resource_exhaustion in payments (h2): payments ran out of a resource it owns (e.g., memory, CPU, DB connections, or disk) and started erroring out.
3. database_performance in payments (h3): payments' own database queries became slow or failed, leading to the observed 5xx error rate increase.

## Evidence
- **e1** (logs, supports h1, usable): payments logs show 10x ERROR first 15:46:25 last 15:47:25: timeout after 50ms calling bank _[search_logs c5]_
- **e2** (logs, supports h1, usable): orders logs show 7x WARN first 15:46:35 last 15:47:25: call to payments failed with 503, retrying (attempt 2/3) _[search_logs c7]_
- **e3** (logs, supports h1, verifier: IRRELEVANT): gateway logs show no WARN+ log lines matching 'payments' _[search_logs c8]_
- **e4** (logs, contradicts h2, usable): payments logs show timeout after 50ms calling bank, not resource exhaustion like out-of-memory or CPU errors _[search_logs c5]_
- **e5** (logs, contradicts h3, usable): payments logs show timeout after 50ms calling bank, not slow or failed database queries _[search_logs c5]_
- **e6** (metrics, contradicts h2, verifier: IRRELEVANT): payments cpu normal 0.319 now 0.313 max 0.386 min 0.238 with no sustained departure from normal (c11). _[query_metrics c11]_
- **e7** (metrics, contradicts h2, verifier: INSUFFICIENT): payments memory normal 203 now 197 max 217 min 193 with no sustained departure from normal (c12). _[query_metrics c12]_
- **e8** (metrics, supports h1, usable): payments error_rate went up at 15:46:20 to 0.562 from normal 0.002, before orders and gateway, and payments depends on bank (c10). _[scan_anomalies c10]_
- **e9** (metrics, contradicts h3, verifier: SUPPORTS): payments error_rate went up at 15:46:20 to 0.562 from normal 0.002, but no db_query_p95 anomaly was reported in the top three departures (c10). _[scan_anomalies c10]_
- **e10** (changes, supports h1, usable): Commit 3ac90dc483 in payments changed config/settings.yaml to set bank_timeout_ms from 2000 to 50, which could cause the bank dependency to appear unavailable or time out more frequently. _[get_commit_diff c16]_
- **e11** (changes, supports h2, verifier: CONTRADICTS): Commit 3ac90dc483 in payments reduced bank_timeout_ms to 50ms, which could cause request pile-up and resource exhaustion in payments if the bank is slow. _[get_commit_diff c16]_
- **e12** (changes, supports h1, verifier: IRRELEVANT): The most recent payments release d-a60 on 2026-10-10 15:46:11 by m.chen is titled 'config: tune outbound timeouts for bank', directly matching a config change that could affect bank availability. _[list_deploys c15]_
- **e13** (changes, contradicts h3, verifier: IRRELEVANT): Orders had only one release d-934 on 2026-10-08 12:44:00 with a trivial settings loader refactor, and no code changes in payments or gateway in the last 72 hours that would explain a database performance issue in payments. _[list_deploys c17]_

## Summary
The evidence shows payments error rate spiked first at 15:46:20 due to bank timeouts after a config change reduced the timeout to 50ms, and orders only saw downstream retries. h2 and h3 are directly contradicted by logs showing bank timeouts rather than resource or database issues. No further evidence is needed to accept h1 as the root cause.

_Cost: 37820 tokens, 34 model calls, 17 tool calls, ₹0.5203, 15.4s_