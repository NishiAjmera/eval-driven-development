"""Native Langfuse dataset experiments. Requires locally configured credentials."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
import agent
from evals.graders import trajectory
from evals.judge import evidence, judge
from evals.runner import summarize

def selected_cases(split, expanded):
    cases = list(agent.CASES.values())
    if expanded:
        cases += json.loads((agent.ROOT / "datasets/expanded_cases.json").read_text())
    return [c for c in cases if split == "all" or c["split"] == split]

def main():
    agent.read_env()
    p = argparse.ArgumentParser()
    p.add_argument("--split", choices=["development","validation","all"], default="validation")
    p.add_argument("--expanded", action="store_true")
    p.add_argument("--mode", choices=["gemini","replay"], default="gemini")
    p.add_argument("--version", choices=[*agent.VERSIONS,"all"], default="all")
    p.add_argument("--judge", action="store_true")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if (a.mode == "gemini" or a.judge) and not os.getenv("GEMINI_API_KEY"):
        p.error("Set GEMINI_API_KEY locally")
    lf = agent.lf_client(True)
    from langfuse import Evaluation
    cases = selected_cases(a.split, a.expanded)
    digest = hashlib.sha256(json.dumps(cases, sort_keys=True).encode()).hexdigest()[:12]
    name = f"finance-triage-{a.split}-{digest}"
    # Content-addressed dataset; deterministic IDs avoid duplicate items.
    lf.create_dataset(name=name, description="Synthetic Finance workshop; authored labels pending review")
    for c in cases:
        key = c["claim"]["id"]
        agent.CASES[key] = c
        lf.create_dataset_item(dataset_name=name, id=str(uuid5(NAMESPACE_URL, name+"/"+key)),
                               input={"case_id":key}, expected_output=c["expected"],
                               metadata={"split":c["split"],"fixture_digest":digest})
    dataset = lf.get_dataset(name)
    report = {"dataset":name,"mode":a.mode,"versions":{}}
    for version in (agent.VERSIONS if a.version == "all" else [a.version]):
        runs = []
        def task(*, item, **kwargs):
            key = item.input["case_id"]
            try:
                run = agent.run_case(key,a.mode,version,lf)
                run["trajectory_score"] = trajectory(run)
                if a.judge:
                    try: run["judge"] = judge(evidence(run))
                    except Exception as exc: run["judge"] = {"verdict":"ERROR","reason":type(exc).__name__}
            except Exception as exc:
                run = {"case_id":key,"mode":a.mode,"version":version,"error":type(exc).__name__}
            runs.append(run)
            # Avoid giving expected labels to the evaluated agent or the judge.
            return {k:v for k,v in run.items() if k not in ("expected","scores")}
        def outcome_eval(*, output, expected_output, **kwargs):
            grade = agent.grade(expected_output,output.get("record"))
            return [Evaluation(name=k,value=float(v)) for k,v in grade.items()]
        def trajectory_eval(*, output, **kwargs):
            score = output.get("trajectory_score")
            return Evaluation(name="required_evidence",value=float(score)) if score is not None else Evaluation(name="required_evidence_applicable",value=0.0)
        def note_eval(*, output, **kwargs):
            return Evaluation(name="evidence_quality",value=output.get("judge",{}).get("verdict","ERROR"))
        result = dataset.run_experiment(name=f"{a.mode}-{version}-{digest}",task=task,
                                        evaluators=[outcome_eval,trajectory_eval]+([note_eval] if a.judge else []),
                                        max_concurrency=1)
        report["versions"][version] = {"summary":summarize(runs),"runs":runs}
        print(result.format())
        lf.flush()
        a.out.parent.mkdir(parents=True,exist_ok=True)
        a.out.write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v["summary"] for k,v in report["versions"].items()},indent=2))

if __name__ == "__main__":
    main()
