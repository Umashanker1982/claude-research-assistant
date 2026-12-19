"""Runs the sample research queries twice (cold, then repeated) and writes:
results/sample_outputs.json, results/samples.md, results/cache_report.md, results/cost_report.md
"""
import json, pathlib, datetime
from research_assistant.agent import ask, make_client
from research_assistant import config

QUERIES = [
    {"q": "What is the average payback in years of our 2026 battery projects, and why does GreenGrid prefer LFP chemistry?", "deep": False},
    {"q": "How do our heat pump projects perform in cold climates, and what is the public explanation for why heat pump efficiency drops as it gets colder?", "deep": False},
    {"q": "Which GreenGrid solar projects cost more per watt than our internal procurement benchmark, and by how much?", "deep": True},
    {"q": "What is net metering, and does our client FAQ say when a client should add a battery to solar?", "deep": False},
    {"q": "Northwind Supply has both solar and battery projects with us. Compare their cost per kW, annual savings and simple payback, and recommend which technology delivered better value, considering our internal battery guidance.", "deep": True},
]

def main():
    out = pathlib.Path("results"); out.mkdir(exist_ok=True)
    client = make_client()
    runs = []
    for rnd in ("cold", "repeat"):
        for item in QUERIES:
            print(f"\n[{rnd}] {item['q'][:90]}  (deep={item['deep']})")
            r = ask(item["q"], deep=item["deep"], client=client)
            runs.append({"round": rnd, "deep": item["deep"], **r.__dict__})
    (out / "sample_outputs.json").write_text(json.dumps(runs, indent=2, default=str))

    # Sample outputs (cold round)
    md = ["# Sample queries and outputs", "", f"Model: `{config.MODEL}`. Run on {datetime.date.today()}.", ""]
    for r in [x for x in runs if x["round"] == "cold"]:
        rep = r["report"] or {}
        md += [f"## Q: {r['question']}", "", f"*Extended thinking requested: {r['deep']} · tools called: {', '.join(c['tool'] for c in r['tool_calls'])} · turns: {r['turns']} · {r['seconds']} s*", "",
               "**Answer:** " + str(rep.get("answer", "")), "", "**Key findings:**"] + [f"- {k}" for k in rep.get("key_findings", [])] + [
               "", "**Sources:**"] + [f"- `{s.get('tool')}`: {s.get('reference')}" for s in rep.get("sources", [])] + [
               "", f"**Confidence:** {rep.get('confidence')}", "", "<details><summary>Raw JSON</summary>", "", "```json", json.dumps(rep, indent=2), "```", "</details>", ""]
    (out / "samples.md").write_text("\n".join(md))

    # Cache + cost reports
    def agg(rows):
        keys = ["calls", "input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens"]
        a = {k: sum(r["usage"][k] for r in rows) for k in keys}
        prompt = a["input_tokens"] + a["cache_read_tokens"] + a["cache_write_tokens"]
        a["hit_rate"] = a["cache_read_tokens"] / prompt if prompt else 0
        a["cost"] = sum(r["usage"]["cost_usd"] for r in rows)
        p = config.PRICES
        a["cost_no_cache"] = (prompt * p["input"] + a["output_tokens"] * p["output"]) / 1e6
        return a

    cold = agg([r for r in runs if r["round"] == "cold"]); rep_ = agg([r for r in runs if r["round"] == "repeat"]); tot = agg(runs)
    c = ["# Cache performance", "",
         "Cache breakpoints: the system prompt and the last tool definition (`cache_control: ephemeral`), so the whole tools + system prefix is cached.", "",
         "Hit rate = cache_read_tokens / (input_tokens + cache_read_tokens + cache_write_tokens).", "",
         "| Round | Claude calls | Uncached input | Cache writes | Cache reads | Hit rate |", "|---|---|---|---|---|---|"]
    for name, a in (("Cold (first run)", cold), ("Repeated queries", rep_), ("Total", tot)):
        c.append(f"| {name} | {a['calls']} | {a['input_tokens']:,} | {a['cache_write_tokens']:,} | {a['cache_read_tokens']:,} | **{a['hit_rate']:.1%}** |")
    c += ["", "## Per query", "", "| Round | Query | Calls | Cache reads | Cache writes | Hit rate |", "|---|---|---|---|---|---|"]
    for r in runs:
        u = r["usage"]; c.append(f"| {r['round']} | {r['question'][:60]}… | {u['calls']} | {u['cache_read_tokens']:,} | {u['cache_write_tokens']:,} | {u['cache_hit_rate']:.1%} |")
    (out / "cache_report.md").write_text("\n".join(c) + "\n")

    p = config.PRICES
    k = ["# Cost analysis", "", f"Prices used (USD per million tokens, {config.MODEL}, prompts ≤100K): input ${p['input']}, output ${p['output']}, cache write ${p['cache_write']}, cache read ${p['cache_read']}.", "",
         "## Per query", "", "| Round | Query | Thinking | Turns | Input | Output | Cache read | Cost (USD) |", "|---|---|---|---|---|---|---|---|"]
    for r in runs:
        u = r["usage"]; k.append(f"| {r['round']} | {r['question'][:55]}… | {r['deep']} | {r['turns']} | {u['input_tokens']:,} | {u['output_tokens']:,} | {u['cache_read_tokens']:,} | ${u['cost_usd']:.5f} |")
    k += ["", "## Aggregate", "", "| | Cost (USD) |", "|---|---|",
          f"| Cold round (5 queries) | ${cold['cost']:.5f} |", f"| Repeated round (5 queries) | ${rep_['cost']:.5f} |",
          f"| All 10 runs | ${tot['cost']:.5f} |", f"| All 10 runs if caching were off (estimate) | ${tot['cost_no_cache']:.5f} |",
          f"| Average per query | ${tot['cost']/len(runs):.5f} |", f"| Projected 10,000 queries/month | ${tot['cost']/len(runs)*10000:,.2f} |", ""]
    (out / "cost_report.md").write_text("\n".join(k))
    print(f"\nHit rate: cold {cold['hit_rate']:.1%}, repeated {rep_['hit_rate']:.1%}. Total cost ${tot['cost']:.4f}")

if __name__ == "__main__":
    main()
