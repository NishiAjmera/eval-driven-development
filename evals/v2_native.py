"""Native Langfuse dataset experiments for the revised expense contract."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
import agent
from evals.policy_v2 import grade, POLICY_VERSION
from evals.v2_judge import safe_judge, RUBRIC_VERSION
from evals.runner import summarize

def main():
    agent.read_env()
    p=argparse.ArgumentParser()
    p.add_argument("--split",choices=["development","validation"],default="validation")
    p.add_argument("--mode",choices=["gemini","replay"],default="gemini")
    p.add_argument("--version",choices=[*agent.POLICY_V2_VERSIONS,"contract_pair"],default="contract_pair")
    p.add_argument("--judge",action="store_true")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if (a.mode=="gemini" or a.judge) and not os.getenv("GEMINI_API_KEY"): p.error("Set GEMINI_API_KEY")
    lf=agent.lf_client(True)
    from langfuse import Evaluation
    cases=[c for c in json.loads((agent.ROOT/"datasets/policy_v2_cases.json").read_text()) if c["split"]==a.split]
    digest=hashlib.sha256(json.dumps(cases,sort_keys=True).encode()).hexdigest()[:12]
    name=f"expense-validation-v2-{a.split}-{digest}"
    lf.create_dataset(name=name,description="Synthetic revised-policy evaluation fixtures")
    for c in cases:
        key=c["claim"]["id"]
        lf.create_dataset_item(dataset_name=name,id=str(uuid5(NAMESPACE_URL,name+"/"+key)),
                               input={"case_id":key},expected_output=c["expected"],
                               metadata={"policy_version":POLICY_VERSION,"split":a.split})
    dataset=lf.get_dataset(name)
    report={"dataset":name,"policy_version":POLICY_VERSION,"split":a.split,"mode":a.mode,
            "judge_rubric":RUBRIC_VERSION if a.judge else None,"versions":{}}
    versions=["policy_v2_prompt_contract","policy_v2_guarded_contract"] if a.version=="contract_pair" else [a.version]
    for version in versions:
        runs=[]
        def task(*,item,**kwargs):
            key=item.input["case_id"]
            try:
                run=agent.run_case(key,a.mode,version,lf)
                if a.judge: run["judge"]=safe_judge(run)
            except Exception as e:
                run={"case_id":key,"version":version,"mode":a.mode,"error":type(e).__name__}
            runs.append(run)
            return {k:v for k,v in run.items() if k not in ("expected","scores")}
        def outcome_eval(*,output,expected_output,**kwargs):
            return [Evaluation(name="v2_"+k,value=float(v)) for k,v in grade(expected_output,output.get("record")).items()]
        def explanation_eval(*,output,**kwargs):
            verdict=output.get("judge",{}).get("verdict","ERROR")
            # Numerical scores distinguish coverage from pass among decided examples.
            decided=verdict in ("PASS","FAIL")
            scores=[Evaluation(name="v2_explanation_decided",value=float(decided))]
            if decided: scores.append(Evaluation(name="v2_explanation_pass",value=float(verdict=="PASS")))
            return scores
        result=dataset.run_experiment(name=f"{a.mode}-{version}-{digest}",task=task,
                    evaluators=[outcome_eval]+([explanation_eval] if a.judge else []),max_concurrency=1)
        report["versions"][version]={"runs":runs,"summary":summarize(runs)}
        a.out.parent.mkdir(parents=True,exist_ok=True)
        a.out.write_text(json.dumps(report,indent=2))
        print(result.format())
        lf.flush()
if __name__=="__main__": main()
