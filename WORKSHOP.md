# Presenter run of show

**0–8 minutes: working POC.** Open EXP-01, then EXP-02 in Live Gemini (or explicitly labeled Replay). Ask Finance if it would use the recommendation. Show the happy path first. EXP-02 claims £180; its mock ledger shows £120 settled on the corporate card. Finance should investigate the overclaim; the supported personal amount is £60.

**8–20: label before grading.** Run V0 on EXP-03. It is the same claim with a stale card-feed snapshot. Empty is not verified absence. Ask the audience what they would do first and what evidence is missing. Reveal the saved record, then the tool trajectory and human label. In Live Gemini, V0 may already handle this case correctly; use Replay for the reproducible V0 failure instead of presenting the failure as something every model does.

**20–30: connect to the business.** Count unsafe routine recommendations and unnecessary holds separately. In a pilot, also measure reviewer minutes per claim, time waiting for evidence, and model/tool cost. Toy audit comparison per 1,000 cases with 50 needing audit: A misses 2 and unnecessarily flags 18; B misses 8 and unnecessarily flags 12. At £2 per audit and £30 per miss, A costs £192 and B £348 before agent costs. Both are 98% accurate. These are illustrations, not observed Finance costs. The demo's three routes include a recheck path, so report its volume and delay separately in a real pilot.

**30–45: improve and rerun.** Compare the same cases under V0 and candidate. Hold EXP-06 to EXP-09 back until assessment. The fresh-no-match case guards against 'escalate everything'. Keep a replay run open as backup.

## Use Codex to turn trace notes into evals

Export one run with `python3 agent.py compare --split development --out runs/dev.json`. First have people write short notes against the tool evidence. In the checkout, give Codex this prompt:

> Read runs/dev.json and our notes. Use the tool outputs and independently fetched review records, not the agent's claims. Group failures by first observable cause and cite case IDs. Propose one deterministic regression test and one qualitative judge criterion. Include a counterexample that would fail if we held all claims. Do not edit cases marked validation or change fixture labels. Show your proposals before changing code.

Do not send real receipts, account records or keys to a coding agent. Finance owns the label. The coding agent proposes patterns and tests, not review policy.

## Codify two different things

- **Deterministic:** does the stored review record match the expected route and supported amount? Report unsafe routine and unnecessary holds separately.
- **Evidence-quality judge:** on the `expense-triage` observation, give the judge the review note, route, and relevant card tool result. Score pass only if the note accurately distinguishes verified no match from unavailable/stale evidence, and does not claim a supported amount when verification is pending. Return pass/fail plus a brief evidence quote. Do not use this judge to decide whether the route or amount is correct.
- **Human review:** hand-label the note and the expected route for EXP-02, EXP-03, EXP-06 and EXP-07. Compare judge misses and false alarms separately on more examples before trusting it. In Langfuse, use manual scores on those traces and your project's LLM evaluator with the rubric above. The repo includes no provider keys or preconfigured online judge.
