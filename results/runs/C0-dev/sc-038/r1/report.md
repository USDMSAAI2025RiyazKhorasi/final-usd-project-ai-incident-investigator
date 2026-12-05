# Preliminary investigation report: C0-sc-038-r1

**Root cause:** code change in **gateway**. The latest gateway release (d-6c8) introduced a code change in checkout.py that added discount_code handling, causing a TypeError in pricing.py and resulting in 5xx errors.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 4.00, calibrated 0.85

## Hypotheses (ranked)
1. code_change in gateway (h1): The latest gateway release (d-6c8) introduced a code change in checkout.py that added discount_code handling, causing a TypeError in pricing.py and resulting in 5xx errors.
2. code_change in orders (h2): orders could be failing due to a code change, but its error_rate is normal and it is not the source of the gateway 5xx errors.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed gateway error_rate went up at 02:51:05 to 0.153 (normal 0.002). _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): get_service_graph showed gateway calls orders and has no external dependencies, so the error originates in gateway. _[get_service_graph c2]_
- **e3** (single, supports h1, usable): search_logs for gateway ERROR found 10x 'Traceback ... TypeError: unsupported operand type(s)' in app/pricing.py line 41 starting at 02:51:15. _[search_logs c7]_
- **e4** (single, supports h1, usable): list_deploys showed gateway release d-6c8 at 2026-10-12 02:50:55 (commit 7dba2b2dd9) by r.iyer, just before the error spike. _[list_deploys c8]_
- **e5** (single, supports h1, usable): get_commit_diff for 7dba2b2dd9 showed a change in app/handlers/checkout.py adding 'code = request.json['discount_code']', which likely caused the TypeError in pricing.py. _[get_commit_diff c9]_
- **e6** (single, contradicts h1, usable): query_metrics for gateway error_rate showed 0.153, but request_rate and latency_p95 were near normal, indicating the issue is not resource exhaustion or downstream slowness. _[query_metrics c3]_

## Open contradictions
- e6 against h1

## Proposed action
rollback **gateway** {'to_deploy': 'd-bd5'} - status awaiting_approval, expires 07:33:25 UTC, needs role `approver`

## Summary
The gateway 5xx error rate spiked to 0.153 at 02:51:05, immediately after the 02:50:55 release d-6c8 (commit 7dba2b2dd9). Error logs show a TypeError in app/pricing.py line 41 caused by the new discount_code handling in checkout.py. This is a code_change in gateway.

_Cost: 23856 tokens, 13 model calls, 10 tool calls, ₹0.3158, 6.9s_