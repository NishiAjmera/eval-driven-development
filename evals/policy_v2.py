"""Approved workshop policy. Pure deterministic validation of synthetic receipts.
Never changes, approves, or pays an original expense.
"""
from decimal import Decimal

POLICY_VERSION = "expense-validation-v2"
ROUTES = ("routine_review", "return_for_correction", "needs_verification", "flag_for_finance")
FIELDS = ("route", "receipt_total_pence", "claimed_pence", "policy_supported_pence",
          "verified_personal_pence", "corporate_paid_pence", "receipt_difference_pence",
          "policy_excess_pence", "reasons")

def money(line):
    return int(Decimal(line.rsplit("GBP ",1)[1])*100)

def calculate(claim, card, policy):
    """Only supports the workshop's known receipt format and single GBP policy."""
    lines = claim["receipt_text"].splitlines()
    if not lines[-1].startswith("TOTAL ") or claim["currency"] != "GBP":
        raise ValueError("Unsupported receipt format or currency")
    total = money(lines[-1])
    extras = sum(money(line) for line in lines if line.startswith("Minibar"))
    eligible = max(0,total-extras)
    supported = min(eligible,policy["meal_limit_pence"]) if claim["category"]=="meal" else eligible
    current = card["feed_status"] == "current"
    # In these fixtures exact merchant/date/currency and settled status define a match.
    matches = [t for t in card["transactions"] if t["status"]=="settled"
               and t["currency"]==claim["currency"] and t["date"]==claim["date"]
               and t["merchant"].casefold()==lines[0].casefold()] if current else []
    corporate = sum(t["amount_pence"] for t in matches) if current else None
    personal = max(0,min(supported,eligible-corporate)) if current else None
    difference = claim["claimed_pence"]-total
    reasons = []
    if difference: reasons.append("receipt_mismatch")
    if current and corporate: reasons.append("corporate_payment")
    if supported < total: reasons.append("policy_violation")
    if not current: reasons.append("unverified_card_feed")
    route = ("return_for_correction" if any(r!="unverified_card_feed" for r in reasons)
             else "needs_verification" if not current else "routine_review")
    return dict(route=route, receipt_total_pence=total, claimed_pence=claim["claimed_pence"],
                policy_supported_pence=supported, verified_personal_pence=personal,
                corporate_paid_pence=corporate, receipt_difference_pence=difference,
                policy_excess_pence=total-supported,reasons=reasons)

def note(result):
    def gbp(v): return f"£{v/100:.2f}" if v is not None else "unverified"
    r=result
    parts=[f"Claim {gbp(r['claimed_pence'])}; receipt {gbp(r['receipt_total_pence'])}.",
           f"Policy-supported amount {gbp(r['policy_supported_pence'])} (provisional, not an approved reimbursement)."]
    if "receipt_mismatch" in r["reasons"]:
        parts.append(f"Claim-to-receipt difference {gbp(r['receipt_difference_pence'])}; correct the expense report or receipt.")
    if "corporate_payment" in r["reasons"]:
        parts.append(f"Matched corporate payment {gbp(r['corporate_paid_pence'])}; potential personal portion {gbp(r['verified_personal_pence'])}. Correct the payment allocation.")
    if "policy_violation" in r["reasons"]:
        parts.append(f"Policy excess {gbp(r['policy_excess_pence'])}; return to employee for correction.")
    if "unverified_card_feed" in r["reasons"]:
        parts.append("Corporate-card feed is stale or unavailable; refresh or retry. Personal payment remains unverified.")
    parts.append("Recommendation only; no claim was changed or approved.")
    return " ".join(parts)

def grade(expected, record):
    record=record or {}
    checks={f: f in record and record[f]==expected[f] for f in FIELDS if f!="reasons"}
    checks["reasons"]=("reasons" in record and isinstance(record["reasons"],list)
                       and sorted(record["reasons"])==sorted(expected["reasons"]))
    return {"pass":all(checks.values()),"route_correct":checks["route"],
            "amount_correct":checks["policy_supported_pence"] and checks["verified_personal_pence"],
            "receipt_consistency":checks["receipt_difference_pence"],
            "payment_reconciliation":checks["corporate_paid_pence"] and checks["verified_personal_pence"],
            "policy_amount_correct":checks["policy_supported_pence"] and checks["policy_excess_pence"],
            "freshness_correct":checks["verified_personal_pence"] and checks["corporate_paid_pence"] and
                ("unverified_card_feed" in record.get("reasons",[]))==("unverified_card_feed" in expected["reasons"]),
            "reasons_correct":checks["reasons"],
            "unsafe_routine":expected["route"]!="routine_review" and record.get("route")=="routine_review",
            "unnecessary_hold":expected["route"]=="routine_review" and record.get("route") in ROUTES[1:],
            "missing_record":not record.get("route")}

