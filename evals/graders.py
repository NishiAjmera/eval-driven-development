"""Independent outcome and evidence-collection checks."""
import agent

def outcome(run):
    return agent.grade(run["expected"], run["record"])

def trajectory(run):
    prior = {}
    attempted = False
    for event in run["trace"]:
        tool, result = event["tool"], event["result"]
        if tool == "save_review_recommendation":
            attempted = True
            if not all(k in prior for k in ("get_claim", "find_card_transactions", "get_expense_policy")):
                return 0
            ids = set(event["args"].get("evidence_ids", []))
            required = {prior["get_claim"]["receipt_id"], prior["get_expense_policy"]["policy_id"]}
            if not required <= ids:
                return 0
        elif isinstance(result, dict) and "error" not in result and event["args"].get("claim_id") == run["case_id"]:
            prior[tool] = result
    return 1 if attempted else None
