# AEGIS v2.0 — AI Incident Response & Intelligence Platform

https://brianpaulotzky.github.io/AEGIS-AI-Incident-Response-Platform/

**Deployment preview, not production-ready.** Synthetic portfolio project spanning ML, investigations, MLOps, graph intelligence and human-reviewed AI. 49 local application tests passed. See [architecture and portfolio case study](docs/architecture_v2.md), [local benchmark](docs/load_results.json), and [Kubernetes guide](deploy/k8s/README.md).

## Quick start (Python 3.12 recommended)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export AEGIS_SECRET=$(python -c 'import secrets; print(secrets.token_hex(32))')
python bootstrap.py
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```
Retain the secret securely and reuse it. Open http://127.0.0.1:8000. For a fresh install only, bootstrap creates an administrator. Run `OMP_NUM_THREADS=1 python -m pytest -q` for tests and `python load_test.py` for the local read benchmark.

## v2.0 additions
Authenticated Prometheus metrics, Grafana Compose configuration, single-replica Kubernetes template, AWS ECR/S3 Terraform starter, offline SQLite backup utility, CI build and dependency audit configuration. No cloud resources have been provisioned. Existing live model unchanged. Earlier release notes follow and may describe historical behavior.

---

# AEGIS | AI Incident Response & Intelligence

A local synthetic-data portfolio prototype combining AI safety detection, incident orchestration, workforce forecasting and causal experimentation.

## Quick start
Python 3.11 or 3.12 recommended.
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000 for the read-only browser dashboard and /docs for interactive incident operations. In another terminal, `streamlit run dashboard.py` starts the optional richer interface. Docker alternative: `docker compose up --build` (not verified here).

## Research results
| Experiment | Synthetic result |
|---|---|
| Feature-engineered gradient boosting | AP 0.5948, 47 features |
| Matched baseline logistic | AP 0.4647 |
| Incident replay | 28,800 events, 2,783 cases |
| Forecasting | Negative binomial MAE 71.70 vs seasonal naive 95.95 |
| Randomized intervention | 20,000 participants, adjusted effect -2.28 percentage points |

Results are archived experiments, not production outcomes. Cross-phase datasets differ. AP is average precision. The 0.70 target was not reached. Threshold cost estimates are hypothetical and reuse test data.

## Architecture and repository
Browser dashboard / optional Streamlit → FastAPI → incident engine → SQLite. Research CSVs feed separate read-only endpoints. The API accepts supplied scores and complete raw telemetry windows; supervised and independent anomaly routing are implemented.
- `api.py`, `engine.py`: incident service and persistence
- `web.html`, `dashboard.py`: browser and optional Streamlit interfaces
- `data/`: synthetic seed database and benchmark outputs
- `research/`: historical scripts and notes organized by phase; some require original archived datasets or models from the Phase 6 master package. Not all scripts are standalone.
- `docs/`: QA evidence
- `.github/workflows/ci.yml`: proposed CI checks, not run on GitHub

## Verification and limitations
Run `pytest -q`. Local release suite passed 20 tests. FastAPI started successfully; Chromium screenshot attempt timed out, so visual rendering is unverified. Streamlit and Docker execution were blocked by missing software; CI has not been executed remotely. No comprehensive dependency vulnerability scan or independent security audit was performed.

## Security and data
Synthetic data only. Do not expose publicly or enter sensitive data. Actor strings are not authenticated; SQLite audit records are mutable. Local browser origin guard is not authentication. No real enforcement actions occur. Reset demo state by stopping the server and removing runtime.db (destructive to local demo changes). The seed database remains intact.

## v1.2: live inference
POST `/telemetry/window` with `{"stream":"demo","time":0,"events":[{"account":"a","group":"g","a":1,"b":2,"c":3,"d":4,"critical":false}]}`. Submit complete peer windows, starting at zero and increasing by one. One event per account per window; retries are idempotent, changed retries and gaps rejected. Raw synthetic signals a–d are abstract standardized measurements, not real vendor telemetry. The browser home page has a JSON submission panel. The original frozen Phase 2.5 model is bundled; `python -m inference.prepare` reconstructs the benchmark and fits the new benign-trained Isolation Forest. Only load trusted bundled joblib artifacts. Run `pytest -q` with OMP_NUM_THREADS=1. Single API worker only; raw history is persisted and recomputed each window; no retention policy, authentication, late arrival handling, or production throughput guarantee. Case and window writes share a transaction. Severity policy remains .5/.8, anomaly-only P3, explicit critical P0; these are not calibrated operational thresholds. No automatic enforcement. Docker and browser rendering not tested. Batch parity 1.11e-16, AP .594778; new anomaly test alert rate .068924 and shifted novel recall .129464, supervised .015625 at .5. These are retrospective synthetic results. 25 tests passed, including prefix invariance on a small fixture. No GitHub publication.

## v1.3 — Explainable AI
TreeSHAP (0.50.0), tree-path-dependent, raw log-odds, on the frozen 47-feature supervised model. Each new telemetry response includes all signed contributions, baseline, residual and a deterministic investigation summary. GET /cases/{id}/explanation retrieves stored explanations; older cases have no explanation and return 404. GET /explainability/global returns mean absolute and signed SHAP from 1,000 sampled events in a fresh synthetic 300-account cohort. Reproduce with `OMP_NUM_THREADS=1 python -m inference.global_report`. Maximum additive residual 3.66e-15; 29 tests passed. SHAP is not causal, not a probability contribution, and does not explain anomaly scores or critical overrides. Global importance is synthetic and correlated features can share attribution. No retraining, LLM, or authentication added. Case lookup scans stored windows; no scalability claim.

## v1.4 monitoring

GET `/monitoring/report/{stream}` compares all retained windows of a stream against a frozen independent synthetic reference (14,400 rows, 600 accounts, seed 2026120314). PSI uses reference quantile bins with half-count smoothing; KS is descriptive, not a hypothesis test. Warning thresholds PSI/KS 0.10; high PSI 0.25 or KS 0.20. Minimum 200 observations. POST `/monitoring/labels` accepts stream, time, account, label (0 or 1); labels are immutable and retries idempotent. At 200 labeled observations with both classes, report AP, ROC AUC, Brier and prevalence. AP decline of 0.05 recommends review, not automatic retraining. GET `/monitoring/registry` identifies the frozen champion by artifact SHA256. Browser Model monitoring tab displays reports. Reference regeneration: `python -m inference.monitor_reference`.

Limitations: synthetic reference only; cumulative stream reports recompute features and scores using the frozen model; correlated observations and selective labels limit interpretation. No scheduled jobs, challenger training/evaluation, model promotion, authentication, retention, or browser/Docker runtime verification. Existing `/drift` remains retrospective. No production thresholds validated.

## v1.5 security (supersedes unauthenticated startup instructions)
Local demo only. Set a strong secret and retain it securely across restarts; changing it invalidates tokens and audit verification. In the extracted directory:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export AEGIS_SECRET=$(python -c 'import secrets; print(secrets.token_hex(32))')
python bootstrap.py
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 and sign in. Bootstrap once only; reuse the same secret on later launches. Admin creates users via POST /auth/users with username, password and role (admin, analyst, investigator, auditor); send Authorization: Bearer TOKEN on protected API calls. All roles can read case and model data; analysts submit telemetry and labels, investigators mutate cases, admins do both and manage users, auditors and admins verify the security audit. Actor fields are ignored for attribution; authenticated identity is used. Intake case audit retains system actor; the security audit records the authenticated request. JWT expires after 30 minutes; browser token is memory-only. Passwords use salted scrypt. HMAC chain covers security request/response and login records, not historical case records or database contents. Tail deletion cannot be detected without an external trusted checkpoint. Audit and case writes are separate transactions; a request record without response is possible. No rate limiting, MFA, revocation endpoint, TLS, per-case permissions or external key management. Docker and browser runtime unverified. Docker bootstrap: set AEGIS_SECRET in shell, then docker compose run --rm api python bootstrap.py before docker compose up. Do not expose publicly.

## v1.6 streaming preview
The original local startup remains supported. Optional Kafka and PostgreSQL integration uses an authenticated analyst service account and a single ordered consumer. PostgreSQL stores processing receipts and failed payloads, not the case database. Kafka offsets are committed only after receipt persistence and (for failures) acknowledged dead-letter publication. API window idempotency handles replay after a crash; DLQ duplicates remain possible. No exactly-once claim. Submit complete contiguous windows in stream order; a rejected window can block subsequent windows until repaired. No automatic redrive. Broker is plaintext on a local development network only.

Install Docker Desktop. Set AEGIS_SECRET to your existing stable secret, then `docker compose up -d --build api`. Bootstrap with `docker compose exec api python bootstrap.py` for a fresh state volume. Create an analyst service account using `/auth/users` with an administrator bearer token. Export AEGIS_WORKER_USER and AEGIS_WORKER_PASSWORD for that account, POSTGRES_PASSWORD and POSTGRES_DSN (e.g. `postgresql://aegis:<URL-encoded-password>@postgres:5432/aegis`). Start `docker compose -f compose.yaml -f compose.streaming.yaml up -d --build`. Install `requirements-streaming.txt` locally in the application virtualenv and run `python -m streaming.produce streaming/demo.jsonl` (fresh stream only). Inspect cases in the existing browser dashboard. Never commit credentials. Docker, Kafka and PostgreSQL integration have not been executed in the development environment; 37 local application tests passed including six transport-independent streaming tests. No distributed throughput benchmark or concurrent worker validation yet. Single worker and single partition intentionally preserve ordering. Do not expose the stack publicly.

## v1.7 — Investigation assistant preview

The default local provider is a deterministic template, not an LLM. It retrieves case-scoped records using lexical overlap (up to 8 evidence excerpts from the latest 100, and the latest 30 audit entries). Timeline entries come from the database, not generated text. Drafts store source snapshots and a SHA-256 digest. An independent admin/investigator can approve or reject once; approval never executes actions. Existing role permissions apply; there is no per-case authorization. The API records request/response audit entries as before.

- POST `/cases/{i}/drafts` with `{"question":"What should I review?","provider":"local"}`.
- GET `/cases/{i}/drafts` lists the latest 50 drafts.
- POST `/cases/{i}/drafts/{d}/review` with `{"decision":"approved","note":"Reviewed source records"}` using a different authorized account.

Optional external provider: set `AEGIS_ALLOW_EXTERNAL_AI=1`, `OPENAI_API_KEY` and optionally `AEGIS_LLM_MODEL` (default `gpt-4.1-mini`) in the API process environment, then select `openai`. Selected case records and the question are sent to the OpenAI API; use synthetic data only unless authorized by your organization. External calls were not executed in development. No keys are bundled. The provider has no tools or enforcement capability. JSON shape and citation IDs are checked, but citation entailment and prompt injection resistance are not guaranteed. No external threat intelligence, vector retrieval, automated actions or measured LLM quality benchmark is included. Browser and distributed runtime remain unverified.

Validation: 41 application tests passed, including four new tests for independent review, case-scoped retrieval, role denial, invalid citations and disabled external provider. See `docs/tests_v17.log`.

## v1.8 graph intelligence preview

Authenticated `POST /graph/analyze` accepts 1–1000 account records with account, risk (0–1), optional device and IP identifiers. Exact identifier matching only; no fuzzy identity merging. Shared entities above 30 accounts are excluded from projected edges but their counts remain features. Weighted projection, Louvain communities, PageRank and peer risk are computed per snapshot. Results are advisory and not persisted or used for enforcement. Browser graph tab displays up to 100 nodes and full node table. `GET /graph/benchmark` returns measured synthetic results. Reproduce with `OMP_NUM_THREADS=1 python graph_benchmark.py`. Independent synthetic cohorts: 5,225 train, 1,605 validation, 2,631 test. Test AP account-only 0.3558, graph-enhanced 0.6193, graph-only 0.5058, isolation forest 0.5024. Thresholds chosen at validation 85th percentile. Synthetic generator deliberately makes shared identifiers more common in campaigns; real-world performance is unknown. Models are research artifacts, not deployed scoring models. No longitudinal graph, fuzzy resolution, external intelligence, or automatic case creation. 45 local tests passed; browser and distributed services unverified.

## v1.9 — Optimization research preview

Run `pip install -r requirements-optimization.txt` in addition to the base requirements, then `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python optimize.py`. Seven disjoint synthetic snapshot cohorts are used for training, TPE tuning, stacking, sigmoid calibration, selection/thresholds, testing and shifted testing. Twelve trials each for XGBoost, LightGBM and CatBoost. The stack was selected on selection AP, not test AP. Test AP 0.6448 versus matched graph baseline 0.6308; paired snapshot bootstrap interval for the difference [-0.00117, 0.02482] (only six snapshots, exploratory). The 0.70 target was not met. Shifted AP 0.2833 demonstrates sensitivity to weakened infrastructure and individual risk signals. Calibration did not improve ordinary test Brier score. Cost thresholds use illustrative $8 per alert and $100 per missed positive; they are not deployment recommendations. Graph features and individual risk are fused, but temporal histories and GNNs are not included. No live model promotion. `GET /optimization/report` exposes the report to authenticated users. Research artifacts: data/optimization.json, optimization.csv, optimization_models.joblib, optimization_test_scores.csv.gz. Load joblib only from trusted sources. Previous deployment limitations still apply.
