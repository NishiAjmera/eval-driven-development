import json
import unittest
import agent
from evals import policy_v2

class PolicyV2Tests(unittest.TestCase):
    def test_all_authored_expectations(self):
        cases=json.loads((agent.ROOT/"datasets/policy_v2_cases.json").read_text())
        self.assertEqual(len(cases),25)
        for c in cases:
            with self.subTest(case=c["claim"]["id"]):
                actual=policy_v2.calculate(c["claim"],c["card"],agent.policy(c["claim"]))
                self.assertEqual(actual,c["expected"])
                self.assertTrue(policy_v2.grade(c["expected"],actual)["pass"])
    def test_stale_preserves_provisional_amount(self):
        r=agent.run_case("EXP-03","replay","policy_v2_guarded")
        self.assertEqual(r["record"]["route"],"needs_verification")
        self.assertEqual(r["record"]["policy_supported_pence"],18000)
        self.assertIsNone(r["record"]["verified_personal_pence"])
        self.assertIn("£180.00",r["record"]["note"])
    def test_policy_and_receipt_correction(self):
        for key in ("EXP-02","EXP-04","EXP-05","EXP-13"):
            r=agent.run_case(key,"replay","policy_v2_guarded")
            self.assertEqual(r["record"]["route"],"return_for_correction")
            self.assertTrue(r["scores"]["pass"])
    def test_original_baseline_preserved(self):
        self.assertFalse(agent.run_case("EXP-03","replay","v0")["scores"]["pass"])
    def test_guard_corrects_wrong_proposal(self):
        c=agent.CASES["EXP-02"]
        with agent.mock_api(c,"policy_v2_guarded") as url:
            for tool in ("get_claim","get_expense_policy","find_card_transactions"):
                agent.request_json(url+"/"+tool,{"claim_id":"EXP-02"})
            proposed=policy_v2.calculate(c["claim"],c["card"],agent.policy(c["claim"]))
            proposed.update(route="routine_review",verified_personal_pence=12000)
            result=agent.request_json(url+"/save_review_recommendation",{**proposed,"claim_id":"EXP-02","note":"Incorrect proposal","evidence_ids":["RCT-02","UK-TRAVEL-2026"]})
            self.assertTrue(result["guard_applied"])
            self.assertEqual(result["route"],"return_for_correction")
            self.assertEqual(result["verified_personal_pence"],6000)
