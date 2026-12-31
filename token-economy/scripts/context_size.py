"""Print the context size and model of the current Claude Code session."""
import json
import os
import sys
from pathlib import Path

FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def last_context(transcript):
    """Return (tokens, model) of the last main-chat answer, or None."""
    result = None
    with open(transcript, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if not isinstance(entry, dict) or entry.get("type") != "assistant" or entry.get("isSidechain"):
                continue
            message = entry.get("message") or {}
            usage = message.get("usage") or {}
            total = sum(usage.get(field) or 0 for field in FIELDS)
            if total:
                result = total, message.get("model", "unknown")
    return result


def main():
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not session:
        sys.exit("CLAUDE_CODE_SESSION_ID is not set: run this from inside a Claude Code session")
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    transcript = next(home.glob(f"projects/*/{session}.jsonl"), None)
    found = last_context(transcript) if transcript else None
    if not found:
        sys.exit("no usage found for this session yet")
    print(f"context {found[0] / 1000:.0f}k tokens, model {found[1]}")


if __name__ == "__main__":
    main()
