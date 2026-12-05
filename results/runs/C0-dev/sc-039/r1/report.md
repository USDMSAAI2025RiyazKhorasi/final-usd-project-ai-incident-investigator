# Preliminary investigation report: C0-sc-039-r1

**Root cause:** resource exhaustion in **payments**. payments experienced a severe latency spike and CPU saturation starting at 09:23:15, with its request queue depth exceeding the limit of 200 at 09:23:40, causing downstream timeouts in orders and the gateway alert.

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 3.00, calibrated 0.81

## Hypotheses (ranked)
1. resource_exhaustion in payments (h1): payments experienced a severe latency spike and CPU saturation starting at 09:23:15, with its request queue depth exceeding the limit of 200 at 09:23:40, causing downstream timeouts in orders and the gateway alert.
2. code_change in orders (h2): the orders release at 08:22:00 (refactor: tidy settings loader) may have introduced a regression that increased load on payments, though the earliest anomaly is in payments itself.
3. dependency_unavailable in gateway (h3): gateway shows elevated error_rate and latency starting at 09:23:40, but this is a downstream symptom of payments and orders degradation, not the root cause.

## Evidence
- **e1** (single, supports h1, usable): scan_anomalies showed payments latency_p95 departed from normal (up to 7.35) at 09:23:15, the earliest departure before orders at 09:23:35 and gateway at 09:23:40. _[scan_anomalies c2]_
- **e2** (single, supports h1, usable): query_metrics showed payments cpu departed from normal (up to 0.779) at 09:23:40, indicating resource saturation. _[query_metrics c7]_
- **e3** (single, supports h1, usable): search_logs for payments found a WARN at 09:23:40 stating 'request queue depth 203 exceeds limit 200', confirming queue backup due to overload. _[search_logs c10]_
- **e4** (single, supports h2, usable): search_logs for orders found ERROR lines from 09:23:55 stating 'payments: upstream timeout (5s)', showing orders is a downstream victim of payments slowness. _[search_logs c15]_
- **e5** (single, supports h1, usable): get_alert confirmed the gateway HighErrorRate alert fired at 09:25:39 UTC with 5xx ratio above 5%, which is consistent with downstream propagation from payments and orders failures. _[get_alert c1]_

## Proposed action
restart **payments**  - status awaiting_approval, expires 07:34:11 UTC, needs role `approver`

## Summary
The earliest anomaly is payments latency_p95 rising to 7.35s at 09:23:15, followed by payments CPU rising to 0.779 at 09:23:40 and a queue depth warning at 09:23:40. Orders then began timing out waiting for payments at 09:23:55, and the gateway alert fired at 09:25:39 as a downstream symptom. The root cause is resource exhaustion in the payments service.

_Cost: 63462 tokens, 20 model calls, 17 tool calls, ₹0.8258, 15.0s_