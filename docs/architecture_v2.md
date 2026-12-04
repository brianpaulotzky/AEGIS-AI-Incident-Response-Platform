# AEGIS v2.0 technical architecture and portfolio case study

AEGIS is a synthetic AI incident response research platform. It connects behavioral telemetry, risk classification, anomaly detection, evidence management, model explanations, monitoring, and human-reviewed investigation drafts. It is not a production security service.

## Architecture
Producers -> optional Kafka -> authenticated worker -> FastAPI -> single-writer SQLite incident and security stores. PostgreSQL stores streaming receipts only. The live classifier uses 47 engineered features; the graph and optimization models remain offline research challengers. Prometheus scrapes authenticated process-local HTTP metrics; Grafana can query Prometheus. The Kubernetes template deliberately uses one replica and a persistent volume because the current state model is not safe for horizontal scaling.

## AWS deployment proposal
Use private EKS worker subnets, ECR for images, encrypted EBS for the single-writer state volume, S3 for encrypted offline backups, and an internal TLS ingress with identity-aware access. The Terraform starter creates only ECR and S3 resources, not EKS, networking, IAM, TLS or databases. Do not apply it without reviewing costs, permissions and naming. A production design requires transactional PostgreSQL migration, external secret management, authenticated Kafka, rate limiting, and disaster recovery exercises.

## Research evidence
The v1.8 matched synthetic graph benchmark improved AP from 0.3558 to 0.6193. The v1.9 validation-selected stack achieved AP 0.6448 versus 0.6308 on its own matched baseline, with uncertainty including zero. Shift AP was 0.2833. The 0.70 target was not met. These cohorts differ and must not be interpreted as a continuous improvement series. Reproduce using graph_benchmark.py and optimize.py (install requirements-optimization.txt for the latter). All data are synthetic.

## Operations and recovery
Stop all writers before taking paired backups: `python backup.py runtime.db security.db backups/DATE`. Retain the signing secret separately in an approved secret store; restoring with a different key breaks audit verification. Verify SHA-256 hashes against manifest.json, restore both databases into a stopped isolated instance, then check SQLite integrity, authenticated case reads and audit verification before resuming. The manifest is not signed; keep it in trusted storage. PostgreSQL receipts and Kafka offsets require separate coordinated backup and replay planning. No RPO/RTO is established.

## Observability
Set AEGIS_METRICS_TOKEN to a separate random secret (32+ characters), save the same value without a newline to deploy/observability/metrics_token, restrict access to that file, and set GRAFANA_PASSWORD. Run `docker compose -f compose.yaml -f compose.observability.yaml up --build`. Add http://prometheus:9090 as a Grafana Prometheus data source. Example queries: `sum(rate(aegis_http_requests_total[5m]))`, `histogram_quantile(0.95,sum by(le)(rate(aegis_http_duration_seconds_bucket[5m])))`. No account IDs or raw URLs are metric labels. Metrics reset on restart. No alert delivery is configured.

## Validation
49 local application tests passed. Local in-process authenticated read benchmark: 360/360 successful requests; see load_results.json. This does not measure network, inference, streaming, or production throughput. Docker, Kubernetes, Terraform, AWS and Grafana runtime not verified. CI workflow is provided but has not run remotely; dependency audit is configured, not a clean scan claim.
