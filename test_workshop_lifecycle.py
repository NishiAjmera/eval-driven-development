import unittest
import json
import agent
from evals.native import selected_cases
from evals.compare_report import report

class WorkshopLifecycleTests(unittest.TestCase):
    def test_expanded(self):
        cases=selected_cases("all",True)
        self.assertEqual(len(cases),25)
        self.assertEqual(len({c["claim"]["id"] for c in cases}),25)
    def test_ablation(self):
        for version in agent.VERSIONS:
            r=agent.run_case("EXP-03","replay",version)
            self.assertEqual(r["scores"]["pass"],version!="v0")
            self.assertEqual(r["record"]["guard_applied"],version=="guard_only")
    def test_comparison(self):
        data={"mode":"replay","versions":{"v0":{"runs":[{"case_id":"a","scores":{"pass":False}}]},"candidate":{"runs":[{"case_id":"a","scores":{"pass":True}}]}}}
        self.assertEqual(len(report(data,"v0","candidate")["improvements"]),1)
