# Claude Code: terminal and VS Code

The terminal and the VS Code extension read the same `~/.claude/settings.json` and share the chat history, so this is set up once. Checked against the [official docs](https://code.claude.com/docs/en/costs) in December 2026.

## See what is loaded

| Need | Terminal | VS Code |
|---|---|---|
| What fills the context | `/context` | context indicator in the prompt box (appears after half the window) |
| Plan usage and what caused it | `/usage` | `/usage` |
| Cost and use of each skill | `/skill-doctor` | `/skill-doctor`; if it is missing there, run it in the terminal |
| Model and effort | `/model`, `/effort` | click the model name in the prompt box, or `/model` |
| Summarize a long chat | `/compact <what to keep>` | `/compact` |

`/compact` reads the whole conversation, so on a large context it is itself a large request. For unrelated work a new chat is cheaper.

## Settings

[../assets/settings.example.json](../assets/settings.example.json) is an example to pick from, not a file to copy over the user's own. Merge only the agreed keys into `~/.claude/settings.json`.

| Key | Effect |
|---|---|
| `skillOverrides` | per skill: `off` hides it, `user-invocable-only` hides it from the model and keeps `/name`, `name-only` drops the description. Works for skills synced from the claude.ai account (`anthropic-skills:*`), not for skills of plugins from a marketplace: manage those with `/plugin` |
| `enabledPlugins` | `"<plugin>@<marketplace>": false` turns a plugin off with its skills and MCP servers |
| `disableWorkflows` | `true` removes dynamic workflows, which start many agents |
| `disableClaudeAiConnectors` | `true` turns off **all** claude.ai connectors. To keep some, disable the others in `/mcp` for the project |
| `env.CLAUDE_CODE_SUBAGENT_MODEL` | model for subagents started without an explicit model. The built-in Explore and Plan agents ignore it |
| `autoCompactWindow` | tokens at which the chat is compacted automatically, at least `100000`. A safety net for forgotten chats; a handoff at the end of a stage keeps more |
| `promptSuggestionEnabled` | `false` stops the small request after each answer that guesses the next prompt |

MCP tool definitions are deferred by default: only names and server instructions are in the context until a tool is used. A command-line tool (`gh`, `aws`) adds nothing, so prefer it to an MCP server that does the same.

## Breaks

The prompt cache of the main chat lives one hour on a subscription and five minutes with an API key. The first message after a longer break pays for the whole context again. Before a long break finish the stage and hand off, rather than return to a 300k chat.

## VS Code only

The extension adds the selected text and the open file's path to messages. To stop it, turn off `claudeCode.attachSelection` and `claudeCode.attachOpenFile` in the VS Code settings.
