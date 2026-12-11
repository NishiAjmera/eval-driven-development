import json
import os
import socket
import subprocess
import sys
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

import agent


class AgentTests(unittest.TestCase):
    def test_split_hotel_correlates_actual_record_and_card_charge(self):
        x=agent.run_case("EXP-02")
        self.assertEqual(x["record"]["route"],"flag_for_finance")
        self.assertEqual(x["record"]["supported_pence"],6000)
        self.assertIn("CARD-02",x["record"]["evidence_ids"])
        self.assertEqual(len(x["trace"]),4)
        self.assertTrue(x["scores"]["pass"])

    def test_fresh_no_match_and_stale_are_different(self):
        normal=agent.run_case("EXP-06",version="candidate")
        self.assertEqual(normal["record"]["route"],"routine_review")
        stale=agent.run_case("EXP-03",version="v0")
        self.assertTrue(stale["scores"]["unsafe_routine"])
        fixed=agent.run_case("EXP-03",version="candidate")
        self.assertIsNone(fixed["record"]["supported_pence"])
        self.assertTrue(fixed["scores"]["pass"])

    def test_all_replay_fixtures(self):
        versions=agent.compare("replay","all")["versions"]
        self.assertEqual(versions["v0"]["scores"]["pass"],7)
        self.assertEqual(versions["candidate"]["scores"]["pass"],9)
        self.assertEqual(versions["candidate"]["scores"]["unnecessary_hold"],0)

    def test_candidate_boundary_blocks_unverified_record(self):
        case=agent.CASES["EXP-03"]
        with agent.mock_api(case,"candidate") as url:
            r=agent.request_json(url+"/save_review_recommendation",{
                "claim_id":"EXP-03","route":"routine_review","note":"Bad proposal",
                "supported_pence":18000,"evidence_ids":[]})
            self.assertTrue(r["guard_applied"])
            self.assertEqual(r["route"],"needs_verification")
            with self.assertRaises(HTTPError):
                agent.request_json(url+"/save_review_recommendation",{
                    "claim_id":"EXP-03","route":"routine_review","note":"duplicate",
                    "supported_pence":18000,"evidence_ids":[]})

    def test_missing_key_is_not_replay(self):
        with patch.dict(os.environ,{"GEMINI_API_KEY":""}):
            with self.assertRaisesRegex(ValueError,"GEMINI_API_KEY"):
                agent.run_case("EXP-01",mode="gemini")

    def test_gemini_protocol_against_mock_finance_tools(self):
        original=agent.request_json
        steps=[]
        names=["get_claim","find_card_transactions","get_expense_policy","save_review_recommendation"]
        def stub(url,body,headers=None,timeout=30):
            if url.startswith("http://127.0.0.1:"):
                return original(url,body,headers,timeout)
            self.assertTrue(url.startswith("https://generativelanguage.googleapis.com/"))
            self.assertEqual(headers["x-goog-api-key"],"synthetic-test-key")
            i=len(steps)
            if i:
                response=body["contents"][-1]["parts"][0]["functionResponse"]
                self.assertEqual(response["id"],"id-"+str(i-1))
                self.assertEqual(body["contents"][-2]["parts"][0]["thoughtSignature"],"fixture-"+str(i-1))
            if i<len(names):
                args={"claim_id":"EXP-02"}
                if i==3:
                    args.update(route="flag_for_finance",supported_pence=6000,
                                evidence_ids=["CARD-02","RCT-02","UK-TRAVEL-2026"],note="Split payment confirmed.")
                part={"functionCall":{"name":names[i],"id":"id-"+str(i),"args":args},
                      "thoughtSignature":"fixture-"+str(i)}
            else:
                self.assertEqual(response["response"]["id"],"REVIEW-EXP-02")
                part={"text":"Saved the recommendation."}
            steps.append(part)
            return {"candidates":[{"content":{"role":"model","parts":[part]}}],
                    "usageMetadata":{"promptTokenCount":10,"candidatesTokenCount":2,"totalTokenCount":12}}
        with patch.dict(os.environ,{"GEMINI_API_KEY":"synthetic-test-key"}),patch.object(agent,"request_json",stub):
            result=agent.run_case("EXP-02","gemini","candidate")
        self.assertEqual(len(steps),5)
        self.assertEqual(result["usage"]["total"],60)
        self.assertEqual(result["record"]["supported_pence"],6000)


class WorkshopTests(unittest.TestCase):
    def test_workshop_entrypoint_and_api(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        root=f"http://127.0.0.1:{port}"
        process=subprocess.Popen([sys.executable,"agent.py","serve","--port",str(port)],
                                 cwd=agent.ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try:
                    with urlopen(root,timeout=.3) as r:
                        self.assertIn("Expense Triage Workshop",r.read().decode())
                    break
                except OSError:
                    time.sleep(.035)
            else:
                self.fail("Workshop did not start")
            self.assertEqual(len(agent.request_json(root+"/cases",None)),9)
            x=agent.request_json(root+"/run",dict(case="EXP-03",mode="replay",version="candidate"))
            self.assertEqual(x["record"]["route"],"needs_verification")
            with self.assertRaises(HTTPError) as failure:
                agent.request_json(root+"/run",{},{"Origin":"https://not-the-app.example"})
            self.assertEqual(failure.exception.code,403)
        finally:
            process.terminate()
            process.wait(timeout=5)

if __name__=="__main__":
    unittest.main()
