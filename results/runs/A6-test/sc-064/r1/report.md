# Preliminary investigation report: A6-sc-064-r1

**Root cause:** config change in **payments**. The bank API token reference was rotated from v7 to v6 in a config change (commit 88e6dacc49), causing 401 Unauthorized errors from the bank and cascading failures to orders and gateway.

**Gate:** needs_review  |  confidence: stated 0.92, agreement 1.00, evidence margin 1.00, calibrated 0.70

## Hypotheses (ranked)
1. config_change in payments (h4): The bank API token reference was rotated from v7 to v6 in a config change (commit 88e6dacc49), causing 401 Unauthorized errors from the bank and cascading failures to orders and gateway.
2. dependency_unavailable in payments (h1): payments could not reach its bank dependency, causing a spike in 5xx errors that propagated to orders and gateway.
3. resource_exhaustion in payments (h2): payments ran out of a local resource (e.g., memory or database connections to its own store) and started failing before the bank dependency became unreachable.

## Evidence
- **e1** (investigator, contradicts h1, values not found in raw result: ['1.00', '401']): payments error_rate went up at 16:29:25 (c5), but payments dependency_up remained 1.00 with no sustained departure (c7), and logs show 401 Unauthorized from bank gateway due to expired token (c10), not dependency unavailability. _[scan_anomalies c5]_
- **e2** (investigator, contradicts h2, verifier: SUPPORTS): payments db_pool_in_use max was 7.03 and now 4.99 with no sustained departure from normal (c8), so there was no resource exhaustion. _[query_metrics c8]_
- **e3** (investigator, contradicts h3, verifier: SUPPORTS): payments db_query_p95 max was 0.022 and now 0.021 with no sustained departure from normal (c9), so there was no database performance degradation. _[query_metrics c9]_
- **e4** (investigator, supports h1, values not found in raw result: ['25']): A payments release occurred at 2026-10-19 16:29:17 (c11), just before the incident at 16:29:25, which is a config change that likely introduced the credential issue. _[list_deploys c11]_
- **e5** (investigator, supports h1, verifier: CONTRADICTS): Commit 88e6dacc49 changed config/secrets.ref.yaml bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6 (c12), a config change that caused the expired token error. _[get_commit_diff c12]_
- **e6** (investigator, supports h1, usable): Runbook credential-errors#14 states authentication failures with 401 Unauthorized often occur after a credential rotation release (c13), matching the observed pattern. _[search_runbooks c13]_
- **e7** (investigator, contradicts h1, values not found in raw result: ['1.00']): payments dependency_up is 1.00 with no sustained departure from normal, so the bank dependency was not unavailable. _[get_service_graph c15]_
- **e8** (investigator, contradicts h1, usable): payments dependency_up (0/1): normal 1.00, now 1.00, max 1.00, min 1.00. No sustained departure from normal. _[query_metrics c16]_
- **e9** (investigator, supports h4, usable): Commit 88e6dacc49 by dev.patel on payments changed config/secrets.ref.yaml, rotating bank_token_ref from vault://bank/token/v7 to vault://bank/token/v6. _[get_commit_diff c17]_

## Proposed action
None: confidence below the gate threshold. Needs human review.

## Summary
The config change in commit 88e6dacc49 directly caused the 401 Unauthorized errors by rolling the bank token back to v6, and the evidence for h1 is internally contradictory because the bank dependency remained available (e8) while the real failure was a credential issue.

_Cost: 53565 tokens, 28 model calls, 17 tool calls, ₹0.7536, 18.7s_