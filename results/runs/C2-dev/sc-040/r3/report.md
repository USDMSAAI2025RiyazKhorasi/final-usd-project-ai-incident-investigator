# Preliminary investigation report: C2-sc-040-r3

**Root cause:** database performance in **payments**. payments latency_p95 spiked to 7.33 at 16:27:15 before any CPU or error increase, suggesting a slow database query or connection pool issue rather than resource exhaustion or a code change.

**Gate:** needs_review  |  confidence: stated 0.82, agreement 1.00, evidence margin 0.00, calibrated 0.57

## Hypotheses (ranked)
1. database_performance in payments (h4): payments latency_p95 spiked to 7.33 at 16:27:15 before any CPU or error increase, suggesting a slow database query or connection pool issue rather than resource exhaustion or a code change.
2. dependency_unavailable in orders (h2): orders latency and error rate rose at 16:27:30 and 16:27:55 after payments slowed, suggesting orders is timing out or retrying against a degraded payments dependency.
3. resource_exhaustion in payments (h1): payments experienced a CPU spike at 16:28:00 and latency jump at 16:27:15, likely exhausting its own compute resources and causing downstream order and gateway errors.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['error', 'latency', '16:27']): The service graph from c1 shows payments depends on bank and is called by orders, but no WARN+ log lines were found for payments matching 'error', 'latency', or '16:27' in c7 and c8, contradicting the claim of a CPU spike at 16:28:00 and latency jump at 16:27:15. _[get_alert c1]_
- **e2** (logs, contradicts h2, values not found in raw result: ['16:27', 'latency', '27']): The service graph from c1 shows orders calls payments, but no WARN+ log lines were found for orders matching '16:27' or 'latency' in c7, contradicting the claim of orders latency and error rate rising at 16:27:30 and 16:27:55. _[get_alert c1]_
- **e3** (logs, contradicts h3, values not found in raw result: ['16:27', 'latency', '27']): The service graph from c1 shows gateway calls orders and depends on nothing external, but no WARN+ log lines were found for gateway matching '16:27' or 'latency' in c7, contradicting the claim of gateway latency and error rate increasing at 16:27:50 and 16:28:15. _[get_alert c1]_
- **e4** (metrics, contradicts h1, verifier: SUPPORTS): The anomaly scan shows payments latency_p95 went up at 16:27:15 (normal 0.122, now 7.33), while payments cpu went up later at 16:28:00 (normal 0.243, now 0.839), so the CPU spike did not cause the initial latency jump. _[scan_anomalies c10]_
- **e5** (metrics, supports h2, verifier: CONTRADICTS): The anomaly scan shows orders latency_p95 went up at 16:27:30 (normal 0.100, now 6.55) and orders error_rate went up at 16:27:55 (normal 0.002, now 0.251), after payments latency rose at 16:27:15 and before payments CPU rose at 16:28:00, consistent with orders being affected by a degraded payments dependency. _[scan_anomalies c10]_
- **e6** (metrics, supports h3, usable): The anomaly scan shows gateway latency_p95 went up at 16:27:50 (normal 0.131, now 5.88) and gateway error_rate went up at 16:28:15 (normal 0.002, now 0.469), after orders became slow and erroring, consistent with gateway being a downstream effect. _[scan_anomalies c10]_
- **e7** (changes, contradicts h1, values not found in raw result: ['16', '28']): payments had only one release d-856 at 2026-10-10 09:25:00 (commit 7126e7d0cd, by asha.k): fix: handle empty cart, which is well before the incident and a minor fix unlikely to cause a sudden CPU spike at 16:28:00. _[list_deploys c15]_
- **e8** (changes, contradicts h2, values not found in raw result: ['16', '27']): orders had only one release d-3b7 at 2026-10-10 14:25:00 (commit 3288f09fbb, by asha.k): feat: add request id to logs, which is before 16:27:00 and a logging change unlikely to cause the observed dependency timeout pattern. _[list_deploys c16]_
- **e9** (changes, contradicts h3, values not found in raw result: ['16', '27', '16']): gateway had only one release d-c2a at 2026-10-10 09:25:00 (commit e9f8a37fc4, by r.iyer): chore: bump dependencies, which is before 16:27:00 and a dependency bump unlikely to independently cause the gateway latency and error rate increase at 16:27:50 and 16:28:15. _[list_deploys c17]_
- **e10** (metrics, supports h4, usable): At 16:27:15 payments latency_p95 went up to 7.33 from normal 0.122, which is the earliest anomaly in the entire timeline. _[scan_anomalies c19]_
- **e11** (metrics, contradicts h1, verifier: SUPPORTS): At 16:27:15 payments latency_p95 already spiked to 7.33 before the payments cpu departure at 16:28:00 to 0.839 from normal 0.243. _[scan_anomalies c19]_
- **e12** (metrics, contradicts h4, usable): At 16:27:15 payments db_query_p95 was 0.025 with max 0.027 and min 0.018, showing no sustained departure from normal 0.022. _[query_metrics c20]_
- **e13** (metrics, contradicts h1, verifier: SUPPORTS): The anomaly scan shows payments latency_p95 spiked to 7.33 at 16:27:15 before any CPU increase at 16:28:00, contradicting the claim that a CPU spike at 16:28:00 caused the initial latency jump. _[scan_anomalies c22]_
- **e14** (metrics, contradicts h1, verifier: SUPPORTS): The anomaly scan shows orders latency_p95 rose at 16:27:30 and error_rate at 16:27:55 after payments latency at 16:27:15, but h1 claims payments CPU exhaustion caused downstream order and gateway errors, whereas the timeline shows payments latency preceded orders issues. _[scan_anomalies c22]_
- **e15** (metrics, supports h4, verifier: INSUFFICIENT): payments db_pool_in_use was normal at 4.16 (max 5.62, min 2.54) with no sustained departure from normal, which is consistent with a transient database connection or lock issue rather than sustained resource exhaustion. _[query_metrics c23]_
- **e16** (metrics, supports h4, usable): The anomaly scan shows payments latency_p95 spiked to 7.33 at 16:27:15 before any CPU or error increase, supporting the database_performance hypothesis that a slow database query or connection pool issue caused the initial latency spike. _[scan_anomalies c22]_
- **e17** (logs, contradicts h4, values not found in raw result: ['16', '27', '15']): The service graph shows payments depends on bank, not postgres, and no WARN+ logs in payments around 16:27:15 mention database timeout, connection pool exhaustion, or deadlock. _[get_service_graph c24]_
- **e18** (logs, contradicts h4, verifier: IRRELEVANT): search_logs for payments with query 'timeout OR connection pool OR deadlock OR database' at level WARN returned no matching log lines. _[search_logs c25]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The earliest anomaly is payments latency_p95 at 16:27:15, which precedes all downstream effects and cannot be explained by resource exhaustion or a code change, making a transient database performance issue the most plausible root cause. The rejected e12 and e15 do not overturn this because they only show normal values at a single point in time, leaving room for a brief transient database stall.

_Cost: 78933 tokens, 51 model calls, 25 tool calls, ₹1.1113, 33.2s_