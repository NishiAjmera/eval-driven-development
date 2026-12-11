import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import agent
from evals.v2_judge import evidence, judge

class ContractTests(unittest.TestCase):
    def test_reason_enum(self):
        tools=agent.tools_for("policy_v2_prompt_contract")
        save=next(t for t in tools if t["name"]=="save_review_recommendation")
        self.assertEqual(set(save["parameters"]["properties"]["reasons"]["items"]["enum"]),set(agent.REASON_CODES))
    def test_replay_contracts(self):
        for version in ("policy_v2_prompt_contract","policy_v2_guarded_contract"):
            for key in ("EXP-01","EXP-02","EXP-03","EXP-04","EXP-13"):
                with self.subTest(version=version,key=key):
                    self.assertTrue(agent.run_case(key,"replay",version)["scores"]["pass"])
    def test_evidence_excludes_gold(self):
        run=agent.run_case("EXP-03","replay","policy_v2_guarded_contract")
        data=evidence(run)
        self.assertNotIn("expected",data)
        self.assertNotIn("scores",data)
        self.assertIn("reply",data)
    def test_missing_record(self):
        self.assertEqual(judge({"record":None})["verdict"],"NOT_APPLICABLE")
    def test_calibration_split(self):
        cases=json.loads((agent.ROOT/"evals/v2_judge_fixtures.json").read_text())
        self.assertEqual(len(cases),24)
        for split in ("development","validation"):
            subset=[c for c in cases if c["split"]==split]
            self.assertEqual(sum(c["label"]=="PASS" for c in subset),6)
            self.assertEqual(sum(c["label"]=="FAIL" for c in subset),6)
