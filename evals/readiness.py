"""Local preflight without printing credentials."""
import argparse
import importlib.util
import os
import sys
import agent

def main():
    agent.read_env()
    p=argparse.ArgumentParser()
    p.add_argument("--live",action="store_true")
    a=p.parse_args()
    checks={"Python >= 3.11":sys.version_info >= (3,11),
            "Gemini key present":bool(os.getenv("GEMINI_API_KEY")),
            "Langfuse keys present":all(os.getenv(k) for k in ("LANGFUSE_PUBLIC_KEY","LANGFUSE_SECRET_KEY")),
            "Langfuse package installed":importlib.util.find_spec("langfuse") is not None}
    for name,ok in checks.items(): print(("OK" if ok else "MISSING")+": "+name)
    if a.live:
        if not all(checks.values()): p.error("Resolve missing prerequisites")
        lf=agent.lf_client(True)
        r=agent.run_case("EXP-02","gemini","v0",lf)
        lf.flush()
        print("Live run:",r["scores"],"Trace ID:",r["langfuse_trace_id"])
        print("Confirm trace ingestion in Langfuse UI; a local trace ID alone is not proof.")
if __name__=="__main__":
    main()
