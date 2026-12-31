---
name: token-economy
description: >-
  Spend fewer tokens in Claude Code (terminal and VS Code), Cloudroom and
  Cursor: short chats and handoffs, bulk reading outside the main chat, less
  loaded into every request, and measuring where the tokens went. Use when the
  user hits usage limits, asks why a chat is expensive, wants to save tokens or
  set up a cheaper environment, or when a chat has grown long.
---

# Token economy

Every request sends the whole conversation again, and every tool call is another request. So the cost of a chat is roughly **context size × number of steps**, and the main lever is keeping the context small, not the choice of app.

## What applies where

| Part | Terminal | VS Code | Cloudroom | Cursor |
|---|---|---|---|---|
| Rules in this file | yes | yes | yes | yes |
| Skill [model-economy](../model-economy/SKILL.md): model and effort for each task | yes | yes | yes | yes |
| [reference/claude-code.md](reference/claude-code.md): settings, commands | yes | yes | settings only | no |
| [reference/cloudroom.md](reference/cloudroom.md): app settings, child threads | no | no | yes | no |
| Scripts below | yes | yes | yes, with Claude Code threads | no |

Read only the reference file of the environment in use.

## Rules

1. **One task, one chat.** Start a new chat for unrelated work; old context is paid for on every step.
2. **Hand off long chats.** When a stage is finished and the context is above about 150k tokens, write a short `handoff.md` (done, left, decisions, changed settings to restore, exact files to read) and give the user the first message for a new chat. Not in the middle of a stage. Below 100k it does not pay off: a new chat has its own start cost.
3. **Keep bulk reading out of the main chat.** Logs, big files and many pages go to a subagent on a cheap model, with exact files, what to return and a size cap («at most 15 lines»). Do 1–3 tool calls inline: a subagent has a start cost too.
4. **Filter before reading.** Search first, then read the needed range. Cut command output (`grep`, `head`, `--json` fields, `jq`) instead of printing all of it.
5. **Web pages as text.** Read the DOM or a snapshot of one part of the page; take a screenshot only when the text cannot answer.
6. **Load tools by exact name.** Where tools are deferred, ask for the ones needed now. A keyword search can load many full schemas, and they stay until the end of the chat.
7. **Do not switch the model back and forth in a long chat.** Each model has its own cache, so the first request after a switch re-reads the whole conversation uncached.
8. **Keep always-loaded text short.** `CLAUDE.md`, rules and memory indexes are in every request. Move a workflow that is needed sometimes into a skill, which loads on demand.
9. **Do not save on correctness.** Tests, checks and the strong model for verdicts stay. A wrong result costs more than the tokens.

## Procedure: set up a cheaper environment

1. Find out the environment and measure first (next section), so the effect is visible.
2. Read the reference file for it. Show the user what is loaded and not used: skills, connectors, MCP servers, plugins.
3. **Ask which of them to turn off.** Never decide it for the user: an unused connector may be needed next week.
4. Merge the agreed keys into the user's settings, keep every other key, and check that the file still parses.
5. Start a new chat and compare the starting context with the one before.

## Measuring

Python 3.9+, standard library only. Both scripts read the local Claude Code transcripts and send nothing anywhere. On Windows run them with `py -X utf8`, elsewhere with `python3`.

- `scripts/context_size.py`: context size and model of the current chat. Run it from inside a Claude Code session.
- `scripts/usage_report.py --days 7`: usage by model, by context size and by chat. `--titles` adds the first words of each chat; leave it out of anything shared.

Costs in the report are estimates at API list prices from the table in the script. On a subscription use them to compare chats, not as a bill. When several sessions run at once, the plan's usage bar mixes them all.
