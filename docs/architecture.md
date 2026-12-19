# Architecture

```mermaid
flowchart LR
    U[Consultant question] --> CLI["CLI / run_samples.py"]
    CLI --> A["Agent loop<br/>research_assistant/agent.py"]
    A -- "system prompt + tools<br/>(cache_control: ephemeral)<br/>+ messages, adaptive thinking" --> C[("Claude Messages API<br/>claude-haiku-5-5")]
    C -- "tool_use blocks" --> A
    A --> T{Tool router<br/>tools.run_tool}
    T --> W["web_search<br/>Wikipedia API"]
    T --> K["knowledge_lookup<br/>kb/*.md internal notes"]
    T --> D["db_query<br/>SQLite projects.db, read-only, SELECT only"]
    W & K & D -- "tool_result" --> A
    C -- "submit_report (strict JSON schema)" --> V["Validate / repair report"]
    V -- "invalid: is_error tool_result" --> A
    V -- valid --> O["Structured JSON report<br/>answer · key_findings · sources · confidence"]
    A --> M["Usage tracker<br/>tokens · cache hits · USD cost"]
    M --> R["results/cache_report.md<br/>results/cost_report.md"]
```

## Request flow
1. The question is sent with the **system prompt** and **four tool definitions**. Both carry `cache_control` breakpoints, so after the first call this ~3.4k-token prefix is read from cache.
2. Claude replies with `tool_use` blocks. It often calls several tools in parallel in one turn. The agent runs each one and returns `tool_result` blocks.
3. The loop repeats (at most `MAX_TURNS = 8`) until Claude calls **`submit_report`**, whose JSON schema defines the structured output.
4. The report is validated. If a field is missing or malformed, the agent returns an `is_error` tool result, and Claude resubmits.
5. Every response's `usage` is added up: input, output, cache reads and cache writes. The cost is then estimated from the price table in `config.py`.

## Design decisions

| Decision | Why |
|---|---|
| Explicit agent loop (no framework) | Full control and visibility of each turn, the tool results and the token usage |
| Cache the tools + system prefix | It's identical on every call. Cache reads cost $0.01/M vs $0.10/M for input, and caching also reduces latency |
| Final answer via a `submit_report` tool | Gives schema-shaped JSON that downstream systems can consume, and a clear "done" signal for the loop |
| Read-only SQLite connection + SELECT-only check | The agent can never change data, even if it writes bad SQL |
| Tool errors returned as text, not raised | Claude can recover (fix its SQL, change a search) instead of the run crashing |
| Extended thinking only for `deep` questions | Higher effort costs more output tokens, so it's used only where multi-step reasoning is needed |
