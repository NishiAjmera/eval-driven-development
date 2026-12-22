"""Evaluate the V2 judge on separately authored explanation pairs."""
import argparse
import json
from pathlib import Path
import agent
from evals.v2_judge import judge,RUBRIC_VERSION
from evals.calibrate import metrics

def main():
    agent.read_env()
    p=argparse.ArgumentParser()
    p.add_argument("--split",choices=["development","validation"],default="development")
    p.add_argument("--fixtures",type=Path,default=agent.ROOT/"evals/v2_judge_fixtures.json")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    rows=[]
    for f in json.loads(a.fixtures.read_text()):
        if f["split"]!=a.split: continue
        try: result=judge(f["evidence"])
        except Exception as e: result={"verdict":"ERROR","reason":type(e).__name__}
        rows.append({"id":f["id"],"label":f["label"],"label_source":f["label_source"],
                     "prediction":result["verdict"],"judge":result})
    report={"rubric":RUBRIC_VERSION,"split":a.split,"metrics":metrics(rows),"rows":rows}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(report,indent=2))
    print(json.dumps(report["metrics"],indent=2))
if __name__=="__main__": main()
