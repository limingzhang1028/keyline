# Running in DeepSeek Harness

The process is the one in SKILL.md; only the following points differ.

## Corresponding tools

| In SKILL.md | In this environment |
|---|---|
| Send the picture to the user | Write `![name](</absolute/path/picture.png>)` in the message before the question; the picture is displayed in the conversation. Do not use `present`: it is shown only at the end of the turn, after the user has answered |
| Question dialog | `ask_user_question`, one question at a time, without `(Recommended)`: a first option with this mark is preselected, which amounts to answering for the user |
| Open the board in a browser pane | There is no tool for this. Write a link `[Open board](URL)` in the message; clicking it opens the board in the side pane |
| Inspect the picture yourself | `read_image`. If the current model cannot read pictures, state "the picture has not been inspected" in the question |

**Keep the question within three lines, about 30 words.** With the board open in the side pane, lines are short, and a question of more than three lines is folded so that only the first two are visible. Order: what to confirm, what was not checked. Everything else goes into the message below the picture.

## Running commands

The `description` of every command is shown to the user; write it in the language of the conversation.

Every command is a new process and keeps neither folder nor variables. Set the project folder with `workdir`, not with `cd`. On Windows the shell is PowerShell; separate commands with `;`. Do not use straight double quotes inside an argument, or it is cut off there; use single or typographic quotes instead.

## Sandbox

With "workspace write" permission, the plugin handles the board, the overview picture and the overview strip outside the sandbox; use `pdd` as usual. **Take all screenshots with `pdd shot` and do not start a browser directly**: it fails inside the sandbox, and every request needs the user's approval.

In two cases, request permission once with `sandbox_permissions` as the tool suggests, and state the purpose:

- A CAD program or similar has to be started, or something can be verified only by clicking and typing in a browser.
- The plugin is not installed and `pdd board` reports that the board is not running.

Every request interrupts the user. Verify logic with checks that need no browser, and combine interface tests into a single command that is run once before the card is delivered, not after every change.

**Do not register tests that start a browser with `check add`.** All registered checks are run again before every card, so each card would need the user's approval. Register the appearance of an interface with `see add` and `pdd shot`, and write separate checks for the logic.

**If every command reports `workspace grant failed`, do not retry.** The project folder does not allow the sandbox to grant access; this is common outside the system drive and unrelated to the skill. Explain the reason and let the user choose: use "full access" for this project, which gives up the protection of the sandbox, or grant their own account "Full control" in the security settings of the folder, after which the sandbox works. Do not change permissions on the user's behalf.

## When a call is returned

If a question or push is returned with "Do not ask the user yet" or "Do not push yet", or `confirm` is refused, resolve the stated reason and try again; do not rephrase anything to get around it.

## Installation

Carry this out when the user asks for it. Both items apply to new sessions.

1. Skill: create a directory link named `keyline` in `~/.agents/skills`, pointing to this skill's folder.
2. Plugin: the user selects "Add plugin" on the "Plugins" page and chooses the `dsh` folder of this skill, or runs `dsh plugin --profile desktop add "<skill folder>/dsh"`. It loads the skill for every development task and provides the delivery checks, the board activity and pictures inside the sandbox. Without it everything else still works, but for small one-line changes the user has to type `/keyline`.
