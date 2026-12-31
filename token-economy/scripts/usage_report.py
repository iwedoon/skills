"""Report Claude Code token usage from local transcripts: by model, context size and chat.

Costs are estimates at API list prices (USD per million tokens, December 2026).
Check PRICES against https://claude.com/pricing before relying on them.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

# model: (input, output, cache read)
PRICES = {
    "claude-fable-5-2": (8, 40, 0.20),
    "claude-fable-5-1": (10, 50, 0.25),
    "claude-fable-5": (10, 50, 1.00),
    "claude-opus-5-6": (4, 20, 0.20),
    "claude-opus-5-5": (4, 20, 0.20),
    "claude-opus-5": (5, 25, 0.50),
    "claude-opus-4-8": (5, 25, 0.50),
    "claude-opus-4-7": (5, 25, 0.50),
    "claude-opus-4-6": (5, 25, 0.50),
    "claude-sonnet-5-6": (2, 10, 0.10),
    "claude-sonnet-5-5": (2, 10, 0.10),
    "claude-sonnet-5": (2, 10, 0.20),
    "claude-sonnet-4-6": (3, 15, 0.30),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
    "claude-haiku-4-5": (1, 5, 0.10),
}
# Haiku 5.5 costs more when the prompt is over 100k tokens.
LONG_PROMPT = {"claude-haiku-5-5": (100_000, (0.50, 2.50, 0.05))}
WRITE_5M, WRITE_1H = 1.25, 2
BUCKETS = ((50_000, "under 50k"), (100_000, "50-100k"), (200_000, "100-200k"), (400_000, "200-400k"))


def model_id(name):
    return re.sub(r"(\[1m\]|-\d{8})+$", "", name or "")


def context(usage):
    return sum(usage.get(k) or 0 for k in
               ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))


def cost(model, usage):
    """Return the list-price cost in USD, or None for a model without a known price."""
    model = model_id(model)
    if model not in PRICES:
        return None
    price_in, price_out, price_read = PRICES[model]
    if model in LONG_PROMPT and context(usage) > LONG_PROMPT[model][0]:
        price_in, price_out, price_read = LONG_PROMPT[model][1]
    written = usage.get("cache_creation_input_tokens") or 0
    hour = (usage.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
    return (
        (usage.get("input_tokens") or 0) * price_in
        + (written - hour) * price_in * WRITE_5M
        + hour * price_in * WRITE_1H
        + (usage.get("cache_read_input_tokens") or 0) * price_read
        + (usage.get("output_tokens") or 0) * price_out
    ) / 1_000_000


def parse_time(stamp):
    """Return the time of an answer, or None if it is missing or broken. No zone means UTC."""
    try:
        moment = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def bucket(tokens):
    return next((name for limit, name in BUCKETS if tokens < limit), "over 400k")


def first_words(message):
    content = message.get("content")
    if isinstance(content, list):
        content = " ".join(part.get("text", "") for part in content if isinstance(part, dict))
    text = re.sub(r"<(system-reminder|command-\w+)>.*?</\1>", "", content or "", flags=re.S)
    return " ".join(text.split())[:60]


def read(root, since):
    """Return ({message id: answer}, {session: first words}). A streamed answer is stored
    on several lines with the same id: the last one has the final usage."""
    answers, titles = {}, {}
    for path in root.rglob("*.jsonl"):
        if path.stat().st_mtime < since.timestamp():
            continue
        parts = path.relative_to(root).parts
        subagent = "subagents" in parts
        session = parts[parts.index("subagents") - 1] if subagent else path.stem
        with open(path, encoding="utf-8", errors="replace") as lines:
            for line in lines:
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(entry, dict):
                    continue
                message = entry.get("message")
                if not isinstance(message, dict):
                    continue
                if entry.get("type") == "user" and not subagent and session not in titles:
                    title = first_words(message)
                    if title:
                        titles[session] = title
                usage, moment = message.get("usage"), parse_time(entry.get("timestamp"))
                if entry.get("type") != "assistant" or not usage or not moment or not message.get("id"):
                    continue
                if moment < since:
                    continue
                answers[message["id"]] = {
                    "session": session, "model": message.get("model", "unknown"), "usage": usage,
                    "subagent": subagent or bool(entry.get("isSidechain")),
                }
    return answers, titles


def report(answers, titles, top, show_titles):
    models, sizes, unknown = Counter(), Counter(), Counter()
    chats = defaultdict(lambda: {"cost": 0.0, "sub": 0.0, "steps": 0, "max": 0})
    for answer in answers.values():
        tokens = context(answer["usage"])
        if not tokens:
            continue
        spent = cost(answer["model"], answer["usage"])
        if spent is None:
            unknown[answer["model"]] += tokens
            continue
        models[model_id(answer["model"])] += spent
        sizes[bucket(tokens)] += spent
        chat = chats[answer["session"]]
        chat["cost"] += spent
        chat["steps"] += 1
        if answer["subagent"]:
            chat["sub"] += spent
        else:
            # The answer stays in the chat, so it counts too, as in context_size.py.
            chat["max"] = max(chat["max"], tokens + (answer["usage"].get("output_tokens") or 0))
    total = sum(models.values())
    lines = [f"Total: ${total:.2f} at API list prices, {len(chats)} chats"]
    for heading, table in (("By model", models), ("By context size of the request", sizes)):
        lines += ["", heading]
        lines += [f"  {name:<20} ${value:>8.2f} {value / total:>5.0%}" for name, value in table.most_common()]
    lines += ["", f"Most expensive chats (top {top})"]
    for session, chat in sorted(chats.items(), key=lambda item: -item[1]["cost"])[:top]:
        title = f"  {titles.get(session, '')}" if show_titles else ""
        lines.append(f"  {session[:8]} ${chat['cost']:>7.2f}  steps {chat['steps']:>4}  "
                     f"max context {chat['max'] / 1000:>4.0f}k  subagents ${chat['sub']:.2f}{title}")
    if unknown:
        lines += ["", "Not counted, no price in the script: "
                  + ", ".join(f"{name} ({tokens / 1000:.0f}k tokens in)" for name, tokens in unknown.items())]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--top", type=int, default=10, help="how many chats to list")
    parser.add_argument("--titles", action="store_true", help="show the first words of each chat (private text)")
    options = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    since = datetime.now(timezone.utc) - timedelta(days=options.days)
    answers, titles = read(home / "projects", since)
    if not answers:
        sys.exit(f"no usage in the last {options.days} days in {home / 'projects'}")
    print(f"Since {since:%Y-%m-%d %H:%M} UTC")
    print(report(answers, titles, options.top, options.titles))


if __name__ == "__main__":
    main()
