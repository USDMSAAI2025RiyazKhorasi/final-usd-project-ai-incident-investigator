# Preliminary investigation report: C0-sc-031-r3

**Root cause:** config change in **payments**. A config change reduced bank_timeout_ms from 2000 to 50, causing all bank calls to time out and triggering a 5xx error spike.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 6.00, calibrated 0.86

## Hypotheses (ranked)
1. config_change in payments (h1): A config change reduced bank_timeout_ms from 2000 to 50, causing all bank calls to time out and triggering a 5xx error spike.
2. dependency_unavailable in payments (h2): The bank external API is timing out, which could be interpreted as the bank being unavailable.
3. code_change in orders (h3): Orders error_rate rose at 01:14:30, but this is downstream of payments and likely a symptom.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate fired on payments at 01:14:50 UTC with payments 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): scan_anomalies showed payments error_rate went up at 01:14:15, then gateway at 01:14:20 and orders at 01:14:30, indicating payments is the first to fail. _[scan_anomalies c2]_
- **e3** (single, supports h1, usable): get_service_graph shows payments calls no other service and depends on bank, called by orders, confirming it is upstream of the spread. _[get_service_graph c3]_
- **e4** (single, supports h1, usable): search_logs for payments showed 6x ERROR 'timeout after 50ms calling bank' first seen at 01:14:15 and 4x ERROR 'POST /charge 500 101ms' first seen at 01:14:30. _[search_logs c11]_
- **e5** (single, supports h1, usable): list_deploys for payments showed a release at 2026-10-10 01:14:05 by r.iyer with message 'config: tune outbound timeouts for bank'. _[list_deploys c12]_
- **e6** (single, supports h1, usable): get_commit_diff for sha 0c623877a8 showed config/settings.yaml changed bank_timeout_ms from 2000 to 50. _[get_commit_diff c13]_
- **e7** (single, contradicts h2, usable): gateway error_rate rose at 01:14:20 to 0.094, but this is downstream of payments and therefore a symptom, not the root cause. _[query_metrics c15]_

## Proposed action
rollback **payments** {'to_deploy': 'd-6c5'} - status awaiting_approval, expires 07:18:55 UTC, needs role `approver`

## Summary
The payments service error rate spiked at 01:14:15 due to a config change in release d-3b0 (commit 0c623877a8) that reduced bank_timeout_ms from 2000 to 50, causing all bank calls to time out. The error then propagated to gateway and orders. No resource exhaustion or database performance issues were observed.

_Cost: 36959 tokens, 16 model calls, 15 tool calls, ₹0.4831, 13.8s_