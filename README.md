# AEGIS | AI Incident Response & Intelligence Platform

**v2.0 portfolio research release — complete package prepared locally; repository source upload pending.**

AEGIS combines behavioral machine learning, security investigations, graph intelligence, explainable AI, model monitoring and human-reviewed investigation assistance. All datasets and incidents are synthetic.

## Measured results

| Experiment | Result |
|---|---|
| Behavioral classification | AP 0.5948 vs matched logistic baseline 0.4647 |
| Graph-enhanced classification | AP 0.6193 vs account-only 0.3558 (+74.1% relative) |
| Optimized stacked ensemble | AP 0.6448; ROC AUC 0.8442 |
| Distribution shift | Ensemble AP 0.2833 |
| Incident replay | 28,800 events; 2,783 cases |
| Workforce forecasting | MAE 71.70 vs seasonal naive 95.95 |
| Randomized intervention | 20,000 synthetic observations; adjusted effect -2.28 percentage points |
| v2.0 local application tests | 49 passed |
| Local authenticated read benchmark | 360/360 successful; peak 403.27 requests/s |

Results are from different synthetic experiments; only matched comparisons are directly comparable. The read benchmark is in-process ASGI, not distributed inference throughput.

## Architecture

Telemetry → behavioral features → risk and anomaly scores → explainability → incident management → human-reviewed investigation assistance.

Supporting components include JWT/RBAC, signed audit records, drift monitoring, NetworkX graph analytics, Kafka streaming and PostgreSQL receipt integration previews, Prometheus metrics, Kubernetes manifests and AWS ECR/S3 Terraform starter templates.

## Reproducibility and release status

The full v2.0 source, trained models, test logs and deployment templates are prepared in a local release archive but are not yet fully uploaded here. Existing repository files may represent earlier versions.

## Limitations

Research prototype, not production-ready. No real-world efficacy claim. AP target of 0.70 remains unmet. Cloud, distributed streaming, external LLM and browser runtime require verification. SQLite incident persistence remains single-replica. No automatic enforcement or model promotion.

## Research focus

Data science • ML engineering • AI safety • Security intelligence • Incident response • Data engineering • Technical program management
