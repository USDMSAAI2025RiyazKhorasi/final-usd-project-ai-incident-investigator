# Preliminary investigation report: C0-sc-033-r3

**Root cause:** config change in **payments**. The payments service was deployed with a config change that reduced bank_timeout_ms from 2000 to 50, causing all bank calls to time out and produce 5xx errors.

**Gate:** pass  |  confidence: stated 0.98, agreement n/a, evidence margin 6.00, calibrated 0.86

## Hypotheses (ranked)
1. config_change in payments (h1): The payments service was deployed with a config change that reduced bank_timeout_ms from 2000 to 50, causing all bank calls to time out and produce 5xx errors.
2. dependency_unavailable in orders (h2): Orders could be hypothesized as failing because it calls payments, but the actual root cause is the config change in payments that made the bank effectively unavailable due to the low timeout.
3. code_change in gateway (h3): Gateway error rate increased after the incident, but this is only a downstream symptom of the payments failure, not the root cause.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate fired on payments at 15:46:56 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): payments error_rate departed from normal (0.002 to 0.562) at 15:46:20, before orders (15:46:25) and gateway (15:46:45). _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): The most recent deploy was payments release d-a60 at 2026-10-10 15:46:11 UTC by m.chen: config: tune outbound timeouts for bank. _[list_deploys c4]_
- **e4** (single, supports h1, usable): Commit 3ac90dc483 changed config/settings.yaml bank_timeout_ms from 2000 to 50. _[get_commit_diff c5]_
- **e5** (single, supports h1, usable): payments logs show 10x ERROR 'timeout after 50ms calling bank' from first 15:46:25 to last 15:47:25. _[search_logs c10]_
- **e6** (single, contradicts h2, usable): orders error_rate is 0.320 at 15:47:26, but it departed at 15:46:25 after payments already failed, so it is a downstream symptom. _[query_metrics c11]_
- **e7** (single, contradicts h3, usable): gateway error_rate is 0.172 at 15:47:26, but it departed at 15:46:45 after payments already failed, so it is a downstream symptom. _[query_metrics c12]_

## Proposed action
rollback **payments** {'to_deploy': 'd-7a4'} - status awaiting_approval, expires 07:22:14 UTC, needs role `approver`

## Summary
The root cause is a config change in the payments service at 15:46:11 UTC that reduced bank_timeout_ms from 2000 to 50. This caused all bank calls to time out after 50ms, leading to a spike in payments error_rate to 0.562 at 15:46:20. The errors propagated to orders and gateway, which are only symptoms.

_Cost: 28834 tokens, 14 model calls, 12 tool calls, ₹0.3715, 7.4s_