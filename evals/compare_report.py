"""Compare paired runs and estimate inference cost with user-supplied rates."""
import argparse
import json
from pathlib import Path

def report(data, baseline, candidate, rates=None):
    versions=data["versions"]
    a={r["case_id"]:r for r in versions[baseline]["runs"]}
    b={r["case_id"]:r for r in versions[candidate]["runs"]}
    def status(r):
        if not r or "scores" not in r: return "ERROR"
        return "PASS" if r["scores"]["pass"] else "FAIL"
    pairs=[{"case_id":k,"baseline":status(a.get(k)),"candidate":status(b.get(k))}
           for k in sorted(a.keys()|b.keys())]
    costs={}
    if rates is not None and data["mode"]=="gemini":
        for name,v in versions.items():
            runs=v["runs"]
            observed=[r for r in runs if "scores" in r and r.get("usage")]
            cost=sum(sum(r["usage"].get(k,0)*rate/1e6 for k,rate in rates.items()) for r in observed)
            successes=sum(r["scores"]["pass"] for r in observed)
            costs[name]={"observed_inference_usd":cost,"observed_runs":len(observed),
                         "attempts":len(runs),"cost_per_observed_success_usd":cost/successes if successes else None}
    return {"mode":data["mode"],"baseline":baseline,"candidate":candidate,
            "pairs":pairs,"improvements":[p for p in pairs if p["baseline"]=="FAIL" and p["candidate"]=="PASS"],
            "regressions":[p for p in pairs if p["baseline"]=="PASS" and p["candidate"]=="FAIL"],
            "costs":costs,"cost_scope":"Observed agent inference only; excludes judge, tools, failed-call usage and overhead."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    p.add_argument("--baseline",default="v0")
    p.add_argument("--candidate",default="candidate")
    p.add_argument("--input-rate",type=float)
    p.add_argument("--output-rate",type=float)
    p.add_argument("--cached-rate",type=float)
    a=p.parse_args()
    vals=[a.input_rate,a.output_rate,a.cached_rate]
    if any(v is not None for v in vals) and not all(v is not None and v>=0 for v in vals):
        p.error("Supply all three nonnegative USD per million token rates, or none")
    rates=dict(zip(["input","output","input_cached"],vals)) if all(v is not None for v in vals) else None
    print(json.dumps(report(json.loads(a.report.read_text()),a.baseline,a.candidate,rates),indent=2))

if __name__=="__main__":
    main()
