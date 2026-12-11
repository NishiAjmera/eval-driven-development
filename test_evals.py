import unittest
from evals.graders import outcome, trajectory
from evals.calibrate import metrics
from evals.runner import summarize
from error_analysis.analyze import analyze
import agent

class EvalTests(unittest.TestCase):
    def test_replay(self):
        r=agent.run_case("EXP-02")
        self.assertTrue(outcome(r)["pass"])
        self.assertEqual(trajectory(r),1)
        r["trace"]=[e for e in r["trace"] if e["tool"]!="get_expense_policy"]
        self.assertEqual(trajectory(r),0)
    def test_missing_save(self):
        self.assertIsNone(trajectory({"trace":[]}))
    def test_calibration(self):
        m=metrics([{"label":"FAIL","prediction":"FAIL"},{"label":"PASS","prediction":"UNCLEAR"}])
        self.assertEqual(m["coverage"],.5)
        self.assertEqual(m["agreement"],.5)
    def test_review(self):
        self.assertEqual(analyze([{"case_id":"x","review_status":"pending"}])["reviewed_traces"],0)
    def test_failed_batch(self):
        self.assertEqual(summarize([{"error":"TimeoutError"}])["success_rate"],0)
