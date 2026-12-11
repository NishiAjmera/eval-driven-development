# Eval-driven development: Expense Triage Agent

A small, live Gemini agent for a Finance team. Give it an expense claim ID. Gemini chooses which tools to call, reconciles receipt evidence, card charges and policy, and writes a recommendation to a local mock API. Finance still makes the decision. Nothing here can approve or pay an expense.

## Run live with your own key

Requires Python 3.11+ and a Gemini Developer API key. No packages are needed for Gemini or the UI.

```sh
git clone https://github.com/NishiAjmera/eval-driven-development.git
cd eval-driven-development
cp .env.example .env
```

Open `.env` locally and fill in `GEMINI_API_KEY`. If your project uses a different available model, set `GEMINI_MODEL` to its model ID. Don't paste credentials into the browser, a trace, a chat, or version control.

```sh
python3 agent.py run --mode gemini --case EXP-02
python3 agent.py serve
```

Open **http://127.0.0.1:8765**, pick **Live Gemini** and **EXP-02 · Split hotel payment**, then choose **Triage claim**. The UI defaults to **Scripted replay** so attendees can follow along without a key. A missing key or live API error never silently falls back to replay.

The live agent sends the selected synthetic claim data to Gemini. V0 uses receipt text to keep the demo focused on agent decisions rather than OCR. No real receipts or customer data are included.

## Tools and workflow

| Tool | What it does |
| --- | --- |
| `get_claim` | Returns submitted amount, business purpose, expense date, receipt ID and receipt text. |
| `find_card_transactions` | Returns matching candidates and distinguishes a current, stale or unavailable feed. |
| `get_expense_policy` | Returns the toy UK travel policy for the claim. |
| `save_review_recommendation` | Records one triage decision, the supported amount, evidence references and a reviewer note. |

The grader fetches the saved record separately from the model response. The expected labels never enter the model’s input or the mock tool results. Each run gets its own loopback HTTP mock and isolated state; the review record lasts for that run. Use `--out runs/file.json` to keep the full result.

## Fixtures and first experiment

The nine synthetic claims in [cases.json](cases.json) include an ordinary meal, a split payment, a stale feed, unavailable lookup, a policy limit, a personal extra, and cases that catch blanket escalation. The four validation cases are a teaching holdout: don't tune against them before the compare.

```sh
python3 agent.py run --case EXP-03
python3 agent.py compare --out runs/replay.json
python3 agent.py compare --mode gemini --split validation --out runs/live-validation.json
python3 -m unittest -v
```

Replay uses scripted decisions, **not model output**. Replay V0 passes 7/9; candidate passes 9/9. Live model results can vary. The candidate has both an explicit instruction and a server-side guard; if you want to attribute the improvement, test those changes separately.

## Optional: Langfuse tracing

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Add `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and the project’s `LANGFUSE_BASE_URL` to `.env`, then run:

```sh
python agent.py run --mode gemini --case EXP-02 --langfuse --out runs/live.json
```

The agent span includes the saved record; child observations show each Gemini generation and Finance tool call. Code scores are attached to the trace. Enable the **Upload to Langfuse** checkbox for the browser demo. Optional LLM-judge and human-review instructions are in [WORKSHOP.md](WORKSHOP.md).

This is a POC, not production finance software: the mock uses a single policy, one currency, synthetic data, and no live credentialed expense system. [Original teaching inspiration: OpenAI Cookbook](https://developers.openai.com/cookbook/examples/partners/eval_driven_system_design/receipt_inspection).
