# Preliminary investigation report: C0-sc-057-r2

**Root cause:** resource exhaustion in **orders**. The orders service exhausted its database connection pool (db_pool_in_use pinned at 20.00), causing p95 latency to spike and errors to propagate to gateway.

**Gate:** pass  |  confidence: stated 0.92, agreement n/a, evidence margin 6.00, calibrated 0.85

## Hypotheses (ranked)
1. resource_exhaustion in orders (h1): The orders service exhausted its database connection pool (db_pool_in_use pinned at 20.00), causing p95 latency to spike and errors to propagate to gateway.
2. database_performance in orders (h2): Database queries became slow, but db_query_p95 remained normal at 0.012s, so this is unlikely.
3. dependency_unavailable in orders (h3): A transient 'connection reset by peer' occurred at 15:57:30, but dependency_up stayed at 1.00 and the pool exhaustion started later at 16:01:35.

## Evidence
- **e1** (single, supports h1, usable): orders db_pool_in_use went up at 16:01:35 (normal 4.88, now 20.00), the earliest anomaly. _[scan_anomalies c1]_
- **e2** (single, supports h1, usable): orders db_pool_in_use is now 20.00 with max 20.00, confirming pool exhaustion. _[query_metrics c4]_
- **e3** (single, supports h1, usable): orders db_query_p95 is normal at 0.012s (max 0.014), ruling out slow queries as the cause. _[query_metrics c5]_
- **e4** (single, supports h1, usable): orders logs show ERROR at 16:03:40: 'db pool timeout: all 20 connections busy, waited 30s'. _[search_logs c9]_
- **e5** (single, supports h1, usable): orders request_rate is normal at 38.90 (max 43.20), ruling out a traffic surge. _[query_metrics c13]_
- **e6** (single, supports h1, usable): orders cpu is normal at 0.298 (max 0.336), ruling out CPU as a factor. _[query_metrics c11]_
- **e7** (single, supports h1, usable): orders memory is normal at 184 MB (max 191), ruling out memory pressure. _[query_metrics c14]_
- **e8** (single, contradicts h1, usable): The most recent orders release was on 2026-10-15 07:57:00, more than 2 days before the incident, and the commit only added request id to logs. _[list_deploys c6]_

## Open contradictions
- e8 against h1

## Proposed action
scale **orders** {'replicas': 2} - status awaiting_approval, expires 07:47:08 UTC, needs role `approver`

## Summary
The root cause is resource exhaustion in the orders service: its database connection pool (db_pool_in_use) reached the maximum of 20.00 at 16:01:35, well before the latency alert at 16:03:40. Database query times remain normal, request rate is flat, and the most recent code change was a minor logging addition two days prior. The runbook indicates connections are likely being held too long or leaked. This caused errors to propagate to gateway, which then showed high latency and errors.

_Cost: 48924 tokens, 19 model calls, 16 tool calls, ₹0.6250, 10.1s_