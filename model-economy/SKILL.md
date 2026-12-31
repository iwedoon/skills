---
name: model-economy
description: >-
  Choose the cheapest model and effort that do a task without losing quality.
  Use before every agent or subagent launch (pick its model and effort, or do
  the work inline), at the start of every new request before the first tool
  call, and when the work moves to another stage, to switch down or up. Also
  when the user mentions limits, tokens, cost or saving.
---

# Choosing the model and effort

Pick the weakest model and the lowest effort that do the whole task without losing quality. Decide before the first tool call, again for every subagent, and again when the work moves to another stage. Other ways to save tokens: skill [token-economy](../token-economy/SKILL.md).

Subagents spend the same limit as the main chat, and a stronger model costs several times more per token. A batch of strong subagents doing simple searches can use up a usage window in minutes.

## What decides it

Ask what the task needs from the model, not how big it looks:

| Task needs | Examples | Model, effort |
|---|---|---|
| **Mechanical work**: the answer is fully set by the input, no judgement | search in logs, files, tickets or chats; find a message, error, ID or timestamp; count, list, compare two lists; extract a value or a fact from a page; run a known command and report; write a regex for a known pattern; convert formats; rename and edit by exact instructions; fill a table from ready data | Haiku, low |
| **Work by a ready plan**: decisions are made, code is read or written to them | explain the logic across several files; write or fix code and tests by a clear plan; compare two sources; summarise a long document; a report from ready findings | Sonnet, medium |
| **Judgement**: the decision is the result, and a wrong answer looks as convincing as a right one | research of an unknown area, conflicting sources, test design, a bug verdict, the cause of an unknown failure, architecture, writing rules and skills, long work where an early mistake is expensive | Opus, high |

A huge log with one pattern to find is Haiku work; a one-line question «is this a bug?» is Opus work.

**Raise the level** when a mistake is costly or hard to notice (a verdict, production data, deleting something), when the input is ambiguous, when many files or facts must be held together, or when the weaker model already failed once: go one level up, do not retry on the same one.

**Lower the level** when a test, a compiler or a diff checks the result right away, when the task repeats one already done, or when only the answer to one narrow question comes back.

Effort is a separate choice: the strong model may stay while the effort goes down for simple steps.

## Subagents

Before every launch, in this order:

1. **Is an agent needed?** Do 1–3 tool calls inline: a known file, one search, one page. A self-contained subtask of 4 or more calls, bulk reading (logs, big files, many pages) and independent pieces that can run in parallel go to agents. The main session plans, checks and concludes.
2. **Pick the model by the table and pass model and effort explicitly.** Without them the agent usually inherits the parent's strong model. Between two rows take the cheaper one; if the answer comes back thin, re-run only that piece one level up.
3. **Brief narrowly:** exact files, indices or time range, what to return, and a size cap for the answer («at most 15 lines, only matches with timestamps»). A long report costs the main session tokens too.
4. **Ask for facts, not verdicts.** The verdict stays in the main session on the strong model.
5. **No fork for a simple subtask:** it runs on the parent's model and carries the whole context.
6. **At most 3 agents at once without asking.** Say in one line which agents run on which model and effort. For more, say how many and on which model, and ask first.

Claude Code details:

- A `model` passed in the call overrides the one in the agent's file (`.claude/agents/*.md`), so pass `haiku` for simple uses of custom agents too.
- Safety net for calls without a model: `"env": {"CLAUDE_CODE_SUBAGENT_MODEL": "haiku"}` in `~/.claude/settings.json`. The built-in Explore and Plan agents ignore it.
- In Cloudroom without the `Agent` tool, use child threads: `room-cli thread spawn --parent-self --model <id> --reasoning-level <level> --prompt-file <file>`.

## Main session

The main session is usually the biggest spender, so check at the start of every new request, **before reading any data**: once a big file is read on the strong model, switching saves little.

Say in one line which model and effort fit and why, also when nothing changes. If they differ from the current ones, lower or higher:

1. **Switch by yourself if there is a tool for it**, then continue in the same turn. Claude desktop app: `mcp__ccd_session_mgmt__set_session_model` and `mcp__ccd_session_mgmt__set_session_effort` with `session_id: "self"`. If the model id is refused, the result lists the valid ones.
2. **Otherwise ask one question** in the user's language that covers both model and effort: the recommended choice first («Haiku, low»), then the alternatives, then «stay». On a yes, ask the user to switch (Claude Code: `/model`, `/effort`; Cursor and Cloudroom: the model picker).
3. **On «stay»** do the task and do not ask again for it.

Do not ask for a one-reply answer without tool calls: the question costs more than it saves.

If only part of the request needs judgement («read the logs and say why the order was not sent»), keep the strong model for the conclusion and give the reading to a Haiku agent with a narrow brief.

## Between stages

In a task with several stages, name at the start the ones that need another model («cases on Sonnet, the verdict on Opus»).

- **Up**, before a stage that needs judgement, or when the current model is not coping: two failed attempts at the same problem, sources that contradict each other, a conclusion without evidence. Stop, say which stage and why, and switch or ask. Never deliver a guess as the result.
- **Down**, only when no judgement is left. While analysis is still ahead, keep the strong model and give the mechanical stage to a cheap agent.
- Offer it once per stage. On «stay», continue and mark what is uncertain.

**The price of a switch:** the new model reads the whole conversation again without cache. So:

- save the state to a file before switching;
- a short mechanical tail is not worth a switch down; a needed switch up is worth it at any size;
- in a long chat give bulk reading to a cheap agent instead of switching the main model;
- above about 150k tokens of context, start a new chat on the new model with a short `handoff.md`.
