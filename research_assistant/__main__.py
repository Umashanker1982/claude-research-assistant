"""Command line: python -m research_assistant "your question" [--deep]"""
import json, sys
from .agent import ask

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--deep"]
    if not args:
        sys.exit('Usage: python -m research_assistant "question" [--deep]')
    r = ask(" ".join(args), deep="--deep" in sys.argv)
    print(json.dumps(r.report, indent=2))
    print(f"\nTools: {[c['tool'] for c in r.tool_calls]} | thinking: {r.thinking_used} | turns: {r.turns} | {r.seconds}s")
    print(f"Usage: {r.usage}")
