# AEGIS Phase 1
Synthetic AI incident response analytics baseline. No production telemetry.

## Run
`python -m pip install -r requirements.txt`

`python generate.py`

`python -m unittest -v`

Outputs: data/incidents.csv, data/incidents.db, data/summary.csv.

## Definitions
MTTD is occurrence-to-detection; resolution time is detection-to-resolution (including triage). SLA is detection-to-resolution with illustrative P0/P1/P2/P3 thresholds of 60/240/1440/4320 minutes. All timestamps UTC. Owner is a deterministic category mapping. All incidents are closed; affected accounts are random estimates. Severity and category are independently sampled; durations do not depend on severity. No real-world performance inference is justified. No ML, live ingestion, or response automation yet. Future phases should introduce correlated features, open incidents, realistic temporal patterns and leakage-safe evaluation.
