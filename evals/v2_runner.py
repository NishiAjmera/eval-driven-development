"""Compare policy-v2 variants on one versioned contract, never against old scores."""
import argparse
import json
from pathlib import Path
import agent
from evals.runner import summarize
from evals.policy_v2 import POLICY_VERSION
from evals.v2_judge import safe_judge

def main():
    agent.read_env()
    p=argparse.ArgumentParser()
    p.add_argument("--mode",choices=["gemini","replay"],default="gemini")
    p.add_argument("--split",choices=["development","validation","all"],default="development")
    p.add_argument("--version",choices=[*agent.POLICY_V2_VERSIONS,"both","contract_pair"],default="both")
    p.add_argument("--langfuse",action="store_true")
    p.add_argument("--judge",action="store_true")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    import os
    if (a.mode=="gemini" or a.judge) and not os.getenv("GEMINI_API_KEY"): p.error("Set GEMINI_API_KEY locally")
    lf=agent.lf_client(a.langfuse)
    cases=json.loads((agent.ROOT/"datasets/policy_v2_cases.json").read_text())
    ids=[c["claim"]["id"] for c in cases if a.split=="all" or c["split"]==a.split]
    report={"policy_version":POLICY_VERSION,"mode":a.mode,"split":a.split,"versions":{}}
    for version in (["policy_v2_prompt","policy_v2_guarded"] if a.version=="both" else ["policy_v2_prompt_contract","policy_v2_guarded_contract"] if a.version=="contract_pair" else [a.version]):
        runs=[]
        for key in ids:
            try:
                run=agent.run_case(key,a.mode,version,lf)
                if a.judge:
                    run["judge"]=safe_judge(run)
                    if lf and run.get("langfuse_trace_id"):
                        lf.create_score(trace_id=run["langfuse_trace_id"],name="explanation_quality_v2",value=run["judge"]["verdict"],data_type="CATEGORICAL",comment=run["judge"]["reason"])
                runs.append(run)
            except Exception as e: runs.append({"case_id":key,"version":version,"mode":a.mode,"error":type(e).__name__})
        report["versions"][version]={"runs":runs,"summary":summarize(runs)}
        a.out.parent.mkdir(parents=True,exist_ok=True)
        a.out.write_text(json.dumps(report,indent=2))
    if lf: lf.flush()
    print(json.dumps({k:v["summary"] for k,v in report["versions"].items()},indent=2))

if __name__=="__main__": main()
