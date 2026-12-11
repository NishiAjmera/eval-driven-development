# AI Agent Evals — six-act runbook

Use the existing README for setup. Keep Gemini and Langfuse keys in local .env. Run from the repository root. All data is synthetic. Never describe replay as model inference.

## Act 1 — Why evals
A working Finance recommendation is not proof of reliability.

## Act 2 — V0
```sh
python agent.py serve
```
Open http://127.0.0.1:8765. Select Live Gemini and EXP-02. Show the £180 claim, £120 corporate payment, £60 supported amount and independently fetched recommendation.

## Act 3 — Discovery
```sh
python -m evals.runner --mode gemini --version v0 --split development --langfuse --out runs/discovery.json
cp error_analysis/annotations.csv runs/annotations.csv
```
Review actual traces in Langfuse and local JSON. Annotate successes and failures. Follow error_analysis/README.md for Codex clustering and human approval. Then run:
```sh
python error_analysis/analyze.py runs/annotations.csv --out runs/taxonomy-report.json
```

## Act 4 — Metrics
Use the observed taxonomy. Explain route and amount correctness, unsafe routine and unnecessary hold rates, evidence quality, latency and token usage. Rates are conditional on observed completed runs; execution errors are separately counted. Do not extrapolate discovery frequencies to production.

## Act 5 — Implement and validate
```sh
python -m unittest -v
python -m evals.calibrate evals/judge_fixtures.json --split validation --out runs/calibration.json
python -m evals.runner --mode gemini --version both --split validation --judge --langfuse --out runs/validation.json
```
Judge fixtures are authored examples pending Finance review, not human-approved labels. Review the development examples first; do not tune against the validation subset. Compare failure detection, correct-pass rate, precision, agreement and coverage. Judge errors are not passes. The judge is a separate Gemini call. The runner attaches semantic scores to individual Langfuse traces, not native dataset experiments.

## Act 6 — Compare and close the loop
Inspect runs/validation.json and individual regressions. The candidate combines prompt and backend guard changes; do not attribute improvements to either independently. Discuss guard interventions and release gates. For credential-free backup:
```sh
python -m evals.runner --mode replay --version both --split all --out runs/replay-workshop.json
```
Replay is scripted. Do not add --judge unless you intend to use real Gemini. No production rate claims or fabricated human labels.

## Remaining verification
Run tests, verify live credentials and trace ingestion. Review authored fixture labels with Finance. Native Langfuse datasets/experiments, expanded agent scenarios, independent prompt/guard ablation and dollar cost tracking are follow-up work.
