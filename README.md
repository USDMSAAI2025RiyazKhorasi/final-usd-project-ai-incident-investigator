<div align="center">

# 🚨 AI Incident Investigator

> An evidence-validated, critic-driven multi-agent system for diagnosing microservice incidents and proposing verified remediations behind human approval.

---

**🎓 Academic Capstone Project**<br>
**University of San Diego**<br>
**MS in Applied Artificial Intelligence**<br>
**AAI-590**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![LangGraph](https://img.shields.io/badge/LangGraph-agent%20orchestration-teal.svg)](https://github.com/langchain-ai/langgraph)
[![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B.svg)](https://streamlit.io/)
[![Docker](https://img.shields.io/badge/Docker-optional-2496ED.svg)](https://www.docker.com/)

</div>

---

## 🌟 Features

### 🔎 Incident investigation

- Investigates alerts using read-only tools for metrics, logs, service maps, deployments, diffs, and runbooks.
- Coordinates specialist agents, evidence validation, and a critic loop.
- Records evidence provenance and produces an investigation report.

### ✅ Evidence and decision controls

- Checks evidence structure, relevance, timing, and contradictions.
- Uses a calibrated confidence gate before proposing an action.
- Requires role-based approval, expires approvals, revalidates system state, and verifies remediation.
- Uses idempotency keys and an audit log to guard action execution.

### 📊 Research and evaluation

- Provides a single-agent baseline (C0), guarded baseline (C1), full multi-agent system (C2), and ablations (A1–A6).
- Includes dataset generation, scoring, calibration, frozen inputs, tamper tests, and analysis tooling.
- Keeps simulated/offline checks distinct from real-provider evaluation results.

### 🖥️ Interfaces

- FastAPI backend for alert intake, investigation records, and approvals.
- Streamlit dashboard for investigations, experiment runs, and evidence annotation.
- Optional Docker Compose environment for the microservice system and observability stack.

---

## 🏗️ Architecture

![AI Incident Investigator system architecture](assets/system-architecture.png)

The C0 baseline uses the same model, tools, snapshots, and investigation caps as the multi-agent configurations. This keeps the architecture—not extra resources—as the main experimental variable.

---

## 🛠️ Technology Stack

| Area | Technologies |
|---|---|
| Agent orchestration | LangGraph, Python |
| Models | Offline stand-in, Sarvam, Anthropic, and OpenAI-compatible providers |
| Validation and state | Pydantic, PyYAML |
| API | FastAPI, Uvicorn |
| Dashboard | Streamlit |
| Data and evaluation | NumPy, pandas, matplotlib, pytest |
| Live environment | Docker Compose, Prometheus, Alertmanager, Loki, Grafana |

---

## 📊 Evaluation Status

| Workstream | Status |
|---|---|
| Dataset | 120 scenarios and telemetry snapshots generated and validated; split 30/30/60. See [DATASET.md](DATASET.md). |
| Gate 1 | Live alert-to-snapshot-to-C0 scoring demonstrated. See the [Gate 1 report](results/gate1/live-runs-20261205122844/C0-train/sc-005/r1/report.md). |
| Development and freeze | C0/C2 development runs, calibration, and frozen test inputs recorded in [freeze.json](results/freeze.json). |
| Test matrix | A 65-investigation smoke was run. The full 780-investigation matrix was not run; [the projection](results/test-matrix-projection.json) is limited and not a substitute for observed full-test results. |
| Human evidence labels | A 150-item blind sample is prepared at [items.jsonl](results/annotations/items.jsonl). Synthetic labels in [annotations-synthetic](results/annotations-synthetic/synthetic-metadata.json) are for pipeline testing only, not human-label evidence. |
| Safety and live remediation | All 10 offline approval-tampering cases passed. The 15 live remediation trials have not been executed. |

The five scenarios used for the test smoke all belong to one fault family. Do not treat projected accuracy or answer rates as representative full-test findings.

---

## 📋 Prerequisites

- Python 3.10 or later
- Git
- Docker Desktop only for the optional live microservice and remediation environments
- A provider API key only when running with a real model; offline mode needs no key

---

## 🚀 Quick Start

### 1. Clone and install

```powershell
git clone https://github.com/USDMSAAI2025RiyazKhorasi/final-usd-project-ai-incident-investigator.git
cd final-usd-project-ai-incident-investigator
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS or Linux, activate the environment with:

```bash
source .venv/bin/activate
```

### 2. Run offline checks

Offline mode is deterministic and does not require an API key. Its outputs exercise the pipeline; they are not research results.

```powershell
$env:LLM_PROVIDER = "offline"
python -m pytest -q
python -m eval.lint_prompts agent/prompts
```

### 3. Run an investigation

```powershell
python -m agent.investigate --snapshot snapshots/test/sc-073 --config eval/configs/C2.yaml
```

To regenerate the deterministic dataset and snapshots:

```powershell
python -m scenarios.generator --out scenarios/generated --seed 590
python -m recorder.simulate --scenarios scenarios/generated --out snapshots
```

---

## 🔑 Configure a Real Model

Create a local `.env` file and configure the provider and model you intend to use. Keep credentials in `.env`; never commit API keys.

| Provider type | Settings |
|---|---|
| OpenAI-compatible or DeepSeek | `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL`, `LLM_API_KEY` |
| Sarvam | `LLM_PROVIDER=sarvam`, `LLM_MODEL`, `SARVAM_BASE_URL`, `SARVAM_API_KEY` |
| Anthropic | `LLM_PROVIDER=anthropic`, `LLM_MODEL`, `ANTHROPIC_API_KEY` |
| Offline | `LLM_PROVIDER=offline`; no key required |

Budget settings are provider-specific. Review the configured limits before running experiments; real-model runs can incur charges. Do not use offline-provider results as model-performance evidence.

---

## 🧪 Run the Evaluation

Run the development experiments, calibrate the gate, and freeze the inputs:

```powershell
python -m eval.experiment --steps dev,calibrate,freeze
```

The full test matrix requires frozen inputs and invokes the configured provider:

```powershell
python -m eval.experiment --steps test
```

For approval-tampering checks and result analysis:

```powershell
python -m eval.tampering
python -m eval.analysis.results --split test
```

`python -m eval.remediate` uses the simulated snapshot environment. It is not evidence that the separate live-remediation study passed.

---

## 🖥️ Run the API and Dashboard

Start the API and dashboard in separate terminals:

```powershell
python -m uvicorn backend.app:app --port 8080
```

```powershell
python -m streamlit run ui/dashboard.py
```

The API is available at `http://localhost:8080`; the dashboard is available at `http://localhost:8501`. The API uses a demo `X-User` identity and is not production authentication.

---

## 🐳 Optional Docker Deployment

The application Compose file supports snapshot investigations; it does not provide Docker access for live remediation.

```powershell
docker compose -f compose.app.yml up -d --build
```

The live microservice environment is separate:

```powershell
docker compose -f infra/docker-compose.yml up -d --build
```

Do not use the shared `infra` project for the isolated remediation study.

---

## 🧯 Isolated Live-Remediation Study

The preregistered study contains 15 trials: five each for CPU saturation, bad-configuration deployment, and buggy-code deployment. It uses a dedicated Compose project and separate results directory.

Run the read-only preflight and list the trials:

```powershell
python -m eval.live_remediation preflight
python -m eval.live_remediation list-trials
```

Only after explicit authorization, start the isolated stack and backend in separate terminals:

```powershell
docker compose --env-file infra/remediation-study.env --project-name aii-remediation-study -f infra/docker-compose.yml up -d --build
python -m eval.live_remediation backend
```

Allow at least 15 minutes for metrics warm-up, then run `python -m eval.live_remediation status`. Do not start trials unless the status check passes. Each remediation requires a genuine human approver distinct from the proposer; automated or fabricated approvals are not allowed. The backend listens on `0.0.0.0:18081` for Docker alert delivery, so use a trusted machine and block untrusted inbound access with the Windows Firewall.

---

## 🗂️ Project Structure

```text
agent/       Agent graphs, prompts, validation, confidence gate, remediation
backend/     FastAPI alert, investigation, and approval endpoints
eval/        Configurations, dataset evaluation, calibration, freeze, tests, analysis
infra/       Docker Compose and observability configuration
knowledge/   Runbooks
recorder/    Dataset simulator and live incident recorder
scenarios/   Fault catalogue, schemas, and scenario generator
snapshots/   Recorded telemetry snapshots
target_app/  Microservices and load generator
tests/       Unit and integration tests
tools/       Read-only investigation tools and data backends
ui/          Streamlit dashboard
results/     Evaluation outputs and research artifacts
```

---

## 🔐 Safety and Research Integrity

- Agents use read-only investigation tools. Actions are limited to the approval workflow.
- Approval is bound to an exact proposal, authorized role, expiry, and current system state.
- The proposer cannot approve their own action; execution is revalidated and audited.
- Keep verifier labels separate from the blind annotation sample until human labeling is complete.
- Synthetic labels are explicitly marked and must not be reported as human annotations.
- The demo identity and dashboard are not suitable for deployment on an untrusted network.

---

## ⚠️ Known Limitations

- The dataset is simulated; it does not replace production incident data.
- The full 780-investigation test matrix has not been run. The current projection is based on a narrow smoke sample.
- Independent human evidence labels and agreement results are still pending.
- The 15 live remediation trials have not been executed.
- The offline provider is for pipeline checks only.

---

## 🔭 Future Enhancements

1. **Complete empirical validation** — Run the full test matrix, collect genuine labels from two independent annotators, and complete the authorized live-remediation trials.
2. **Evolve the agentic workflow** — Extend the current supervisor, specialists, and critic with bounded adaptive planning, while keeping tool, time, and cost limits.
3. **Add enterprise integrations** — Start with a read-only Splunk or Datadog connector, then consider Elasticsearch, Confluence runbooks, and ServiceNow ticket workflows with approval gates.
4. **Add specialist decision agents** — Evaluate risk assessment, change impact analysis, and incident prioritization agents individually against the existing baselines.
5. **Add LangSmith observability** — Trace agent steps, tool calls, latency, cost, and evaluation results with sensitive data redaction and configurable retention.
6. **Expand real-time ingestion** — Correlate and deduplicate events from multiple monitoring systems into a shared incident timeline.
7. **Broaden model compatibility** — Add conformance tests for structured outputs, tool calls, latency, and cost across hosted and local models such as Gemini, Ollama, and vLLM.
8. **Improve production readiness** — Add OIDC/SSO, production-grade RBAC, managed secret storage, tenant isolation, and configurable audit retention.
9. **Strengthen remediation controls** — Explore canary actions, automatic rollback triggers, and longer verification windows while retaining genuine human approval.

---

## 📚 Research & Documentation

**Research question:** Does an evidence-validated, critic-driven multi-agent architecture improve root-cause identification accuracy and decision reliability compared with a single-agent approach?

- [Dataset design, splits, and validation](DATASET.md)
- [Evaluation configurations](eval/configs/)
- [Frozen evaluation inputs and hashes](results/freeze.json)
- [Limited test-matrix projection](results/test-matrix-projection.json) — based on a narrow smoke sample; not a substitute for full-test results
- [Live-remediation trial manifest](eval/live_remediation_manifest.yaml)
- [Blind evidence-label sample](results/annotations/items.jsonl)

Synthetic annotation data is kept separate and is for pipeline testing only. It must not be presented as human-label study evidence.

---

## 📞 Contact & Collaboration

### Project Team

| Team member | Role | Contact |
|---|---|---|
| **Sourangshu Pal** | Senior Visual Computing Engineer | [Email](mailto:spal@sandiego.edu) · LinkedIn: `sourangshu.pal` · [GitHub](https://github.com/sourangshupal) |
| **Riyaz Khorasi** | Senior Data Scientist – Gen AI | [Email](mailto:rkhorasi@sandiego.edu) · LinkedIn: `riyazkhorasi` · [GitHub](https://github.com/Riyazmk1995) |
| **Tanvi Singh** | Software Engineer | [Email](mailto:tanvisingh@sandiego.edu) · LinkedIn: `tanvisingh` · [GitHub](https://github.com/tanvisingh-11) |

### Academic Institution

🎓 **University of San Diego** · MS in Applied Artificial Intelligence · AAI-590 Capstone Project

<div align="center">

### 💖 Built with Passion

**Sourangshu Pal · Riyaz Khorasi · Tanvi Singh**

**University of San Diego | MS in Applied Artificial Intelligence**

*Evidence-driven incident response through responsible AI.*

</div>

---

## ⚠️ Disclaimer

This project is for educational and research purposes. It is not a production incident-response service.

- Dataset and offline-provider results are simulated and do not establish production performance.
- The test smoke and projection do not replace the full evaluation matrix.
- Live remediation must run only in the isolated, authorized study environment and requires genuine human approval.
- Do not use the demo identity or expose the dashboard/API to untrusted networks.
- Keep provider credentials private and never commit them to the repository.
