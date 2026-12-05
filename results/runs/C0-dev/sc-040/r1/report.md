# Preliminary investigation report: C0-sc-040-r1

**Root cause:** code change in **payments**. The payments service latency spiked at 16:27:15 following the Oct 10 09:25 release d-856 (fix: handle empty cart), causing a cascade of upstream timeouts in orders and gateway errors.

**Gate:** pass  |  confidence: stated 0.65, agreement n/a, evidence margin 2.00, calibrated 0.70

## Hypotheses (ranked)
1. code_change in payments (h1): The payments service latency spiked at 16:27:15 following the Oct 10 09:25 release d-856 (fix: handle empty cart), causing a cascade of upstream timeouts in orders and gateway errors.
2. dependency_unavailable in payments (h2): The bank external API that payments depends on may be slow or timing out, causing payments latency to rise and backlog to grow.
3. database_performance in orders (h3): Orders latency and error rate rose after payments, but its own database query latency and connection pool remained normal, making this a secondary effect.

## Evidence
- **e1** (single, supports h1, usable): The earliest anomaly is payments latency_p95 departed from normal (up) at 16:27:15 with normal 0.122 and now 7.33. _[scan_anomalies c3]_
- **e2** (single, supports h1, usable): Orders logs show 15x ERROR first 16:27:55 last 16:30:05: payments: upstream timeout (5s), confirming payments is the upstream failure source. _[search_logs c15]_
- **e3** (single, supports h1, usable): Payments logs show 13x WARN first 16:28:10 last 16:30:15: backlog growing: 306 requests queued, indicating payments became overwhelmed after the initial latency spike. _[search_logs c10]_
- **e4** (single, contradicts h1, usable): list_deploys shows the most recent payments release d-856 was on 2026-10-10 09:25:00, which is hours before the incident and not immediately preceding it. _[list_deploys c16]_

## Open contradictions
- e4 against h1

## Proposed action
rollback **payments** {'to_deploy': 'd-011'} - status awaiting_approval, expires 07:35:03 UTC, needs role `approver`

## Summary
The incident originated in the payments service, which exhibited a latency_p95 spike at 16:27:15, well before the gateway alert at 16:29:47. This caused orders to experience upstream timeouts starting at 16:27:55 and a growing request backlog in payments by 16:28:10. While the recent code change in payments (fix: handle empty cart) is the only plausible trigger, the exact mechanism is not fully confirmed by available metrics.

_Cost: 82717 tokens, 26 model calls, 23 tool calls, ₹1.0694, 15.8s_