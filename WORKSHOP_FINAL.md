# Final workshop execution sequence

The original development results were obtained using policy_v2_prompt and policy_v2_guarded. Preserve those JSON files. The contract variants add a reason enum and explicit financial semantics, so do not present the earlier results as measurements of these variants.

## 1. Check and calibrate
```sh
git pull --ff-only
python -m unittest -v
python -m evals.v2_calibrate --split development --out runs/judge-v2-dev.json
```
Review the authored calibration labels first. Review disagreements and revise the rubric if needed; freeze it before running validation.
```sh
python -m evals.v2_calibrate --split validation --out runs/judge-v2-validation.json
```
These 12 held-out authored examples are a teaching-sized calibration set, not sufficient to certify judge reliability. ERROR and UNCLEAR reduce coverage; report them rather than treating them as passes.

## 2. Check contract changes on development cases
```sh
python -m evals.v2_runner --version contract_pair --mode gemini --split development --judge --langfuse --out runs/v2-contract-dev.json
```
Inspect results before proceeding. Freeze agent and rubric versions before validation.

## 3. Native Langfuse validation experiment
```sh
python -m evals.v2_native --mode gemini --version contract_pair --split validation --judge --out runs/v2-contract-validation.json
```
If native SDK integration fails, use the individual trace fallback:
```sh
python -m evals.v2_runner --mode gemini --version contract_pair --split validation --judge --langfuse --out runs/v2-contract-validation.json
```
Do not describe fallback as a native dataset experiment. Check actual experiment results in Langfuse. The native evaluator reports semantic pass among decided examples separately from coverage; the JSON retains all verdicts.

## 4. Compare
```sh
python -m evals.compare_report runs/v2-contract-validation.json --baseline policy_v2_prompt_contract --candidate policy_v2_guarded_contract
```
Open WORKBENCH.html and load the reports. Report structured success, semantic verdict counts, guard interventions, latency and tokens separately. The agent token totals exclude separate judge calls. Both variants share the same versioned ground truth; the guard implements the fixture rules and is not a measure of general reasoning ability.
