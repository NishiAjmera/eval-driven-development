# Approved expense validation policy — v2

The domain reviewer requested:
- Mention the policy-supported amount even if card evidence is stale or unavailable.
- Return payment discrepancies to the employee for correction, rather than changing the report.
- Claim amount must equal receipt amount.
- Return policy violations to the employee for correction.

## Explicit implementation decisions
All amounts use integer GBP pence. Policy-supported amount is the eligible receipt total before corporate payment reconciliation; it is not an approved reimbursement. Verified personal portion is null if the card feed is not current. Current settled matching corporate charges are reported separately. Exact merchant/date/currency matching is a deliberately simplified fixture assumption. No actual payment proof is asserted. For current evidence the personal portion is the smaller of policy-supported amount and nonnegative eligible receipt less corporate payment. Policy excess is receipt total minus policy-supported amount. Claim difference is signed claim minus receipt.

A known correction takes precedence over external verification if both exist; report all reasons. Otherwise stale/unavailable evidence requires verification. Matching settled corporate payment requires employee correction in this toy dataset because the expense report contains no separate payment allocation field. The employee must correct the allocation or supporting documentation, not necessarily reduce the gross receipt amount. Ambiguous real-world transactions would need Finance review; this limited fixture set does not exercise that path.

No claim is changed, approved or paid. The route is a saved recommendation, not a real employee notification.

## Ground truth
Original cases.json and datasets/expanded_cases.json remain unchanged. datasets/policy_v2_cases.json defines independently authored expected fields for the same 25 inputs under the new policy. This is a new contract, not a retroactive improvement in old scores. Review assumptions before using outside the workshop.
