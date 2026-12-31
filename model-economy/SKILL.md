---
name: model-economy
description: >-
  Choose the cheapest model and effort that do a task without losing quality:
  for every subagent launch, at the start of every new request in the main
  session, and when the work moves to another stage. Use before launching any
  agent or subagent, when a request or a new stage starts, and when the user
  mentions limits, tokens, cost or saving.
---

# Choosing the model and effort

Pick the weakest model and the lowest effort that do the whole task without losing quality. Decide before the first tool call, again for every subagent, and again when the work moves to another stage. Other ways to save tokens: skill [token-economy](../token-economy/SKILL.md).

## What decides it

Ask what the task needs from the model, not how big it looks:

| Task needs | Examples | Model, effort |
|---|---|---|
| **Mechanical work** — the answer is fully set by the input, no judgement | find a line in a log, extract a value, run a command, rename by a list, write a regex for a known pattern, fill a template | Haiku, low |
| **Work by a ready plan** — decisions are made, code is read or written to them | implement agreed test cases, say what a method does, refactor by a described rule, summarise a long document | Sonnet, medium |
| **Judgement** — the decision is the result, and a wrong answer looks as convincing as a right one | research of an unknown area, test design, a bug verdict, the cause of an unknown failure, architecture, conflicting sources | Opus, high |

A huge log with one pattern to find is Haiku work; a one-line question «is this a bug?» is Opus work.

## Signals that raise the level

- A mistake is costly or hard to notice: a verdict to a ticket, production data, deleting something.
- The input is ambiguous or the sources disagree.
- The task needs many files or facts held together at once.
- The weaker model already failed once. Move one level up; do not retry on the same level.

## Signals that lower the level

- The result is checked right away by a test, a compiler or a diff.
- The task repeats one already done, with other input.
- Only the answer to one narrow question comes back, not a decision.

## Subagents

- Every subagent call names its model and effort explicitly; never inherit by default, because that is usually the parent's strong model.
- A task of 1–3 tool calls is done inline, without a subagent. Longer mechanical work and bulk reading go to one.
- The brief is narrow: exact files or time range, what to return, and a size cap for the answer («at most 15 lines»). A long report costs the main session tokens too.
- A subagent returns a fact or a result, not a verdict: the verdict stays in the main session on the strong model.
- No fork of the main session for a simple task: it carries the whole context and the parent's model.
- More than 3 subagents at once: ask the user first.

## Main session

At the start of a new request, if a weaker model or lower effort is enough for the whole request, offer to switch (cheaper model / stay) before reading any data, and continue on the user's choice. One question covers both model and effort. Do not offer it for a one-reply answer or in the middle of research. Where the agent cannot switch its own model, name the model to pick and why (Claude Code: `/model`).

## Between stages

In a task with several stages, name at the start the ones that need another model.

- **Up**, before a stage that needs judgement, or after two failed attempts at the same problem: stop, say which stage and why, and offer the stronger model. Do not deliver a guess as the result.
- **Down**, only when no judgement is left. While analysis is still ahead, keep the strong model and give the mechanical stage to a cheap subagent.
- Each switch makes the new model read the whole conversation uncached. Save the state to a file first; above about 150k tokens of context start a new chat on the new model instead. A short mechanical tail is not worth a switch.
- Ask once per stage. If the user says «stay», continue and mark what is uncertain.
