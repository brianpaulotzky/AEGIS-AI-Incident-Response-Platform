# AEGIS — AI Incident Response & Intelligence

**v1.2.0 — publication in progress.** The complete application and trained model artifacts are not yet uploaded.

AEGIS is a synthetic-data portfolio prototype integrating behavioral machine learning, anomaly detection, incident orchestration, workforce forecasting and causal experimentation.

## Local research results

| Experiment | Synthetic result |
|---|---|
| Gradient boosting | Average precision 0.5948, 47 features |
| Matched logistic baseline | Average precision 0.4647 |
| Incident replay | 28,800 events, 2,783 cases |
| Forecasting | Negative binomial MAE 71.70 vs seasonal naive 95.95 |
| Randomized intervention | 20,000 participants, adjusted effect -2.28 percentage points |
| Local API and regression tests | 25 passed |

## Architecture
Raw observation windows → persistent account history → feature engineering → gradient boosting and Isolation Forest → severity policy → SQLite incident management → FastAPI dashboard.

## Limitations
Synthetic research only; not production-ready. No authentication, real enforcement, production throughput validation or verified Docker/browser runtime. Model performance on novel threats remains limited. The 0.70 average precision target was not reached.

## Roadmap
v1.3 explainability; v1.4 monitoring; v1.5 security; v1.6 streaming; v1.7 investigation assistance; v1.8 graph analytics; v1.9 model optimization; v2.0 deployment.
