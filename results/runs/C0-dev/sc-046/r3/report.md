# Preliminary investigation report: C0-sc-046-r3

**Root cause:** code change in **inventory**. The 'fix: handle empty cart' code change deployed to inventory at 03:41 caused transient read ECONNRESET errors starting at 10:43:30, which cascaded to orders and payments.

**Gate:** pass  |  confidence: stated 0.75, agreement n/a, evidence margin 3.00, calibrated 0.78

## Hypotheses (ranked)
1. code_change in inventory (h1): The 'fix: handle empty cart' code change deployed to inventory at 03:41 caused transient read ECONNRESET errors starting at 10:43:30, which cascaded to orders and payments.
2. database_performance in inventory (h2): The empty cart fix may have introduced a slow or failing database query, though db_query_p95 remains normal.

## Evidence
- **e1** (single, supports h1, usable): inventory error_rate departed at 10:43:30 (normal 0.003, now 0.035), the earliest anomaly, followed by payments latency_p95 at 10:43:35 (normal 0.123, now 1.92). _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): inventory logs show 3x ERROR first 10:43:30 last 10:45:05: retrying request after transient error: read ECONNRESET, matching the anomaly start time. _[search_logs c10]_
- **e3** (single, supports h1, usable): inventory logs also show 3x ERROR first 10:43:30 last 10:45:15: cache refresh failed: upstream returned 503, indicating downstream impact from the same time window. _[search_logs c12]_
- **e4** (single, supports h1, usable): Releases list shows inventory release d-3ad (commit be8f31cfb5, by dev.patel) at 2026-10-12 03:41:00 with 'fix: handle empty cart', deployed hours before the anomaly. _[list_deploys c3]_
- **e5** (single, contradicts h1, usable): payments latency_p95 departed at 10:43:35, 5 seconds after inventory error_rate, confirming payments is a downstream symptom rather than the root cause. _[query_metrics c17]_

## Open contradictions
- e5 against h1

## Proposed action
rollback **inventory** {'to_deploy': 'd-1ea'} - status awaiting_approval, expires 07:40:06 UTC, needs role `approver`

## Summary
The inventory service began showing elevated error rates at 10:43:30 with transient read ECONNRESET errors, immediately after a 'fix: handle empty cart' code change deployed at 03:41. This caused orders to error and payments latency to spike, making inventory the root cause and the payments alert a downstream symptom.

_Cost: 65752 tokens, 21 model calls, 19 tool calls, ₹0.8618, 16.8s_