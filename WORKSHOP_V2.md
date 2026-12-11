# Revised business requirements: workshop continuation

Read POLICY_V2.md. The original discovery run belongs to the original contract; do not overwrite it or compare its pass rate directly to the new contract. The new route is a recommendation to return for correction, not an actual employee notification.

```sh
git switch workshop/eval-lifecycle
git pull --ff-only
python -m unittest -v
python agent.py run --mode gemini --case EXP-02 --version policy_v2_prompt --langfuse --out runs/v2-example.json
python agent.py run --mode gemini --case EXP-03 --version policy_v2_guarded --langfuse --out runs/v2-stale.json
python -m evals.v2_runner --mode gemini --split development --version both --langfuse --out runs/v2-development.json
python -m evals.compare_report runs/v2-development.json --baseline policy_v2_prompt --candidate policy_v2_guarded
```

After reviewing development results, run the same v2_runner command with --split validation and a different output path. Both variants use the same versioned expected fields. The prompt variant asks Gemini to calculate; the guarded variant exposes a calculator and enforces its deterministic result at save. The two changes are bundled in the guarded variant, so this comparison is not an isolated ablation. Replay is scripted and not evidence of model improvement.

The original native experiments and original judge calibration remain scoped to v1; use v2_runner for revised-policy traces and scores. A v2 semantic rubric and calibration are not validated yet. Do not reuse v1 judge scores as v2 quality evidence. The original browser UI remains v1; use CLI for v2.
