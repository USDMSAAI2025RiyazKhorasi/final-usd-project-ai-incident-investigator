# AI Incident Investigator

An evidence-validated, critic-driven multi-agent system that finds the root cause of microservice incidents, proposes a safe fix behind human approval, and verifies that the fix worked. It is also a controlled experiment built to answer one question:

> Does an evidence-validated, critic-driven multi-agent architecture improve root-cause identification accuracy and decision reliability compared with a single-agent approach in distributed microservice environments?

USD AAI-590 capstone project.

## What is in the box

| Part | What it does | Where |
|---|---|---|
| Dataset | 120 labelled incidents (10 fault types, 5 noise templates), grouped 30/30/60 splits, sealed test set | `scenarios/`, `recorder/simulate.py`, [DATASET.md](DATASET.md) |
| Live system | 5-service shop with real fault switches, Postgres, Redis, Prometheus, Alertmanager, Loki, Grafana | `target_app/`, `infra/` |
| Recorder | Records real incidents from the live stack into the same snapshot format | `recorder/record.py` |
| Tools | 8 read-only tools (alert, service map, anomaly scan, metrics, logs, releases, diffs, runbook search) with hashed provenance | `tools/` |
| Single-agent baseline | LangGraph StateGraph with a reason-act agent and report/cap paths (C0, C1) | `agent/graph_single.py` |
| Multi-agent system | LangGraph StateGraph: supervisor, specialist evidence rounds, critic loop, evidence validation, and confidence gate (C2, A1–A6) | `agent/graph_multi.py` |
| Evidence validation | Structural checks, semantic verifier, temporal precedence, contradiction ledger | `agent/validation/`, `agent/common.py` |
| Confidence gate | Stated confidence, self-consistency, evidence margin, calibrated combination | `agent/gate.py`, `eval/calibrate.py` |
| Action layer | Rule-based fix, approval with roles and expiry, re-validation before acting, verification, final report | `agent/remediation/` |
| Evaluation | Harness, scorer, freeze/seal, paired tests, bootstrap CIs, risk–coverage, per-fault tables | `eval/` |
| Interfaces | Alert webhook and approval API; Streamlit dashboard | `backend/app.py`, `ui/dashboard.py` |

## How an investigation flows

```
alert ─► LangGraph supervisor node (2–4 hypotheses) ─► specialist evidence-round node
      ─► evidence validation: structural checks → semantic verifier → cause-before-symptom check
      ─► LangGraph critic node (accept, or ask for specific evidence; must answer every contradiction) ⟲
      ─► confidence gate ─► preliminary report
      ─► rule-based fix ─► approval (role, 15-min expiry) ─► re-validate state ─► execute ─► verify ─► final report
```

The single-agent baseline uses the same model, tools, snapshots and caps, so differences come from the architecture alone.

## Quick start (no API key, about 1 minute)

```bash
git clone <this repo> && cd final-usd-project-ai-incident-investigator
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make dataset          # 120 scenarios + telemetry (about 3 seconds)
make test             # test suite
make smoke            # whole pipeline on 5 scenarios per split, offline
```

The default provider is `offline`, a deterministic rule-based stand-in for the language model. It runs every step of the pipeline without a key. **Its numbers are a pipeline check, not research results.** Every report it produces says so at the top.

Look at one investigation:

```bash
python -m agent.investigate --snapshot snapshots/test/sc-073 --config eval/configs/C2.yaml
```

## Running the real experiment

1. **Choose a model.** If `.env` does not already exist, copy `.env.example` to `.env`; then set:
   - Selected project model: `LLM_PROVIDER=deepseek`, `LLM_MODEL=deepseek/deepseek-v4.1-flash`,
     `LLM_BASE_URL=https://api.commandcode.ai/provider/v1`, `LLM_API_KEY=<your private key>`
   - Sarvam: `LLM_PROVIDER=sarvam`, `LLM_MODEL=sarvam-105b`,
     `SARVAM_BASE_URL=https://api.sarvam.ai`, `SARVAM_API_KEY=<your private key>`.
     `LLM_MODEL` selects the Sarvam model, and the Sarvam adapter uses `SARVAM_BASE_URL`
     (not `LLM_BASE_URL`) for its SDK endpoint.
     The project uses a separate INR budget via `SARVAM_LLM_MAX_COST_INR` and
     `SARVAM_LLM_BUDGET_DB`; its default is ₹10. It estimates using uncached rates of ₹10/M input
     and ₹25/M output tokens, so provider cache discounts are not assumed. The default 18% tax
     allowance (`SARVAM_LLM_TAX_RATE`) is included in local budget reservations.
   - Anthropic: `LLM_PROVIDER=anthropic`, `LLM_MODEL=<model id>`, `ANTHROPIC_API_KEY=...`
   - OpenAI-compatible (OpenAI, or a local model through Ollama, vLLM or LM Studio): `LLM_PROVIDER=openai`, `LLM_MODEL=...`, `LLM_BASE_URL=...` (for example `http://localhost:11434/v1` for Ollama), `LLM_API_KEY=...`
   - Gemini 2.5 Flash: `LLM_PROVIDER=openai`, `LLM_MODEL=gemini-2.5-flash`, `LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai`, `LLM_API_KEY=<Google AI Studio key>`
   - The template keeps `LLM_PROVIDER=offline` until you opt in. It configures a shared $5 model-cost ceiling
     using [CommandCode's published peak rates](https://commandcode.ai/docs/plans/go#models-included)
     ($0.30/M input, $1.20/M output); requests are preflighted at their maximum output-token allowance.
     The SQLite ledger persists across evaluation subprocesses at `results/model-budget.sqlite` by default;
     `LLM_BUDGET_DB` is an optional override for a separate budget. Disable provider-side auto top-ups as an
     additional billing safeguard.
   - The template's input/output rates are set to the published peak values for conservative cost estimates;
     update them if CommandCode changes its rates or the selected model.
   - The HTTP client sends `ai-incident-investigator/1.0` as its User-Agent; CommandCode's Cloudflare edge
     rejects Python's default User-Agent with error 1010. The local $5 ceiling limits project requests but
     does not add credits to the CommandCode Provider API account. A `permission_error` with
     `upgrade_required` requires Provider API credits or an eligible plan, not a code or model-ID change.
2. **Check cost first.** `make smoke` runs 5 scenarios per split. Multiply its cost per investigation by about 960 to estimate the full run.
3. **Run everything.** This takes hours with a real model:
   ```bash
   make experiment       # or step by step:
   make dev              # C0 and C2 on dev, 3 runs each
   make calibrate        # fit the gate on C2-dev only; writes agent/policy.yaml
   make freeze           # hash configs/prompts/policy; seal the test snapshots
   make test-runs        # C0 x3, C2 x3, C1 and A1–A6 on test (refused unless frozen)
   make remediate        # 15 end-to-end fixes with approval and verification
   make tamper           # the 10 approval-tampering cases
   make report           # results/report-test.md, figures, CSV
   ```
   Runs resume where they stopped. Use `--workers 4` (the default in `eval.experiment`) to run investigations in parallel.

## Human validation of the evidence verifier

The PRD calls for two independent annotators to label 150 development-set evidence items. After C2 development runs exist, prepare a deterministic, ground-truth-blind sample:

```bash
python -m eval.annotations
```

This writes `results/annotations/items.jsonl` and a separate verifier key. Start the backend and Streamlit dashboard as described below, then open **Evidence labels**. Each annotator uses a separate workspace (`Annotator A` or `Annotator B`); the page does not show the verifier's verdict or ground truth while labels are being collected. Labels are saved locally under `results/annotations/labels/`. When both sets are complete, the page reports Cohen's kappa between annotators and verifier-vs-human agreement. These values are only meaningful after real independent labels have been submitted; the project does not fabricate annotations.

Do not share one annotator's labels with the other before both have completed the sample, and keep `results/annotations/verifier-key.jsonl` away from annotators until then. This local demo UI is not an authentication system; use separate trusted annotators on a controlled machine.

To use a prepared study sample in a different directory without replacing the default annotation data, set `AII_ANNOTATIONS_DIR` before starting Streamlit. For the Sarvam C2 sample on Windows PowerShell:

```powershell
$env:AII_ANNOTATIONS_DIR = "results/annotations-sarvam"
python -m streamlit run ui/dashboard.py
```

The Evidence labels page reads and writes that directory. The default remains `results/annotations` when the variable is unset.

## Configurations

| Id | What it is | Answers |
|---|---|---|
| C0 | Single agent, all tools | Baseline |
| C0-SC | Majority vote over C0's 3 runs (computed, no extra calls) | Is the gain just extra compute? |
| C1 | C0 plus validation and gate | Do guardrails help without the agent split? |
| C2 | Full multi-agent system | System under test |
| A1–A6 | C2 without critic / semantic verifier / any validation / runbook search / gate; specialists merged | Contribution of each component |

All share one model, temperature 0, the same tools and caps (25 tool calls, 150k tokens, 300 s per investigation). Change caps in `eval/configs/*.yaml`; `eval/config.py` refuses configs that break parity. The freeze also binds the configured provider and model ID without recording credentials. Run metadata uses a workspace-relative snapshot path when possible. Cost results preserve the provider-reported currency (INR for Sarvam) rather than silently converting or dropping charges.

## The live system (optional, needs Docker)

```bash
make up               # target app, Postgres, Redis, load generator, Prometheus, Alertmanager, Loki, Grafana
make api              # backend on :8080 (Alertmanager posts alerts here)
make ui               # dashboard on :8501
```

- **Grafana:** http://localhost:3000
- **Prometheus:** http://localhost:9090
- **Alertmanager:** http://localhost:9093
- **Inject a fault by hand:** `curl -XPOST localhost:8003/admin/faults/slow_query -d '{"enabled":true}' -H 'content-type: application/json'`. Alertmanager then fires and the backend starts an investigation.
- **Record real incidents in the snapshot format:** `make record`. Run the experiment on them by passing `--snapshots snapshots-live` to `eval.run`.

The dashboard also works without Docker. Its **Investigate** page runs investigations on snapshots through the backend, with approve and reject buttons. **Investigation activity** auto-refreshes API-backed snapshot and live-alert investigations every 45 seconds, showing their status, findings, usage and recorded model cost; live records have no ground-truth labels, so this page does not claim accuracy. Its **Experiment runs** page browses batch evaluations, showing reports, evidence checks and reasoning trails. The **Results** page displays static research figures generated from saved experiment results, not a live monitoring feed.

The dashboard also includes an **Evidence labels** workspace for the blind human-labeling process and a **Results** page for reports and figures. For Windows, activate the virtual environment with `.\.venv\Scripts\Activate.ps1` and start the services in separate PowerShell windows with `python -m uvicorn backend.app:app --port 8080` and `python -m streamlit run ui/dashboard.py`.

The API persists investigation summaries, evidence, traces, proposals, and audit history. SQLite is the local default, so snapshot demos work without Docker. To use the architecture's PostgreSQL store, start the Compose stack and set `INVESTIGATOR_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/postgres` in `.env` before starting the API. Pending approvals are restored after an API restart, but still require a fresh authorized approval and state re-validation. Investigations that were still running or executing are marked `interrupted`; the investigation graph itself does not yet resume from a LangGraph checkpoint.

## Isolated live-remediation study (not yet executed)

The study stack uses the `aii-remediation-study` Compose project, loopback-only host ports, a dedicated Alertmanager/Promtail configuration, and separate `results/live-remediation` outputs and SQLite store. It does not reuse the running `infra` project or the default demo's live data. The preregistered manifest contains 15 trials (five repetitions each of CPU saturation, bad-config deploy, and buggy-code deploy). Slow-query rollback, dependency-down, pool scaling, memory-leak, and disk-full cases are excluded because their current cleanup or operational behavior is not reliable for this protocol.

Run the read-only configuration preflight and list the registered trials from the repository root:

```powershell
python -m eval.live_remediation preflight
python -m eval.live_remediation list-trials
```

`preflight` validates the manifest, verifies the dedicated host ports are available, and runs `docker compose config`; it does not start containers, inject faults, invoke a model, or execute a remediation. Only after separately authorizing live trial execution, start the isolated stack and host backend in separate terminals:

```powershell
docker compose --env-file infra/remediation-study.env --project-name aii-remediation-study -f infra/docker-compose.yml up -d --build
python -m eval.live_remediation backend
```

After at least 15 minutes of metrics warm-up, `python -m eval.live_remediation status` checks that all containers belong to the isolated project, services and observability endpoints are ready, no alerts are active, and pre-incident metric windows are available. Do not start a trial until the status check passes. Each live action still requires a distinct human approver through the existing approval workflow; the runner never auto-approves actions. Do not use the shared `infra` project for study faults.

The host backend uses the project's demo `X-User` identity and listens on `0.0.0.0:18081` so Docker Desktop can deliver alerts. Keep it on a trusted machine/network and block untrusted inbound access with the Windows firewall; this setup is not production authentication.

## Run the investigator app in Docker

The root `Dockerfile` builds the investigator API and dashboard into one non-root image. It does not include `.env`, API keys, generated snapshots, or results. The existing `infra/docker-compose.yml` continues to build the simulated target services separately.

Generate or prepare snapshots on the host first, then start the app containers:

```powershell
python -m scenarios.generator --out scenarios/generated --seed 590
python -m recorder.simulate --scenarios scenarios/generated --out snapshots
docker compose -f compose.app.yml up -d --build
```

The API is at `http://localhost:8080`, and the dashboard is at `http://localhost:8501`. Compose persists results in a named volume and mounts host snapshots read-only. The container defaults Prometheus, Alertmanager, and Loki to `host.docker.internal`; override `DOCKER_PROMETHEUS_URL`, `DOCKER_ALERTMANAGER_URL`, or `DOCKER_LOKI_URL` in `.env` if needed. This app image supports snapshot investigations but does not include Docker CLI access, so it cannot perform live Docker remediation. Run the backend on the host for live remediation; do not mount the Docker socket into the published app container.

To publish the image later, replace `<dockerhub-user>` with your Docker Hub namespace:

```powershell
docker build -t <dockerhub-user>/ai-incident-investigator:0.1.0 .
docker login
docker push <dockerhub-user>/ai-incident-investigator:0.1.0
```

For a Compose deployment from Docker Hub, set `DOCKERHUB_IMAGE=<dockerhub-user>/ai-incident-investigator:0.1.0` in `.env`, then run `docker compose -f compose.app.yml pull` and `docker compose -f compose.app.yml up -d --no-build`. Keep `.env` private and never pass it as a build argument.

## Safety rules the code enforces

- Agents only have read-only tools. Only `ApprovalService.execute` can change the system.
- An approval is valid for one exact action, by a user with the approver role, who is not the proposer, for 15 minutes.
- Just before acting, the system re-checks the release id, the replica count, whether the target exists, and whether the alert is still firing. Any change blocks execution and reopens the case.
- Idempotency keys stop double execution. Every step is written to an audit log.
- `make tamper` runs ten tampering cases; all ten must be blocked.

## Research hygiene

- Prompts may not name a fault or a scenario id (`make lint-prompts`, enforced in tests).
- Tools cannot read the answer files, and see no data later than 30 seconds after the alert.
- The test split runs only after `eval/freeze.py` has hashed configs, prompts and policy and sealed the test snapshots.
- Confidence intervals resample scenario families, not single scenarios; comparisons are paired (McNemar).

## Repository layout

```
agent/         state schema, prompts, LLM layer, both graphs, validation, gate, remediation, reports
tools/         snapshot and live backends, toolkit, runbook search
scenarios/     fault catalogue, generator, schema
recorder/      simulator (v2) and live recorder
eval/          configs, harness, scorer, calibration, freeze, remediation runs, tampering, analysis
backend/       FastAPI alert webhook and approval API
ui/            Streamlit dashboard
target_app/    the live microservices and load generator
infra/         Docker Compose, Prometheus rules, Alertmanager, Loki, Grafana
knowledge/     runbooks
tests/         focused unit and integration tests
```

## Known limitations

- The main dataset is simulated. It is realistic in structure, but cleaner than production.
- The offline provider is only for pipeline checks; publish numbers only from a real model.
- The live stack and the FastAPI/Streamlit layers were written to run under Docker and Python 3.10+. Their core logic is tested; the web servers and containers themselves need a first run on your machine.
- With 60 test scenarios, differences under about 10 points may not be distinguishable.
