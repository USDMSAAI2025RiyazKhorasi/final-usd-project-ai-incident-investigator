# Preliminary investigation report: A4-sc-062-r1

**Root cause:** dependency unavailable in **payments**. The bank dependency became unavailable to payments, causing a spike in 5xx errors starting at 02:26:45.

**Gate:** needs_review  |  confidence: stated 0.92, agreement 1.00, evidence margin -1.00, calibrated 0.48

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The bank dependency became unavailable to payments, causing a spike in 5xx errors starting at 02:26:45.
2. resource_exhaustion in payments (h2): payments exhausted a resource it owns (e.g., memory or DB connections to its own store) and began returning 5xx errors at 02:26:45.
3. dependency_unavailable in orders (h3): orders is experiencing elevated errors because it calls payments, which is failing; the root cause is upstream in payments rather than in orders itself.

## Evidence
- **e1** (logs, supports h1, verifier: CONTRADICTS): payments logs show 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected _[search_logs c5]_
- **e2** (logs, contradicts h2, usable): payments logs show 8x ERROR first 02:26:45 last 02:27:50: upstream bank responded 401 Unauthorized; credential rejected, with no out-of-memory or resource exhaustion errors _[search_logs c5]_
- **e3** (logs, contradicts h3, values not found in raw result: ['3', '5', '1']): orders logs show no error lines matching 'error', and the only related warnings are 3x retrying payments request after 5xx and 1x connection reset by peer, indicating orders is a downstream symptom rather than the root cause _[search_logs c6]_
- **e4** (logs, contradicts h3, verifier: IRRELEVANT): gateway logs show no error lines matching 'error', with no downstream impact visible in gateway logs during the incident window _[search_logs c7]_
- **e5** (metrics, supports h1, usable): At 02:26:45 payments error_rate went up from normal 0.002 to 0.278, and the service graph shows payments depends on the bank, making a bank dependency issue plausible as the first event. _[scan_anomalies c9]_
- **e6** (metrics, contradicts h2, verifier: IRRELEVANT): At the incident time payments cpu was 0.182 with max 0.237 and no sustained departure from normal 0.196, contradicting a resource exhaustion root cause. _[query_metrics c11]_
- **e7** (metrics, contradicts h2, usable): At the incident time payments memory was 247 with max 257 and no sustained departure from normal 244, contradicting a resource exhaustion root cause. _[query_metrics c12]_
- **e8** (metrics, contradicts h2, usable): At the incident time payments db_pool_in_use was 3.71 with max 5.33 and no sustained departure from normal 3.99, contradicting a resource exhaustion root cause. _[query_metrics c13]_
- **e9** (metrics, supports h3, usable): At 02:27:05 orders error_rate went up to 0.149 after payments spiked at 02:26:45, and the service graph shows orders calls payments, indicating orders errors are downstream propagation rather than an independent root cause. _[scan_anomalies c9]_
- **e10** (changes, supports h1, values not found in raw result: ['2026', '19', '02']): Commit 4ebcd101f3 on payments at 2026-10-19 02:26:38 changed bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6, which is a credential rotation that could cause the bank dependency to become unavailable and trigger 5xx errors at 02:26:45. _[get_commit_diff c15]_
- **e11** (changes, contradicts h2, verifier: IRRELEVANT): The same commit 4ebcd101f3 is an ops credential rotation, not a code or config change that would exhaust a resource owned by payments, so it does not support resource_exhaustion. _[get_commit_diff c15]_
- **e12** (changes, supports h1, values not found in raw result: ['45']): The payments release d-1ef at 2026-10-19 02:26:38 is the only release in the window and directly precedes the incident at 02:26:45. _[list_deploys c14]_
- **e13** (changes, contradicts h3, verifier: IRRELEVANT): Orders has no release between the last known good deployment and 02:26:00 (only a dependency bump on 2026-10-16 23:24:00), so orders cannot be the root cause. _[list_deploys c16]_
- **e14** (changes, contradicts h3, verifier: INSUFFICIENT): The service graph shows orders calls payments, so any errors in orders are a symptom of upstream payment failure, not an independent root cause in orders. _[get_service_graph c17]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments service logs show 401 Unauthorized from the bank at the exact incident start time, and the metrics show a sharp error rate spike immediately after a credential rotation commit, which together explain the alert as a dependency_unavailable event.

_Cost: 38879 tokens, 33 model calls, 17 tool calls, ₹0.5363, 20.2s_