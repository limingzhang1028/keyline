# Running in Antigravity

The process is the one in SKILL.md; only the following points differ.

## Corresponding tools

| In SKILL.md | In this environment |
|---|---|
| Send the picture to the user | Write `![name](address)` in the message before the question. Only pictures in this session's artifact folder are displayed: `pdd plan`, `card`, `map` and `shot` place them there and print a ready-made line; copy it unchanged |
| Question dialog | `ask_question`, one question at a time, also for confirmations. Write options as "option: consequence" and do not add `(Recommended)` |
| Open the board in a browser pane | Write `[Open board](sidecar://keyline/board/)` in the message; clicking it opens the board in the side pane for the project of this session. Once per session |
| Inspect the picture yourself | `read_file` on the picture. If the current model cannot read pictures, state "the picture has not been inspected" in the question |

**Keep the question within three lines, about 30 words**, in this order: what to confirm, what was not checked. Everything else goes into the message below the picture.

The board and the question dialog hold the plan; do not write a separate implementation plan.

## Running commands

- `toolSummary` is shown to the user; write it in the language of the conversation.
- On Windows the shell is PowerShell 5.1. Every command starts in the project folder; separate commands with `;`. Do not use straight double quotes inside an argument, or it is cut off there; use single or typographic quotes instead.
- Commands that take longer than 10 seconds move to the background, and the system reports when they finish. Wait for that report; do not run them again.

## Sandbox

Commands run in a sandbox by default: the project folder can be read and written, but there is no network access and no connection to local services outside the sandbox. All `pdd` commands work inside it, including pictures and screenshots; do not request `BypassSandbox` for them.

- **Use `pdd shot` for screenshots.** Starting a browser directly usually hangs. For interface tests with Playwright, set `executable_path` to the bundled `chromium_headless_shell` (below `%LOCALAPPDATA%/ms-playwright`) and add `--no-sandbox`; the installed Edge exits immediately here.
- **Start, test and stop a local service in the same command.** The next command cannot reach it.
- **`.git` is read-only inside the sandbox.** Run `git init`, `git add` and `git commit` with `BypassSandbox: true`. Put staging and committing into one command and do not mix it with others, because each command outside the sandbox may need the user's approval. Commit once at the end of a cycle, not after every change.
- Request the same for installing dependencies from the network, and state the purpose.

## When a call is returned

If a question or push is returned with "Do not ask the user yet" or "Do not push yet", or `confirm` is refused, resolve the stated reason and try again; do not rephrase anything to get around it.

## Installation

Carry this out when the user asks for it. All three items are located in `~/.gemini/config` and apply to new sessions; the board in the side pane needs a restart of Antigravity.

1. Skill: skip this if the folder that contains this skill is already listed in `skills.json`. Otherwise create a directory link to this skill's folder in `skills`.
2. Plugin: create a directory link named `keyline` in `plugins`, pointing to the `antigravity` folder of this skill. It loads the skill for every development task and provides the delivery checks, the agent's activity and the board in the side pane.
3. Read permission: the user adds this skill's folder under "Settings → Permissions → Tool permissions → File access rules → File reads". The sandbox cannot read it by default, and `pdd` does not run without it.
