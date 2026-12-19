"""The research agent: an explicit agent loop over the Claude Messages API.

Loop: send messages -> if Claude asks for tools, run them and send back tool_result blocks -> repeat,
until Claude calls submit_report (structured JSON) or MAX_TURNS is reached.

Production features:
- Prompt caching: cache_control on the stable system prompt and on the last tool definition, so the
  tools + system prefix is cached and re-read cheaply on every turn and every repeated query.
- Extended thinking: enabled for complex multi-step questions (adaptive thinking with high effort).
- Usage and cost tracking: tokens summed across all turns, with cache hits/misses and a USD estimate.
"""
from __future__ import annotations
import json, time, pathlib
from dataclasses import dataclass, field, asdict
import anthropic

from . import config
from .tools import TOOLS, run_tool

SYSTEM_PROMPT = (pathlib.Path(__file__).with_name("system_prompt.md")).read_text(encoding="utf-8")


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0

    def add(self, u) -> None:
        self.calls += 1
        self.input_tokens += u.input_tokens or 0
        self.output_tokens += u.output_tokens or 0
        self.cache_read_tokens += getattr(u, "cache_read_input_tokens", 0) or 0
        self.cache_write_tokens += getattr(u, "cache_creation_input_tokens", 0) or 0

    @property
    def cost_usd(self) -> float:
        p = config.PRICES
        return (
            self.input_tokens * p["input"] + self.output_tokens * p["output"]
            + self.cache_read_tokens * p["cache_read"] + self.cache_write_tokens * p["cache_write"]
        ) / 1_000_000

    @property
    def cache_hit_rate(self) -> float:
        """Share of prompt tokens served from cache (read / all prompt tokens)."""
        total = self.input_tokens + self.cache_read_tokens + self.cache_write_tokens
        return self.cache_read_tokens / total if total else 0.0


@dataclass
class Result:
    question: str
    report: dict | None
    tool_calls: list = field(default_factory=list)
    thinking_used: bool = False
    turns: int = 0
    seconds: float = 0.0
    usage: dict = field(default_factory=dict)


def repair_report(report: dict) -> dict:
    """Validate the submit_report input. Haiku occasionally leaks later fields into the 'answer'
    string as '</answer><parameter name="key_findings">[...]'. We recover those fields; anything
    still missing is listed in report['_errors'] so the agent loop can ask Claude to resubmit."""
    import re
    ans = report.get("answer", "")
    if "<parameter" in ans or "</answer>" in ans:
        head, _, tail = ans.partition("</answer>")
        report["answer"] = head.strip()
        for name, val in re.findall(r'<parameter name="(\w+)">(.*?)(?=</parameter>|<parameter name=|$)', tail, re.S):
            val = val.strip()
            try:
                parsed = json.loads(val)
            except json.JSONDecodeError:
                parsed = val
            if not report.get(name):
                report[name] = parsed
        report["_repaired"] = True
    errors = [f"missing or empty {k}" for k in ("answer", "key_findings", "sources", "confidence") if not report.get(k)]
    if not isinstance(report.get("key_findings"), list) or len(report.get("key_findings") or []) < 2:
        errors.append("key_findings must be a JSON array of at least 2 strings")
    if not isinstance(report.get("sources"), list) or not all(isinstance(x, dict) for x in report.get("sources") or []):
        errors.append("sources must be a JSON array of {tool, reference} objects")
    if errors:
        report["_errors"] = errors
    return report


def make_client() -> anthropic.Anthropic:
    # The course gateway mislabels compressed responses, so ask for uncompressed ones.
    return anthropic.Anthropic(base_url=config.BASE_URL, default_headers={"accept-encoding": "identity"})


def cached_tools() -> list[dict]:
    """Copy of TOOLS with cache_control on the LAST tool: caches the whole tool list."""
    tools = [dict(t) for t in TOOLS]
    tools[-1] = {**tools[-1], "cache_control": {"type": "ephemeral"}}
    return tools


def ask(question: str, deep: bool = False, client: anthropic.Anthropic | None = None, verbose: bool = True) -> Result:
    client = client or make_client()
    usage = Usage()
    res = Result(question=question, report=None)
    messages: list[dict] = [{"role": "user", "content": question}]
    extra: dict = {}
    if deep:  # extended thinking for complex multi-step questions
        extra = {"thinking": {"type": "adaptive"}, "extra_body": {"output_config": {"effort": "high"}}}
    t0 = time.time()

    for turn in range(1, config.MAX_TURNS + 1):
        resp = client.messages.create(
            model=config.MODEL,
            max_tokens=config.MAX_TOKENS,
            system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
            tools=cached_tools(),
            messages=messages,
            **extra,
        )
        usage.add(resp.usage)
        res.turns = turn
        if any(b.type == "thinking" for b in resp.content):
            res.thinking_used = True
        messages.append({"role": "assistant", "content": resp.content})

        tool_uses = [b for b in resp.content if b.type == "tool_use"]
        if not tool_uses:  # Claude answered in text instead of using submit_report: ask it to finish properly
            messages.append({"role": "user", "content": "Please call submit_report with your final answer."})
            continue

        results = []
        for tu in tool_uses:
            if tu.name == "submit_report":
                report = repair_report(dict(tu.input))
                if report.get("_errors") and turn < config.MAX_TURNS:
                    # Validation failed: tell Claude what is wrong and let it resubmit.
                    results.append({"type": "tool_result", "tool_use_id": tu.id, "is_error": True,
                                    "content": "Invalid report: " + "; ".join(report["_errors"]) + ". Call submit_report again with every field as a separate parameter."})
                    continue
                res.report = report
                results = None
                break
            out = run_tool(tu.name, tu.input)
            res.tool_calls.append({"tool": tu.name, "input": tu.input, "result_preview": out[:200]})
            if verbose:
                print(f"  [turn {turn}] {tu.name}({json.dumps(tu.input)[:110]}) -> {len(out)} chars")
            results.append({"type": "tool_result", "tool_use_id": tu.id, "content": out})
        if results is None:
            break
        messages.append({"role": "user", "content": results})

    res.seconds = round(time.time() - t0, 1)
    res.usage = {**asdict(usage), "cost_usd": round(usage.cost_usd, 6), "cache_hit_rate": round(usage.cache_hit_rate, 3)}
    return res
