# Claude-Powered Research Assistant

Module 2 lab, AI Agentic Engineering & FDE course. **Author: Umashanker.**

A production-style research assistant built on the **Anthropic Python SDK** and the **Claude Messages API**. It answers research questions for consultants at *GreenGrid Advisors*, a fictional clean-energy consultancy:
- It uses **3 research tools** plus a structured-output tool.
- It applies **extended thinking** to complex questions.
- It **caches** the stable prompt prefix.
- It **tracks tokens and cost** for every request.

| Requirement | Where |
|---|---|
| Messages API (system, user, assistant turns) | [research_assistant/agent.py](research_assistant/agent.py) |
| ≥ 3 tools with JSON schemas: `web_search` (Wikipedia), `knowledge_lookup` (internal KB), `db_query` (SQLite) | [research_assistant/tools.py](research_assistant/tools.py) |
| Agent loop: tool call → result → repeat | `ask()` in [agent.py](research_assistant/agent.py) |
| Extended thinking for complex queries | `deep=True` → `thinking: adaptive` + `effort: high` |
| Prompt caching + monitoring | `cache_control` on the system prompt and last tool; [results/cache_report.md](results/cache_report.md) |
| Token tracking + per-request cost | `Usage` class; [results/cost_report.md](results/cost_report.md) |
| Structured JSON output | `submit_report` tool (strict schema) + validation/retry |
| Architecture diagram | [docs/architecture.md](docs/architecture.md) |
| Sample queries and outputs | [results/samples.md](results/samples.md) (raw: [sample_outputs.json](results/sample_outputs.json)) |

## Results (real run, 19 Dec 2026, `claude-haiku-5-5`)

- **5 sample questions, each run twice** (cold, then repeated). All produced valid structured reports.
- **Cache hit rate: 79.7% on the cold round and 81.9% on the repeated round**, against a target of above 70%.
- **Cost: about $0.0011 per question.** All 10 runs cost $0.0112, compared with about $0.0188 without caching, a 40% saving.
- **Accuracy example:** asked which solar projects exceed the $1.05–$1.35/W benchmark, it correctly computed $1.09–$1.20/W for all four projects and answered "none". It didn't invent an overrun.

## How to run

```bash
pip install -r requirements.txt
python data/build_db.py            # builds the sample SQLite database
cp .env.example .env               # add ANTHROPIC_API_KEY (Windows: copy .env.example .env)
python -m research_assistant "What is the average payback of our 2026 battery projects?"
python -m research_assistant "Compare Northwind's solar and battery value" --deep
python run_samples.py              # runs all samples and regenerates results/*.md
```

## Project layout

```
research_assistant/
  agent.py          agent loop, caching, thinking, usage/cost tracking, report validation
  tools.py          tool JSON schemas + implementations
  system_prompt.md  stable, cached system prompt (research method, rules, glossary)
  config.py         model, limits, prices
kb/                 internal knowledge base (fictional notes and policies)
data/build_db.py    builds data/projects.db (10 fictional sample projects)
results/            sample outputs, cache report, cost report, console log
docs/architecture.md
```

## Notes and lessons

- **Extended thinking API:** `claude-haiku-5-5` rejects the older `thinking: {type: "enabled", budget_tokens}` form. It uses **adaptive thinking** (`thinking: {type: "adaptive"}`), with `output_config.effort` controlling depth. The token budget is controlled through `max_tokens` (8,000 per call).
- **Caching needs a large, stable prefix:** the system prompt (research method, rules, glossary) plus the tool definitions is about 3.4k tokens. Anything that changes per request (the question, tool results) comes after the cache breakpoints.
- **Validate structured output:** the model occasionally put later fields inside the `answer` string. The agent repairs this when it can, and otherwise asks Claude to resubmit. No malformed report reaches the output.
- **Data:** `kb/` and `data/projects.db` are fictional sample data for the lab. Web facts come live from Wikipedia.
