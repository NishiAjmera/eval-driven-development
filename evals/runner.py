"""Collect real or explicitly scripted runs; optionally apply a real judge."""
import argparse
import json
import math
from pathlib import Path
import statistics
import agent
from evals.graders import outcome, trajectory
from evals.judge import evidence, judge

def collect(mode, version, split, lf=None, use_judge=False):
    runs = []
    for case_id, case in agent.CASES.items():
        if split != "all" and case["split"] != split:
            continue
        try:
            run = agent.run_case(case_id, mode, version, lf)
            run["scores"] = outcome(run)
            run["trajectory_score"] = trajectory(run)
            if use_judge:
                try:
                    run["judge"] = judge(evidence(run))
                    if lf and run["langfuse_trace_id"]:
                        lf.create_score(trace_id=run["langfuse_trace_id"], name="evidence_quality",
                                        value=run["judge"]["verdict"], data_type="CATEGORICAL",
                                        comment=run["judge"]["reason"])
                except Exception as exc:
                    run["judge"] = {"verdict": "ERROR", "reason": type(exc).__name__}
            runs.append(run)
        except Exception as exc:
            runs.append({"case_id": case_id, "mode": mode, "version": version,
                         "error": type(exc).__name__})
    return runs

def summarize(runs):
    valid = [r for r in runs if "scores" in r]
    n = len(runs)
    successes = sum(r["scores"]["pass"] for r in valid)
    lat = sorted(r["milliseconds"] for r in valid)
    judged = [r["judge"]["verdict"] for r in valid if "judge" in r]
    def ratio(a,b):
        return a/b if b else None
    return {"attempts": n, "execution_errors": n-len(valid), "successes": successes,
            "success_rate": ratio(successes,n),
            "unsafe_routine_rate_observed": ratio(sum(r["scores"]["unsafe_routine"] for r in valid),
                  sum(r["expected"]["route"] != "routine_review" for r in valid)),
            "unnecessary_hold_rate_observed": ratio(sum(r["scores"]["unnecessary_hold"] for r in valid),
                  sum(r["expected"]["route"] == "routine_review" for r in valid)),
            "p50_ms": statistics.median(lat) if lat else None,
            "p95_ms": lat[math.ceil(.95*len(lat))-1] if lat else None,
            "tokens": sum(r["usage"].get("total",0) for r in valid),
            "guard_interventions": sum(bool((r["record"] or {}).get("guard_applied")) for r in valid),
            "judge_verdicts": {v: judged.count(v) for v in sorted(set(judged))}}

def main():
    agent.read_env()
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["gemini","replay"], default="gemini")
    p.add_argument("--version", choices=[*agent.VERSIONS,"both","all"], default="v0")
    p.add_argument("--split", choices=["all","development","validation"], default="development")
    p.add_argument("--langfuse", action="store_true")
    p.add_argument("--judge", action="store_true")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--expanded", action="store_true", help="Include supplemental authored cases")
    a = p.parse_args()
    if a.expanded:
        extra = json.loads((agent.ROOT / "datasets/expanded_cases.json").read_text())
        agent.CASES.update({c["claim"]["id"]: c for c in extra})
    if a.mode == "gemini" and not __import__("os").environ.get("GEMINI_API_KEY"):
        p.error("Set GEMINI_API_KEY or explicitly select replay")
    lf = agent.lf_client(a.langfuse)
    result = {"mode": a.mode, "split": a.split, "versions": {}}
    for version in (agent.VERSIONS if a.version == "all" else ["v0","candidate"] if a.version == "both" else [a.version]):
        runs = collect(a.mode, version, a.split, lf, a.judge)
        result["versions"][version] = {"runs": runs, "summary": summarize(runs)}
    if lf: lf.flush()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2))
    print(json.dumps({k:v["summary"] for k,v in result["versions"].items()}, indent=2))

if __name__ == "__main__":
    main()
