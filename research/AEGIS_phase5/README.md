# AEGIS Phase 5 — Experimentation and causal inference

Run `python experiment.py` after installing requirements. Seed 20261202; queue seed 77. Inputs daily.csv and test_scores.csv.gz are copied from Phases 4 and 2.5. All data synthetic.

Randomized 20,000 independent observations, balanced assignment, binary harm and guardrail outcomes, pre-treatment covariate adjustment, HC3 intervals. Power: two-sided 5%, 80%, 12% to 10%. No noninferiority test. DiD: 80 groups x 60 days, group/day fixed effects and group clustered SE; parallel trends built into generator, not empirically validated. ITS: 180 days, intervention day 90, HAC lag 7. True simulated level -8 and slope +0.04. No real causal claims.

Threshold sweep on previously evaluated Phase 2.5 test predictions is descriptive only, not independent model selection. Illustrative cost $8 per alert and $100 per missed harmful event; no actual financial evidence. Scores not necessarily calibrated probabilities.

Queue simulation: 250 independent sampled days per staffing configuration, common random numbers, uniform arrival times, lognormal service mean 8 minutes, log SD 0.5, priority shares 1/10/79/10%, nonpreemptive, continuous 24h staffing, starts empty, drains after midnight. SLA measures time until triage begins, not completion. No overnight carryover between replicates, shift breaks or real staffing constraints. Continuous servers are not daily shifts. Zero observed breaches does not guarantee zero risk.

Outputs: effects.csv, thresholds.csv, sla.csv, ab.csv, panel.csv, its.csv, run.log. Three output shape assertions executed; no comprehensive unit tests. No GitHub publication.
