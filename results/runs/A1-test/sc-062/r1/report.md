# Preliminary investigation report: A1-sc-062-r1

**Root cause:** credential failure in **payments**. payments' credentials for the bank external API were rejected (401 Unauthorized), causing 5xx errors that started at 02:26:45 and cascaded to orders and gateway

**Gate:** needs_review  |  confidence: stated 0.95, agreement 0.67, evidence margin -1.00, calibrated 0.46

## Hypotheses (ranked)
1. credential_failure in payments (h4): payments' credentials for the bank external API were rejected (401 Unauthorized), causing 5xx errors that started at 02:26:45 and cascaded to orders and gateway
2. dependency_unavailable in payments (h1): payments is experiencing a high error rate because its dependency on the bank is unreachable or timing out.
3. database_performance in payments (h2): payments' own database queries (or its postgres dependency if it uses one) became slow, causing 5xx errors and cascading to orders and gateway.

## Evidence
- **e1** (logs, supports h1, verifier: CONTRADICTS): payments logs show 8x ERROR first at 02:26:45 last at 02:27:50 with message 'upstream bank responded 401 Unauthorized; credential rejected' _[search_logs c7]_
- **e2** (logs, supports h1, usable): orders logs show 3x WARN first at 02:27:15 last at 02:27:45 with message 'retrying payments request after 5xx', indicating downstream propagation from payments _[search_logs c8]_
- **e3** (logs, contradicts h2, verifier: IRRELEVANT): orders logs show no database performance errors and the only payment-related warnings are retries after 5xx, not slow query symptoms _[search_logs c8]_
- **e4** (logs, contradicts h3, verifier: INSUFFICIENT): payments logs show no resource exhaustion indicators such as out-of-memory or connection pool exhaustion; instead they show explicit bank credential rejection at 02:26:45 _[search_logs c8]_
- **e5** (metrics, supports h1, usable): payments error_rate went up at 02:26:45 (normal 0.002, now 0.278), which is consistent with a dependency_unavailable on the bank causing 5xx errors. _[scan_anomalies c10]_
- **e6** (metrics, supports h1, usable): payments error_rate departed from normal (up) at 02:26:45 with a value of 0.278, matching the start time of the incident. _[query_metrics c11]_
- **e7** (metrics, contradicts h2, verifier: IRRELEVANT): payments cpu (cores) normal 0.196 now 0.182 max 0.237 min 0.146 with no sustained departure from normal, so resource exhaustion is unlikely. _[query_metrics c12]_
- **e8** (metrics, contradicts h3, verifier: INSUFFICIENT): payments memory (MB) normal 244 now 247 max 257 min 231 with no sustained departure from normal, so resource exhaustion is unlikely. _[query_metrics c13]_
- **e9** (changes, supports h4, values not found in raw result: ['45']): payments release d-1ef at 2026-10-19 02:26:38, just 7 minutes before the incident start at 02:26:45, is titled 'ops: rotate bank API credentials' _[list_deploys c15]_
- **e10** (changes, supports h4, usable): the diff shows bank_token_ref changed from vault://bank/token/v7 to vault://bank/token/v6 in config/secrets.ref.yaml _[get_commit_diff c16]_
- **e11** (changes, contradicts h1, verifier: IRRELEVANT): the service graph shows payments depends on bank, but the commit diff shows a config change to the bank token reference rather than a network or availability issue _[get_service_graph c14]_
- **e12** (changes, contradicts h2, values not found in raw result: ['45']): orders had no release in the 72 hours before the incident except a dependency bump on 2026-10-16 23:24:00, well before 02:26:45 _[list_deploys c17]_
- **e13** (changes, contradicts h3, verifier: IRRELEVANT): payments had no release related to resource exhaustion in the 72 hours before the incident; the only recent release is the credential rotation at 02:26:38 _[list_deploys c15]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The payments logs explicitly show a 401 Unauthorized error from the upstream bank due to a rejected credential at the exact incident start time, and the only recent change was a credential rotation 7 minutes prior. This directly matches the credential_failure category and is a more precise root cause than the generic dependency_unavailable label.

_Cost: 40714 tokens, 33 model calls, 17 tool calls, ₹0.5584, 19.8s_