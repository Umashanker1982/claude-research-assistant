"""Settings and prices. Values come from environment variables (.env) with safe defaults."""
import os
from dotenv import load_dotenv

load_dotenv()

MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")
BASE_URL = os.environ.get("ANTHROPIC_BASE_URL") or None  # optional gateway; None = api.anthropic.com
MAX_TURNS = 8            # hard cap on agent-loop iterations per question
MAX_TOKENS = 8000        # per Claude call (includes thinking)

# USD per million tokens, Claude Haiku 5.5, prompts up to 100K tokens (Anthropic pricing page, Dec 2026).
PRICES = {
    "input": float(os.environ.get("PRICE_INPUT", 0.10)),
    "output": float(os.environ.get("PRICE_OUTPUT", 0.50)),
    "cache_write": float(os.environ.get("PRICE_CACHE_WRITE", 0.125)),
    "cache_read": float(os.environ.get("PRICE_CACHE_READ", 0.01)),
}
