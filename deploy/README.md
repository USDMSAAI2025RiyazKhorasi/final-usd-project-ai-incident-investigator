# AI Incident Investigator — AWS demo deployment

Live as of 2026-12-04. **Lightsail $24/mo** (medium_3_0), billed hourly (~$0.0357/hr).
For a 10-day demo expect **~$8.60**; deleting the instance ends billing.

## Access

| What | URL | Access |
|---|---|---|
| Dashboard | https://<STATIC_IP_DASHED>.sslip.io | open |
| API | https://api-<STATIC_IP_DASHED>.sslip.io | open |

The demo endpoints are intentionally unauthenticated so a graded audience can open
them directly. **There is no real authentication behind them**: the dashboard's
approval flow trusts an `X-User` header, so anyone with the URL can approve a
remediation (which really runs `docker restart`) and can start investigations that
spend Sarvam credit. Acceptable only for a short, supervised demo. To put the
password back, use `deploy/Caddyfile.template` instead of `deploy/Caddyfile.open.template`
and reload Caddy.

SSH: `ssh -i ~/.ssh/<keyfile> ubuntu@<STATIC_IP>`

## What runs where

- **On the host (systemd):** `aii-api` (FastAPI, :8080, Docker-capable) and `aii-ui`
  (Streamlit, :8501). The backend runs on the host — not in a container — because live
  remediation shells out to `docker compose`, which the published image cannot do.
- **In Docker:** Caddy is the only TLS front (ports 80/443). The live stack
  (`infra/docker-compose.yml` + `infra/compose.linux.yml`) runs 14 containers.
- **Exposure:** only 22/80/443 are open in the Lightsail firewall. API :8080 and
  dashboard :8501 bind to the host and are reachable only through Caddy (HTTPS + auth).

## Verify it works

```bash
# inject a fault; Prometheus alerts fire and the backend auto-starts an investigation
curl -XPOST localhost:8003/admin/faults/slow_query -d '{"enabled":true}' -H 'content-type: application/json'

# watch alerts and investigations
curl -s localhost:9093/api/v2/alerts | head
curl -s localhost:8080/investigations

# clear the fault
curl -XPOST localhost:8003/admin/faults/slow_query -d '{"enabled":false}' -H 'content-type: application/json'
```

## Services

```bash
sudo systemctl status aii-api aii-ui caddy
cd ~/repo && docker compose -f infra/docker-compose.yml -f infra/compose.linux.yml ps
sudo journalctl -u aii-api -f
```

## Manage

- **Restart the app:** `sudo systemctl restart aii-api aii-ui`
- **Rebuild after code change:** `cd ~/repo && docker build -t ai-incident-investigator:local .`
  (browser dashboard runs from the host venv, so also restart `aii-ui`)
- **Deploy an update:** `rsync -az --exclude .venv --exclude .git --exclude results/* repo/ ubuntu@<STATIC_IP>:/home/ubuntu/repo/`
- **Teardown:** `./deploy/teardown.sh` (delete all billable resources)

## Known limitations

- **Not production auth.** Basic auth is a single shared credential; the dashboard's
  approval identity (`X-User`) is a demo header, not authentication.
- **Budget cap.** `SARVAM_LLM_MAX_COST_INR=10` is a persistent shared ceiling across all
  runs (~10 investigations at ~₹1 each). Raise it in `~/repo/.env` before a long demo.
- **Concurrency.** 6 simultaneous investigations caused one Sarvam `429` rate limit.
  Demo one or two faults at a time.
- **Verification timing.** After approving a fix, `verification` may report
  `not_effective` with `baseline query returned only 0 samples` until metrics have
  warmed up (~15 min). This is expected, not a bug — the remediation itself does execute
  (confirmed via the Docker restart event).
- **No live-stack exposure.** Grafana/Prometheus/Alertmanager are not published publicly;
  reach them over an SSH tunnel: `ssh -L 3000:localhost:3000 -L 9090:localhost:9090 -i ~/.ssh/<keyfile> ubuntu@<STATIC_IP>`
- **Swap.** A 2 GB swapfile is enabled; without it, `pip install` and full-stack builds
  get OOM-killed at 4 GB RAM.
