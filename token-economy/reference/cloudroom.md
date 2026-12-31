# Cloudroom

Cloudroom runs Claude Code inside, so `~/.claude/settings.json` works here too: see [claude-code.md](claude-code.md), «Settings». This file covers what is different. Checked in December 2026; `room-cli settings ui list` and `room-cli plugin config provider-claude-code` show the current keys and values.

## Child threads instead of subagents

With `subagentsDisabled = true` in the `provider-claude-code` plugin the agent has no `Agent` tool, and a child thread takes its place. Choose its model explicitly:

```
room-cli thread spawn --parent-self --model <model id> --reasoning-level low --prompt-file <file>
```

End the turn after starting it: Cloudroom wakes the parent when the child finishes. Do not poll. Archive finished children.

## Connectors

Connectors from the claude.ai account load only when this is on, and only in new threads:

```
room-cli plugin config provider-claude-code set claudeAiConnectorsEnabled true
```

There is no `/mcp` screen. If the user needs none of the connectors, leave it `false`. If they need some, turn the others off for the project from Claude Code in the terminal (`/mcp`); the choice applies here too.

## Small background requests

Cloudroom calls a model by itself for these. Ask before changing them.

| Setting | What it does | Cheaper choice |
|---|---|---|
| `threadNaming.model` | names new threads | a Haiku model, or `null` for automatic |
| `threadPurpose.enabled` | writes the purpose of a thread | `false` if nobody reads it |
| `promptSuggestions.enabled` | guesses the next prompt after each reply | `false` if not used |
| `skillSuggestions.enabled` | offers to save repeated work as a skill | runs at most once a day, little to gain |

Set: `room-cli settings ui set <key> <value>`. Back to the default: `room-cli settings ui reset <key>`.

## What cannot be turned off

- `skillOverrides` does not affect `cloudroom:*` skills: they come from plugins. Turn off the plugin instead, where Cloudroom allows it.
- The built-in `gpu` plugin (skills `gpu` and `macos`) is always on.

## Several computers

- [Computer Switcher](https://github.com/iwedoon/cloudroom-computer-switcher): always shows which computer Cloudroom is open on and switches to another.
- [Interface Language](https://github.com/iwedoon/cloudroom-i18n): Russian interface, a copy of [bb-plugin-i18n](https://github.com/arzner/bb-plugin-i18n).

These are not official Cloudroom plugins. Read the code before installing; Cloudroom asks for confirmation.
