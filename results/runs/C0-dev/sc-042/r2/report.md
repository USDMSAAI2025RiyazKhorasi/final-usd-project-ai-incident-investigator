# Preliminary investigation report: C0-sc-042-r2

**Root cause:** dependency unavailable in **payments**. The bank external API dependency of payments became slow starting at 06:15:15 UTC, causing payments latency_p95 to spike to 4.66s and triggering downstream timeouts in orders and gateway.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 6.00, calibrated 0.83

## Hypotheses (ranked)
1. dependency_unavailable in payments (h1): The bank external API dependency of payments became slow starting at 06:15:15 UTC, causing payments latency_p95 to spike to 4.66s and triggering downstream timeouts in orders and gateway.
2. dependency_unavailable in orders (h2): Orders could be the root cause if its own database or internal processing became slow, but no db_query_p95 or resource anomalies were observed in orders.
3. code_change in gateway (h3): The gateway release at 04:13:00 added request id to logs, but this is unlikely to cause a 5xx error rate spike and no other gateway metrics were anomalous before 06:15:15.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments latency_p95 departed from normal (0.136 to 4.66) at 06:15:15, the earliest anomaly before gateway and orders. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): get_service_graph shows payments depends on bank and is called by orders, which is called by gateway, establishing the call path. _[get_service_graph c3]_
- **e3** (single, supports h1, usable): query_metrics for payments dependency_up showed normal 1.00 with no sustained departure, indicating the bank API is reachable but likely slow. _[query_metrics c4]_
- **e4** (single, supports h1, usable): search_logs on gateway showed 14x ERROR 'orders: upstream timeout (5s)' first seen at 06:16:20, linking gateway errors to orders timeouts. _[search_logs c9]_
- **e5** (single, supports h1, usable): search_logs on orders showed 12x ERROR 'payments: upstream timeout (5s)' first seen at 06:16:55, confirming orders times out when calling payments. _[search_logs c15]_
- **e6** (single, supports h1, usable): query_metrics for payments latency_p95 showed normal 0.136, now 4.66, departed at 06:15:15. _[query_metrics c25]_

## Summary
The earliest anomaly at 06:15:15 was payments latency_p95 spiking to 4.66s. This caused orders to time out when calling payments (first seen at 06:16:55), which in turn caused gateway to return 5xx errors due to upstream timeouts (first seen at 06:16:20). No recent code or config changes were found, and payments' own database and resource metrics remained normal, pointing to the bank external API as the likely slow dependency.

_Cost: 91787 tokens, 27 model calls, 25 tool calls, ₹1.1652, 14.9s_