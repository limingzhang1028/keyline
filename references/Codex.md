# Running in Codex

The process is the one in SKILL.md; only the following points differ.

## Corresponding tools

| In SKILL.md | In this environment |
|---|---|
| Send the picture to the user | `pdd plan`, `card`, `map` and `shot` print `![name](<absolute/path/picture.png>)`; copy it unchanged into the message. Add a link to the file in case the picture is not displayed |
| Question dialog | Ask directly in the chat by default, one thing at a time. Use the native dialog only if the user explicitly asks for it |
| Open the board | With the hooks installed, the board is shown in a window of its own that appears when a session is opened and switches to the project the user is talking about. Without the hooks, write the URL in the message, once per session |
| Inspect the picture yourself | `view_image`. If the current model cannot read pictures, state "the picture has not been inspected" in the question |

## Asking in the chat

Codex currently has no tool for withdrawing an asynchronous question dialog. To avoid a dialog that remains open after the user has answered in the chat, this section takes precedence over the instructions on dialogs in SKILL.md.

1. Prepare and inspect the plan or the card as described in SKILL.md. In the project, run `pdd ask "Which typeface should be used?" --option "Sans serif" --option "Serif"` with the actual question. Options may be omitted. If the validation fails, follow its message first.
2. The command only validates the question and records it as pending. Write the picture, the question, the options and what was not checked into the final reply, and wait for the answer in the chat. Do not call the native dialog as well.
3. When a new message arrives in the same session, the installed hooks remove the pending note from the board. Treat a message as an answer only if it clearly refers to the question; a new message as such is not approval.

## When the user asks for the native dialog

**Show the result first, then ask, keep the turn running, and continue once the user has answered.** If the turn ends right after the question, the dialog may disappear. Tell the user that free text can be entered in it. If the user has already answered clearly in the chat, act on that, ignore a repeated answer from the old dialog, and do not ask for it to be submitted again.

1. Inspect the picture, then send the picture, the necessary explanation and the link to the board. The dialog asks one thing only.
2. Call `request_user_input_async`. `accepted: true` only means that the tool has received the request, not that the dialog is visible or that the user agrees.
3. Until an answer arrives, use a waiting tool that a new message can interrupt, such as `clock.sleep`. After a timeout, continue waiting; do not open the dialog again, do not send a final reply, and do not act on anything that depends on the decision.
4. Once an option or an answer in the chat arrives, proceed as described under "Three kinds of answer". If the user reports that the dialog has disappeared, repeat the question and the options in the chat and accept a direct answer. If the user cancels or changes the task, follow the latest instruction.

If only a synchronous question tool is available, show the result, call it and wait for its return. Without any question tool, put the result, the question and the options into the final reply and wait for the next turn.

- Write options as "option: consequence" and do not add `(Recommended)`.
- The first option is preselected. When asking for confirmation of a result, make the first option "Changes needed", not "Meets the requirement".
- Put the question into `title`, within three lines: what to confirm, what was not checked.

## Running commands

On Windows the shell is PowerShell. Set the project folder with `workdir` and separate commands with `;`. Do not use straight double quotes inside an argument, or it is cut off there; use single or typographic quotes instead.

## Sandbox

Commands run in a sandbox by default: the project folder can be read and written, there is no network access, and local services may be unreachable. All `pdd` commands work inside it; the board service outside the sandbox handles the board and the pictures, and no permission is needed.

- **Use `pdd shot` for screenshots.** A browser cannot be started inside the sandbox. Pages captured on your behalf have no network access either; if a page needs network resources, request to run this command outside the sandbox.
- **`.git` is read-only inside the sandbox.** Run `git add` and `git commit` as separate commands with `sandbox_permissions: "require_escalated"`. State in `justification`, in the user's language, that this is only a local commit, and set `prefix_rule` to `["git", "add"]` and `["git", "commit"]`: once the user chooses not to be asked again, there are no further interruptions. Commit once at the end of a cycle, not after every change.
- If `pdd` reports that the board is not running, request to run `pdd board` once outside the sandbox.
- Combine tests that need clicking or typing in a browser into a single command, and request to run it once before the card is delivered.

## When a call is returned

If a question or push is returned with "Do not ask the user yet" or "Do not push yet", or `confirm` is refused, resolve the stated reason and try again; do not rephrase anything to get around it.

## Installation

Carry this out when the user asks for it. Both items apply to new sessions. Explain the content and ask for permission before writing.

1. Skill: create a directory link named `keyline` in `~/.agents/skills`, pointing to this skill's folder. Skip this if it exists.
2. Hooks: merge the content of `codex/hooks.json` in this skill into `~/.codex/hooks.json`, replacing `<SKILL_DIR>` with the absolute path from item 1, with forward slashes and without environment variables; keep all other hooks. They load the skill for every development task and provide the delivery checks, the agent's activity and a board that stays available.

The hooks run only after the user has reviewed them. Do not do this on the user's behalf. After any change they have to be reviewed again.

- **The desktop app shows no notice.** Ask the user to open Settings, Hooks, the user configuration, and to trust all of them.
- The command line reports "Hooks need review" at its next start; the user chooses "Trust all and continue".

Without the hooks everything else still works, but the skill has to be called with `$keyline`.
