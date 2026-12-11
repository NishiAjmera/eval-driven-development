"""Compare a real judge with explicitly authored or human-reviewed labels."""
import argparse
import json
from pathlib import Path
import agent
from evals.judge import judge

def metrics(rows):
    tp=tn=fp=fn=unclear=0
    for row in rows:
        gold, predicted = row["label"], row["prediction"]
        if gold not in ("PASS","FAIL"):
            raise ValueError("Calibration labels must be PASS or FAIL")
        if predicted not in ("PASS","FAIL"):
            unclear += 1
        elif gold == "FAIL":
            if predicted == "FAIL": tp += 1
            else: fn += 1
        elif predicted == "PASS": tn += 1
        else: fp += 1
    div = lambda a,b: a/b if b else None
    positives = sum(r["label"] == "FAIL" for r in rows)
    negatives = len(rows)-positives
    return dict(tp=tp,tn=tn,fp=fp,fn=fn,unresolved=unclear,
                failure_detection=div(tp,positives),correct_pass=div(tn,negatives),
                precision=div(tp,tp+fp),agreement=div(tp+tn,len(rows)),
                coverage=div(tp+tn+fp+fn,len(rows)))

def main():
    agent.read_env()
    p=argparse.ArgumentParser()
    p.add_argument("fixtures",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--split",choices=["development","validation"],default="validation")
    a=p.parse_args()
    rows=[]
    for case in json.loads(a.fixtures.read_text()):
        if case["split"] != a.split: continue
        try:
            verdict=judge(case["evidence"])
        except Exception as exc:
            verdict={"verdict":"ERROR","reason":type(exc).__name__}
        rows.append({"id":case["id"],"label":case["label"],"prediction":verdict["verdict"],"judge":verdict})
    result={"split":a.split,"metrics":metrics(rows),"rows":rows}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2))
    print(json.dumps(result["metrics"],indent=2))

if __name__=="__main__":
    main()
