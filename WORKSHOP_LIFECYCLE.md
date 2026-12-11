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
python -m evals.runner --mode gemini --version v0 --split development --expanded --langfuse --out runs/discovery.json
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
Inspect runs/validation.json and individual regressions. Compare prompt_only, guard_only and candidate separately using the native runner. Replay cannot measure model response to a prompt change. Discuss guard interventions and release gates. For credential-free backup:
```sh
python -m evals.runner --mode replay --version both --split all --out runs/replay-workshop.json
```
Replay is scripted. Do not add --judge unless you intend to use real Gemini. No production rate claims or fabricated human labels.

## Remaining verification
Run tests, verify live credentials and trace ingestion. Review authored fixture labels with Finance. Native experiment integration is implemented but unverified with the pinned SDK and credentials. Supplemental cases are authored labels pending review; pending/reversed/unrelated transaction scenarios and injected write failures remain follow-up work. Dollar costs require supplied pricing.

## Unified execution order

```sh
python -m unittest -v
python -m evals.readiness --live
python -m evals.runner --mode gemini --version v0 --split development --expanded --langfuse --out runs/discovery.json
cp error_analysis/annotations.csv runs/annotations.csv
# Pause to complete human annotations and review Codex suggestions.
python error_analysis/analyze.py runs/annotations.csv --out runs/taxonomy-report.json
# Review evals/specifications.md and authored judge fixtures before calibration.
python -m evals.calibrate evals/judge_fixtures.json --split validation --out runs/calibration.json
python -m evals.native --mode gemini --version all --split validation --expanded --judge --out runs/native.json
python -m evals.compare_report runs/native.json
```

Open WORKBENCH.html locally in your browser and load reports. Use the native Langfuse experiment view as the primary live demo. If the native SDK integration fails, use evals.runner with --version all --expanded --judge --langfuse instead. This fallback still runs real Gemini and uploads individual traces, not native experiments. For a short live run use the original nine cases (omit --expanded), one version, and the development or validation split. Full comparisons should be prepared before presenting.

For inference-cost estimates, supply all three USD per million token rates to compare_report: --input-rate, --output-rate, --cached-rate. Use current prices for the actual model; no rates are assumed. Estimates exclude judge and failed-call costs.
