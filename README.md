# Keyline

**A visual tool for AI collaboration**

A working process and a live project board for AI coding agents: people review results, not documents.

[中文](https://github.com/limingzhang1028/keyline/tree/zh)

![Project board: blocks with pictures, relations, status and the agent's current step](docs/board.en.png)

*Sample project with invented data.*

AI agents write plans, specifications and code faster than anyone can read them, and what has not been read has not been agreed. This skill changes how the agent works with you:

- **Results as pictures.** Every result arrives as a picture with one question, at most 200 words, and a statement of what was not checked.
- **A live overview.** A board shows the blocks of the project, how they affect each other, their status, the open questions, and what the agent is working on.
- **Answers become checks.** A confirmed result is stored as a baseline. An objection becomes a check that has to fail before the fix and pass after it. A decision remembers which part of a document it is based on. If any of this is violated later, the agent reports it.
- **Few interruptions.** The agent asks in four cases only: a new result, a conflict or an irreversible action, a change to something you confirmed, and a change to the basis of a decision.

## How it works

![Four steps: initial plan, checks and build, result review, change review, each with the conversation and the state of the block on the board](docs/flow.en.png)

1. **Initial plan.** You state a task. The agent inspects the project without changing anything and puts the blocks, their order, their effects and the least certain point on the board. Work starts once you approve. In a new project you also choose between two or three drafts.
2. **Checks and build.** The agent writes a check, sees it fail, and changes the code until every check passes. A new project starts with one real example from input to output.
3. **Result review.** You see a picture with one question. An objection becomes a check, and the result comes back once that check passes. A confirmed result is stored as the baseline, and the code is committed locally.
4. **Change review.** Every check run compares the project with the confirmed results; a difference is flagged on the board and needs a new confirmation. Before a confirmation request or a push, a hook verifies this again and returns unfinished work to the agent.

Minor changes that are easily reversed skip all of this and are simply made.

## The board

On Windows the board has its own window, which all projects share and which follows the project you are talking about; on other systems it opens in the browser. Click a block to enlarge it:

![An enlarged block: results, plan, objections, unchecked points, and the blocks upstream and downstream](docs/block.en.png)

| Function | Description |
|---|---|
| View | point at a block to see what its lines mean; click it to see its results, plan, decisions, objections and unchecked points |
| Lines | a solid line is a lasting relation, an orange dashed line an effect of the current change; around an enlarged block, a grey dashed line is an effect of an earlier change, with its date |
| Search | Ctrl+K finds every record in this and other projects |
| Layout | drag the cards; their positions are stored with the project, and "Auto layout" restores the default |
| Playback | shows how the project developed over time |
| Language | the button at the top switches the interface between English and Chinese, not the content of the project |

Different agents can be connected at the same time, and one board monitors every project. Click the icon at the top left to open "All projects":

![All projects: pictures, status and progress of six sample projects, with four agents sharing one board](docs/projects.en.png)

The board is for viewing only. You answer in the conversation.

## Requirements

| | |
|---|---|
| Python | tested with 3.12 and 3.13; standard library only |
| Git | for local commits; on Windows, its Git Bash also runs the hooks |
| Edge or Chrome | for screenshots and the board window |
| Pillow | optional; compares pictures by pixel instead of by file |

## Installation

**Claude Code.** Clone the repository into the skills folder. The folder must be called `keyline`.

```bash
git clone https://github.com/limingzhang1028/keyline ~/.claude/skills/keyline
```

In Windows PowerShell:

```powershell
git clone https://github.com/limingzhang1028/keyline "$HOME\.claude\skills\keyline"
```

The Chinese version is on the `zh` branch: add `-b zh` after `git clone`. Both versions contain the same program; the board and all messages follow the language of each project, which can be set with `init --lang en` or `init --lang zh`.

To make sure that the skill is used for every development task, add one line to `~/.claude/CLAUDE.md`:

```text
Before writing or changing code, call the `keyline` skill and follow its process.
```

**Other agents.** Codex, DeepSeek Harness and Antigravity read the same skill. Installation and differences are described in `references/Codex.md`, `references/DeepSeek-Harness.md` and `references/Antigravity.md`.

## Usage

Open a session in your project folder and state the task, or call the skill explicitly:

```text
/keyline I need a tool that turns the packing list into crate labels.
```

State what it does, who uses it and what counts as success, as far as you know. In a project without code, such as a thesis or a proposal, use the board on its own: `/keyline open the board`.

To open the board window automatically with every session, see `references/Claude-Code.md`.

## Tested environments

| Agent | Status |
|---|---|
| Claude Code | desktop app and command line, Windows 11 |
| DeepSeek Harness | 0.3.0: the plugin runs in the desktop app; process tested with a DeepSeek model |
| Antigravity | 2.43.1: the plugin loads in the desktop app; process tested with a Gemini model |
| Codex | desktop app 26.1218: process used in real projects; hooks tested with its bundled command line 0.180.0 and a simulated model, not yet verified in the desktop window |

| System | Status |
|---|---|
| Windows 11 | all functions |
| Ubuntu 24.04 | commands, checks, hooks and the board service; no separate board window |
| macOS | not tested |

## Limitations

- The process depends on the agent following it. The hooks stop unfinished work from being delivered or pushed, but they cannot judge whether a picture is good.
- The hook recognises requests for confirmation in English and Chinese only. The board and the messages are available in these two languages.
- A confirmation is verified against the local record of the current session: the user must have responded since the result changed. Where the record cannot be read, only the quoted words are checked. An agent that edits the record files directly cannot be stopped.
- With smaller models, a one-line request does not always trigger the skill; call it explicitly in that case.
- Several agents working in the same project at the same time have been tested with simulated activity only.

## Files

| Location | Content |
|---|---|
| `pdd/pdd.json` in the project | goal, open questions, decisions, checks, blocks; belongs in version control |
| `pdd/seen/` in the project | confirmed baselines; belongs in version control |
| `overview.html` in the project | snapshot of the board, opened without the service; excluded from Git automatically |
| `~/.claude/keyline/` | list of projects with a board, port, browser profile of the board window |

## Security

**The checks of a project are commands stored in `pdd/pdd.json` and are executed with your rights. Review this file before running checks or drawing the overview in a project from someone else.** The board is served on `localhost` without a password, so other accounts on the same computer can read it. There is no telemetry. Details are in [SECURITY.md](SECURITY.md).

## Uninstalling

Delete `~/.claude/skills/keyline` and `~/.claude/keyline`, and remove the `SessionStart` entry from `~/.claude/settings.json` if you added it. In a project, `pdd/` and `overview.html` can be deleted at any time; the code does not depend on them.

## Development

The program is in `scripts/`; English texts are in `locale/en.json`. Code comments and test output are in Chinese. The tests run separately, for example `python scripts/test_pdd.py`; tests of the interface require Playwright and Edge. `evals/run.py` runs a scripted session with a real model and consumes your quota.

## Licence

[MIT](LICENSE). Icons from [Lucide](https://lucide.dev), see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

This is an independent project. It is not affiliated with Anthropic, OpenAI, Google or DeepSeek; product names belong to their respective owners.
