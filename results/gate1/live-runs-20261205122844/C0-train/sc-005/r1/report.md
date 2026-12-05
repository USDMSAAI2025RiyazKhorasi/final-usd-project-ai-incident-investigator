# Preliminary investigation report: C0-sc-005-r1

**Root cause:** code change in **gateway**. code change in gateway

**Gate:** pass  |  confidence: stated 0.85, agreement n/a, evidence margin 2.00, calibrated 0.78

## Hypotheses (ranked)
1. code_change in gateway (h1): code change in gateway
2. code_change in orders (h2): next earliest anomaly
3. code_change in payments (h3): next earliest anomaly

## Evidence
- **e1** (single, supports h1, usable): gateway logged "Traceback (most recent call last): ~~~~~~~^^^^^^^^^^^^^^^^^ KeyError: 'discount_code'" 633 times from 07:00:01 _[search_logs c4]_
- **e2** (single, supports h1, usable): release d-c6b on gateway at 06:59:59: feat: apply discount codes at checkout _[list_deploys c5]_

## Summary
gateway departed from normal first on the alert's call path; signals point to code change.

_Cost: 7264 tokens, 7 model calls, 6 tool calls, US$0.0025, 0.1s_