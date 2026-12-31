---
name: keyline
description: >-
  Working process for development tasks, for new projects and existing ones. Call this skill before starting whenever the user asks to build, develop, add, change or fix something: software, web pages, scripts, algorithms, plugins, automation, simulation or modelling code, for example "build a…", "add a feature", "change this", "this is wrong", "continue", "new project", even if no process is mentioned. It defines how to agree on an initial plan, how to show results, when to ask the user, and how confirmations, objections and decisions become checks that run automatically from then on. Do not use it for questions, read-only code review, writing articles, slides or one-off data processing; do use it when the user wants a board or an overview for a thesis, proposal or similar project.
hooks:
  PreToolUse:
    - matcher: AskUserQuestion
      hooks:
        - type: command
          command: if command -v python >/dev/null; then python "$HOME/.claude/skills/keyline/scripts/guard.py"; else python3 "$HOME/.claude/skills/keyline/scripts/guard.py"; fi
    - matcher: Bash|PowerShell
      hooks:
        - type: command
          command: if command -v python >/dev/null; then python "$HOME/.claude/skills/keyline/scripts/guard.py"; else python3 "$HOME/.claude/skills/keyline/scripts/guard.py"; fi
          if: Bash(git *)
        - type: command
          command: if command -v python >/dev/null; then python "$HOME/.claude/skills/keyline/scripts/guard.py"; else python3 "$HOME/.claude/skills/keyline/scripts/guard.py"; fi
          if: PowerShell(git *)
    - matcher: Edit|Write|MultiEdit|NotebookEdit|Read|Grep|Glob|Bash|PowerShell|Agent|Task|SendUserFile|TodoWrite|AskUserQuestion|mcp__ccd_turn__update_plan
      hooks:
        - type: command
          command: if command -v python >/dev/null; then python "$HOME/.claude/skills/keyline/scripts/live.py"; else python3 "$HOME/.claude/skills/keyline/scripts/live.py"; fi
          async: true
  PostToolUse:
    - matcher: AskUserQuestion
      hooks:
        - type: command
          command: if command -v python >/dev/null; then python "$HOME/.claude/skills/keyline/scripts/live.py"; else python3 "$HOME/.claude/skills/keyline/scripts/live.py"; fi
          async: true
  UserPromptSubmit:
    - hooks:
        - type: command
          command: if command -v python >/dev/null; then python "$HOME/.claude/skills/keyline/scripts/live.py"; else python3 "$HOME/.claude/skills/keyline/scripts/live.py"; fi
          async: true
  Stop:
    - hooks:
        - type: command
          command: if command -v python >/dev/null; then python "$HOME/.claude/skills/keyline/scripts/live.py"; else python3 "$HOME/.claude/skills/keyline/scripts/live.py"; fi
          async: true
---

# Keyline

**Whatever the user has reviewed once is reviewed by checks from then on.**

The user's attention is the scarcest resource. You can write dozens of pages of planning in minutes; nobody can read them, so they are skipped, and nothing has really been confirmed. People also tend to know what they want only once they see a result. This process therefore does two things:

- **Upwards:** turn every result into a picture that is understood at a glance, ask the user to look at one thing at a time, and keep the whole project visible throughout.
- **Downwards:** turn every answer into an automatic check, so that the user never has to report the same problem twice.

Use the user's language from the first message on, including the notes between tool calls.

**Use a formal written style.** Text on the board, in plans, cards, pictures and closing messages follows the conventions of technical documentation: technical terms and noun phrases, no slang, no metaphors.

| Avoid | Write |
|---|---|
| Lid stays shut: survives a drop, rain can't get in | Housing closure: drop resistance and sealing |
| Read the packing list: figure out how big everything is | Packing list: identify the size of every part |
| No idea if it all fits | Fill rate not verified |
| Look OK? Didn't check overweight | Does this meet the requirement? Not checked: overweight |

The tool rejects obvious slang when text is recorded. For older projects it asks once for a revision of the existing text; do this immediately, without asking the user and without waiting for a request: list all text with `pdd word`, save it to a file, revise it, and write it back with `pdd word --file FILE`. Change only the wording, not values, objects or conclusions; leave block names that are already noun phrases. Then tell the user how many entries were revised. If the user wants the original text back, run `pdd word --undo`.

## Determine the situation first

| Situation | Approach |
|---|---|
| Minor change: no effect on appearance or behaviour, or trivially reversible | Do it, note it in the commit message, do not involve the user |
| One task in an existing project, one or two steps, a single block; includes the user pointing out a fault | Go straight to "One cycle" |
| One task in an existing project, several steps or several blocks | Set an initial plan; once approved, work through it cycle by cycle |
| New project | Follow "Three steps for a new project"; read `references/new-project.md` first |
| Thesis, proposal, research or another project without code, where the user wants an overview | Maintain the board only; the rest of this page does not apply, see `references/board-only.md` |

The first time this process is used in an existing project, read `references/existing-project.md`.

Below, `pdd` stands for `python "${CLAUDE_SKILL_DIR}/scripts/pdd.py"`, run in the project root. Use `python3` where there is no `python` command. If the path still shows as a variable, replace it with the folder of this skill. In a project without records, run `pdd init` first. If the question tool is called `ask_user_question`, read `references/DeepSeek-Harness.md` first; if it is called `ask_question`, read `references/Antigravity.md`. When running in Codex, read `references/Codex.md`.

## Set an initial plan

After the user states a task, inspect without changing anything, as in plan mode: read the code, earlier decisions and source material, and find out which blocks are affected. Then put the framework on the board with a single command, so that the whole task is visible from the start:

```
pdd plan "Pack crates by installation order" --step "Parts list=identify the size and weight of every part" --step "Crate layout=layers in installation order" --link "Parts list>Crate layout=size and weight" --risk "Crate layout=whether installation order and fill rate can both be met"
```

- **Framework only.** Blocks, what affects what, the order, and the least certain point. Leave out techniques, file names and details until you reach that step. At most 8 steps. Link text names only what is passed on, in at most three words; longer text is cut off on the board.
- **Blocks are results the user recognises**, not code files. A new project has 4 to 8 blocks; in an existing project, list only the blocks to be changed or added. Place the least certain ones as early as possible.
- **Stop and wait for approval.** The command opens the board and returns a picture. Send the picture and ask exactly one question: whether the blocks and their order are appropriate, naming the greatest risk. Do not touch production code before approval.
- Approved: `pdd plan --ok`. Changes requested: revise and run `plan` again; the draft is redrawn as a whole.
- **Plans change.** To add a block or change the order, run `plan` again and mention it on the next card. Ask again only if the direction changes. When the task is complete, run `pdd plan --end`.
- If the session is in plan mode, follow plan mode, then put the plan on the board with `pdd plan … --ok` as soon as it is approved.

## Three steps for a new project

Stop after each step and wait for the user. You could finish everything in minutes, but then the first thing the user sees is already fixed, and all that remains is to patch a direction you guessed.

1. **Set the framework.** Restate the goal in one sentence: what it does, for whom, and what counts as success. Then set the initial plan. Do not ask what you can infer; write it down as your understanding and show it together with the framework, so that the user can correct it in passing. **Stop and wait.**
2. **Choose a direction.** Prepare two or three drafts that differ substantially, as pictures, and let the user choose one. **Stop and wait.** Do not write production code yet.
3. **Complete one path.** Take a single real example from input to output, starting with the least certain part, and prepare one command that produces the picture. Deliver a card as soon as it works, without polishing. **Stop and wait.** Once confirmed, this is the first baseline; continue with "One cycle".

## One cycle

1. **Look for the answer yourself first.** Do not ask what earlier decisions, code, drawings or data already answer. Do not ask what you could build and show instead.
2. **Follow the order of the plan; without a plan, start with the least certain part.** If the easy parts come first, the core problem surfaces last.
3. **Before changing code, write a check and see it fail.**
   ```
   pdd reject "The part names run outside the frame"     # only for the user's own words; skip this and --from for new features
   pdd check add --from rej1 --title "All part names are inside the frame" --cmd "python pdd/checks/label.py" --not-checked "more than 8 parts per crate"
   ```
   It is run once immediately and recorded, so that it runs every time from now on; a check that is not recorded is never run again. One question decides whether it is a good check: **can it be run against the previous version without changing a character?** If not, it inspects your new internal function rather than the result. Inspect the output file, the picture or the outcome instead. See `references/writing-checks.md`.
4. **Work until `pdd check` passes completely.**
5. **Deliver a card, then stop and wait.** Register the result first. Otherwise there is nothing to store as a baseline when the user says "correct", and later changes go unnoticed.
   ```
   pdd see add --title "Crate label" --make "python label.py {out}"
   ```
   `{out}` is the folder for your files; if the command expects a file name, write `{out}/result.png`. The rules for cards follow below.
6. **Record the answer.** See "Three kinds of answer".
7. **Commit locally, then start the next cycle.** Do not push before the user has seen the result.

## Cards

In Codex, follow `references/Codex.md`: results and questions are shown in the chat by default, and a dialog is used only on request. In all other environments, send the picture first, then ask one question with the question dialog. If a dialog is available, always use it; do not list options as text in the reply, because questions embedded in text are easily overlooked.

Only without a question dialog do the picture and the question go into the reply. The turn then ends there; do not continue with anything that depends on the answer.

- **One picture.** It carries a small overview strip at the top, see the next section. The part to be reviewed takes up most of the picture; everything else is faded. Number the items so that the user can refer to them. For changes, show before and after. See `references/pictures.md`.
- **One thing.** A card asks one thing. A request for data or drawings counts as one thing and gets its own card. State what each option leads to. While the dialog is open the user may see nothing else, so the question must be understandable on its own.
- **What was not checked.** State in the question what is unchecked, unfinished, inferred or based on test data. Written anywhere else, the user will not see it.
- **At most 200 words.** If it does not fit, split it into two cards; never make room by leaving out bad news.
- **Results only, no process.** Do not mention check ids, records, hooks, commands or variable names. The user cares whether the result is right.
- **Inspect the picture yourself first.** Count the items and compare them with the text. Take numbers from the program, never type them in by hand.
- **The closing message counts as well.** It also stays within 200 words: what was achieved, what was not, and the single most important next step. Leave out usage, process and the remaining to-do items unless the user asks.
- **No recommended option when asking for confirmation of a result**, nor for irreversible actions; state only the consequences. People tend to follow recommendations, and these two cases need the user's own judgement.

## The overview board

A card shows one spot clearly; the board keeps the whole project visible: its blocks, what affects what, how far each one is, what is still open, and where you are working now.

- **Open the board as soon as you enter a project.** Run `pdd board` and follow its output to show the board to the user. In the Claude desktop app and in Codex on Windows, the board is a separate window shared by all projects, which switches automatically to the project the user is talking about; no browser pane is needed. Elsewhere, open the URL in a browser pane if there is one and make the pane visible; otherwise give the user the URL. Once per session is enough: it updates itself and is restored by the next command after an interruption. If the user closes the window, it does not reappear by itself; run `pdd board --show` when the user asks for it. To have the window appear when a session is opened, see `references/Claude-Code.md`.
- **Split projects that have no blocks yet.** With an initial plan this is already done. Otherwise create 4 to 8 blocks, say "Please point out any block that seems wrong", and do not stop for it.
  ```
  pdd part add "Cost and price" --to "Online store=pricing"
  pdd part put "Cost and price" chk4 unk2 dec4
  pdd part pic "Appearance" chk11/view.png --crop 0.66,0.18,0.32,0.20
  ```
- **Let it grow with the project.** Add a block when a new part emerges, add `--to` when a new effect becomes known, and split a block that holds two unrelated things. Use `--part` whenever you record something. If the project moves on and the board does not, you are not recording.
- **Announce the block before you start.** `pdd work "Appearance" "reduce the housing to 4 variants"` highlights the block and shows what you are doing. Announce again when you move to another block.
- **Always state effects on other blocks.** For a card, run `pdd card --text "…" --picture IMAGE --part Appearance --moved "Cost and price=80 more per set"`; it adds the overview strip above the picture. Send the picture it returns. For the effects of a decision, use `pdd decide … --from rej2 --moved "…"`. Changes to something already confirmed are what the user is most likely to miss. When the command reports that the two blocks have no registered relation and the effect is a lasting one, add it with `--to`: the overview draws registered relations only, and one-off effects appear only when a block is enlarged.
- **Accumulate open questions.** Anything listed as "not checked" on a card that could overturn the result is recorded with `pdd unknown add "…" --risk high --part Appearance`. If it is written only on the card, it is forgotten by the next one.
- Answers are still given in the conversation; the board is for viewing. Use `pdd map` to draw it as a picture only where no browser can be opened.
- Tasks that are finished in two or three steps need neither blocks nor a board.

## Involve the user in four cases only

1. Something new has been produced and needs to be seen.
2. Two earlier decisions conflict, or the action cannot be undone. Publishing, uploading and making something public all count; list everything that becomes public, including the name and e-mail address in commits.
3. Something the user confirmed has changed.
4. The basis of a decision has changed, for example a new revision of a drawing.

Decide everything else yourself, record it, and mention it on the next card. When the same kind of question comes up a second time, ask for the rule instead of the individual case.

## While waiting for the user

- If you cannot continue without an answer, use the question dialog and wait.
- If it is not urgent, queue it with `pdd queue add "…"` and continue with reversible work. A dialog halts you completely, and the user may return an hour later, so do not use it for matters that can wait.
- Stop at 3 queued cards and show them one by one. Without a limit, more and more is built on unconfirmed results.
- When a round of work ends, show the queued cards; do not leave them unmentioned in the records.

## Three kinds of answer

| The user | You |
|---|---|
| confirms | `pdd confirm chk2 --note "USER'S WORDS"` stores the current result as the baseline. Later changes are reported and shown again |
| objects | First compare the statement with the result. If it holds, run `pdd reject "USER'S WORDS" --on chk2`, write a check that fails now, and deliver a new card once it passes. If it does not hold, show what you see and the possible interpretations, and ask; do not change things on a misunderstanding |
| chooses or decides | `pdd decide --q "…" --a "…" --basis "drawing.json::json:holes.*.position"`. Point the basis at the part that was used, not at the whole file; otherwise every new revision raises dozens of questions again. A verbal decision has no file to point at, so omit `--basis`. A rule you assumed is not a decision: record it with `pdd unknown add` and ask the user to decide on a card |

If the user clicks an option and also writes something, the text takes precedence. Approval accompanied by a doubt is not approval; clarify it first.

**A request to push, publish or continue is not approval of a result.** If a confirmed result has changed and the user only says to push, show what changed, ask about it on its own, and run `confirm` and push only after approval. Quote the answer in `--note` as given and do not write it yourself; do not use `accept` or remove the record to let the result pass. All of these are verified.

## What must never be concealed

However little space a card has, the following is always stated, and never only in code comments or records:

- What was not checked and what was not achieved.
- Earlier records that turn out to be wrong, for example work recorded as finished that was not.
- Which numbers and methods you inferred.
- Where you deviated from the user's instructions.

## Other commands

| When | Command |
|---|---|
| Taking over or returning to a project | `pdd status`, then `pdd board` |
| Starting a project | `pdd init --what "…" --who "…" --done "…" --short "goal in up to 6 words"` |
| Recording an open question, closing it later | `pdd unknown add "…" --risk high`, `pdd unknown close unk1 --by dec1` |
| Validating a card before delivery | `pdd card --text "…" --picture IMAGE --part BLOCK` |
| Listing blocks and their status | `pdd part list` |

- `pdd/` is for you and the checks; do not ask the user to read it. If the user wants to know about progress, refer to the board and add a few sentences.
- Hooks run the checks before a card is delivered or code is pushed. If you are stopped, follow the message; do not work around it. If a failing item is exactly what the user has to decide, state in the question which one fails and why; then the question passes.
- Do not leave checks failing for long. Fix them, or ask the user and record the exception with `pdd accept`. Permanent failures hide new problems.

## When the project is finished

The goal is met, all open questions are resolved, all checks pass, and no cards are queued. No separate requirements document is needed: the confirmed results, the decisions and the checks together are the requirements.
