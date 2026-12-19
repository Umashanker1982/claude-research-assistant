"""The four tools the research assistant can call.

Each tool has a JSON schema (sent to Claude) and a Python function (run by us).
1. web_search        - public web knowledge via the Wikipedia API
2. knowledge_lookup  - internal research notes in kb/*.md
3. db_query          - read-only SQL over the internal projects database (SQLite)
4. submit_report     - structured JSON output; Claude calls it once to finish
"""
import json, re, sqlite3, pathlib
import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
KB_DIR = ROOT / "kb"
DB_PATH = ROOT / "data" / "projects.db"
UA = {"User-Agent": "greengrid-research-assistant-lab/1.0 (course project)"}

TOOLS = [
    {
        "name": "web_search",
        "description": "Search public encyclopedic knowledge (Wikipedia) for background facts, definitions and general statistics. Returns the top article titles with a short summary of each. Use for general/public facts, not for GreenGrid's own data.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search terms, e.g. 'lithium iron phosphate battery'"},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 3, "default": 2},
            },
            "required": ["query"],
        },
    },
    {
        "name": "knowledge_lookup",
        "description": "Search GreenGrid Advisors' internal knowledge base (field notes, policies, client FAQ). Returns matching lines with their source file. Use for internal guidance, rules of thumb, policies and lessons from past projects.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Keywords, e.g. 'heat pump cold climate COP'"}},
            "required": ["query"],
        },
    },
    {
        "name": "db_query",
        "description": (
            "Run ONE read-only SQLite SELECT on the internal projects database. "
            "Table projects(id INTEGER, client TEXT, technology TEXT one of 'solar','battery','heat_pump', country TEXT, "
            "capacity_kw REAL, installed_cost_usd REAL, year INTEGER, annual_savings_usd REAL). "
            "Use for numbers about GreenGrid's own projects (costs, counts, averages, payback = installed_cost_usd / annual_savings_usd)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"sql": {"type": "string", "description": "A single SELECT statement"}},
            "required": ["sql"],
        },
    },
    {
        "name": "submit_report",
        "description": "Submit the final research answer as structured JSON. Call this exactly once, when you have enough evidence.",
        "strict": True,  # structured outputs: the API guarantees the input matches this schema
        "input_schema": {
            "type": "object",
            "properties": {
                "answer": {"type": "string", "description": "Direct answer, 2-6 sentences"},
                "key_findings": {"type": "array", "items": {"type": "string"}},
                "sources": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "tool": {"type": "string", "enum": ["web_search", "knowledge_lookup", "db_query"]},
                            "reference": {"type": "string", "description": "Article title, KB file name, or SQL used"},
                        },
                        "required": ["tool", "reference"],
                        "additionalProperties": False,
                    },
                },
                "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
            },
            "required": ["answer", "key_findings", "sources", "confidence"],
            "additionalProperties": False,
        },
    },
]


def web_search(query: str, max_results: int = 2) -> str:
    max_results = max(1, min(int(max_results or 2), 3))
    r = requests.get(
        "https://en.wikipedia.org/w/api.php",
        params={"action": "query", "list": "search", "srsearch": query, "format": "json", "srlimit": max_results},
        headers=UA, timeout=15,
    )
    hits = r.json().get("query", {}).get("search", [])
    out = []
    for h in hits:
        s = requests.get(
            "https://en.wikipedia.org/api/rest_v1/page/summary/" + h["title"].replace(" ", "_"), headers=UA, timeout=15
        ).json()
        out.append({"title": h["title"], "summary": s.get("extract", "")[:900]})
    return json.dumps(out) if out else "No results."


def knowledge_lookup(query: str) -> str:
    words = [w for w in re.findall(r"[a-z0-9\-]+", query.lower()) if len(w) > 2]
    scored = []
    for f in sorted(KB_DIR.glob("*.md")):
        for line in f.read_text(encoding="utf-8").splitlines():
            score = sum(w in line.lower() for w in words)
            if score:
                scored.append((score, f.name, line.strip("- ").strip()))
    scored.sort(key=lambda x: -x[0])
    return json.dumps([{"file": f, "text": t} for _, f, t in scored[:6]]) if scored else "No internal notes matched."


def db_query(sql: str) -> str:
    s = sql.strip().rstrip(";")
    if not re.match(r"(?is)^\s*select\b", s) or ";" in s:
        return "Rejected: only a single SELECT statement is allowed."
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)  # read-only connection
    try:
        cur = con.execute(s)
        cols = [c[0] for c in cur.description]
        rows = cur.fetchmany(50)
        return json.dumps({"columns": cols, "rows": rows})
    except sqlite3.Error as e:
        return f"SQL error: {e}"
    finally:
        con.close()


HANDLERS = {"web_search": web_search, "knowledge_lookup": knowledge_lookup, "db_query": db_query}


def run_tool(name: str, args: dict) -> str:
    try:
        return HANDLERS[name](**args)
    except Exception as e:  # a tool error is returned to Claude, not raised
        return f"Tool error: {type(e).__name__}: {e}"
