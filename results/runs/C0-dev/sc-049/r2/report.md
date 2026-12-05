# Preliminary investigation report: C0-sc-049-r2

**Root cause:** dependency unavailable in **notifications**. The notifications service cannot connect to its redis dependency, which started at 07:50:10 UTC and caused a 5xx error rate spike.

**Gate:** pass  |  confidence: stated 0.95, agreement n/a, evidence margin 3.00, calibrated 0.84

## Hypotheses (ranked)
1. dependency_unavailable in notifications (h1): The notifications service cannot connect to its redis dependency, which started at 07:50:10 UTC and caused a 5xx error rate spike.
2. dependency_unavailable in orders (h2): Orders error rate rose at 07:50:25 after notifications failed, but this is a downstream effect of the notifications failure.

## Evidence
- **e1** (single, supports h1, usable): Alert HighErrorRate on notifications fired at 07:50:40 UTC with 5xx ratio above 5% for 30s. _[get_alert c1]_
- **e2** (single, supports h1, usable): Service graph shows notifications depends on redis and is called by orders. _[get_service_graph c2]_
- **e3** (single, supports h1, usable): notifications error_rate went up at 07:50:10 and dependency_up went down to 0.000 at 07:50:10, before orders error_rate rose at 07:50:25. _[scan_anomalies c3]_
- **e4** (single, supports h1, usable): notifications logs show 11x ERROR from 07:50:10 to 07:51:05: 'redis error: Error 111 connecting to redis:6379. Connection refused.' _[search_logs c6]_
- **e5** (single, contradicts h1, usable): notifications last deploy was at 05:49:00, a dependency bump well before the incident, ruling out a recent code or config change. _[list_deploys c8]_

## Open contradictions
- e5 against h1

## Proposed action
restart **redis**  - status awaiting_approval, expires 07:41:30 UTC, needs role `approver`

## Summary
The notifications service began failing at 07:50:10 UTC because it could not connect to its redis dependency (connection refused). This caused its error rate to spike to 0.702 and triggered the HighErrorRate alert. The orders service error rate rose later at 07:50:25 as a downstream effect, since orders calls notifications. No recent code or config change in notifications caused this.

_Cost: 18886 tokens, 11 model calls, 9 tool calls, ₹0.2530, 6.6s_