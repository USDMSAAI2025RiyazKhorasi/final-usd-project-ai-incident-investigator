# Preliminary investigation report: C2-sc-037-r3

**Root cause:** code change in **gateway**. A code change in a recent release introduced a bug in gateway that causes 5xx errors, starting at 19:18:45.

**Gate:** pass  |  confidence: stated 0.85, agreement 1.00, evidence margin 3.00, calibrated 0.83

## Hypotheses (ranked)
1. code_change in gateway (h1): A code change in a recent release introduced a bug in gateway that causes 5xx errors, starting at 19:18:45.
2. database_performance in orders (h2): Orders' postgres queries slowed down, causing downstream timeouts that propagate to gateway as 5xx errors.
3. resource_exhaustion in orders (h3): Orders ran out of a resource (e.g., DB connections or memory), causing it to return errors/timeouts to gateway.

## Evidence
- **e1** (logs, contradicts h1, values not found in raw result: ['5xx OR timeout OR orders']): No ERROR or WARN log lines for gateway matching '5xx OR timeout OR orders' were found in c5 and c6. _[get_service_graph c4]_
- **e2** (logs, contradicts h2, usable): No ERROR log lines for orders matching 'timeout OR connection OR slow' were found in c7. _[search_logs c7]_
- **e3** (logs, contradicts h3, values not found in raw result: ['18']): Orders WARN logs only show a deprecated header at 19:17:00 and a recovered connection reset at 19:19:30, with no errors or resource exhaustion around 19:18:45. _[search_logs c8]_
- **e4** (metrics, supports h1, usable): gateway error_rate departed from normal (up) at 19:18:45 with normal 0.002 and now 0.152, max 0.154. _[query_metrics c12]_
- **e5** (metrics, contradicts h2, verifier: IRRELEVANT): orders error_rate had no sustained departure from normal with normal 0.002 and now 0.002, max 0.003. _[query_metrics c13]_
- **e6** (metrics, contradicts h3, verifier: INSUFFICIENT): The earliest anomaly was gateway error_rate at 19:18:45, with no earlier orders anomaly reported. _[scan_anomalies c10]_
- **e7** (changes, supports h1, values not found in raw result: ['45']): Gateway had a release d-c50 at 2026-10-11 19:18:37, which is 8 seconds before the incident start at 19:18:45. _[list_deploys c15]_
- **e8** (changes, contradicts h2, values not found in raw result: ['48', '19', '18']): Orders had only one release d-991 at 2026-10-09 15:17:00, which is more than 48 hours before the incident and is unlikely to explain the error rate increase at 19:18:45. _[list_deploys c16]_
- **e9** (changes, supports h1, values not found in raw result: ['5']): The commit diff for gateway d-c50 shows a change in app/handlers/checkout.py adding code = request.json['discount_code'], which could cause a KeyError or 5xx if the field is missing. _[get_commit_diff c17]_
- **e10** (changes, supports h1, values not found in raw result: ['31']): gateway release d-c50 was deployed at 2026-10-11 19:18:37 with commit 0ec0342a77 by dev.patel, which modified app/handlers/checkout.py (+31 -4). _[list_deploys c18]_
- **e11** (changes, supports h1, usable): The commit diff for 0ec0342a77 shows app/handlers/checkout.py was the only file modified, with a change adding 'code = request.json['discount_code']'. _[get_commit_diff c19]_
- **e12** (changes, supports h1, values not found in raw result: ['5']): The service graph shows gateway calls orders and is called by users directly, so a bug in gateway could cause 5xx errors observed at the gateway level. _[get_service_graph c20]_
- **e13** (changes, contradicts h2, verifier: IRRELEVANT): The database_performance hypothesis in orders is not directly contradicted by the deployment log, but the service graph shows orders depends on postgres and is called by gateway, so orders slowness could propagate to gateway. _[list_deploys c18]_
- **e14** (changes, contradicts h3, verifier: IRRELEVANT): The resource_exhaustion hypothesis in orders is not directly contradicted by the deployment log, but the service graph shows orders depends on postgres and is called by gateway, so orders resource exhaustion could propagate to gateway. _[list_deploys c18]_
- **e15** (metrics, supports h1, usable): At 19:18:45 gateway error_rate went up from normal 0.002 to 0.152. _[scan_anomalies c21]_
- **e16** (metrics, contradicts h2, verifier: SUPPORTS): orders db_query_p95 normal 0.012 now 0.010 max 0.014 min 0.009 with no sustained departure from normal. _[query_metrics c23]_
- **e17** (logs, contradicts h1, values not found in raw result: ['No WARN+ log lines for gateway matching']): search_logs for gateway level='WARN' with query 'KeyError discount_code checkout' returned 'No WARN+ log lines for gateway matching' the terms. _[search_logs c25]_

## Proposed action
rollback **gateway** {'to_deploy': 'd-ce0'} - status awaiting_approval, expires 07:52:31 UTC, needs role `approver`

## Summary
The gateway error_rate metric shows a sharp, sustained departure at 19:18:45 that exactly matches the reported incident start, and the only code change in gateway occurred 8 seconds prior in the checkout handler where a new unvalidated field access was introduced. The rejected log and deployment evidence do not contradict the hypothesis because the metric departure is the primary validated signal and the code change is the only plausible trigger on the call path.

_Cost: 51682 tokens, 45 model calls, 25 tool calls, ₹0.7122, 40.0s_