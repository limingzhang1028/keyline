# Security

## What the skill does on your computer

- **Hooks.** While the skill is active in a session, two Python scripts run on tool calls: `guard.py` decides whether a question or a `git push` may proceed, `live.py` appends one line to a log file inside the project. They read the tool call only and do not execute anything from it.
- **Session record.** `pdd confirm`, `pdd accept` and `pdd check drop` read the local record of the current session to verify that the user has approved a result since it changed. Only the current session is read; nothing is modified or sent. The project stores only the words quoted with the confirmation. In DeepSeek Harness the plugin passes them on, and only the time and the verdict of each message are stored.
- **Recorded commands are executed.** `pdd check`, `pdd map`, `pdd see add`, `pdd confirm` and similar commands run what is stored in the project's `pdd/pdd.json` with your user rights, as a test runner does. **Review `pdd/pdd.json` before running these commands in a project from someone else.** Opening a session, the board or the snapshot does not execute recorded commands.
- **Local service.** The board is served on `localhost` only, on a port between 38417 and 38446. Requests from other hosts and other websites are rejected, and the service stores nothing except the positions of the blocks. It has no password: **other accounts on the same computer can read the board** while it is running. It exits after three days without use; to stop it earlier, end the process `board.py serve`.
- **Screenshots.** Pictures are taken by a separate Edge or Chrome process with a temporary profile. When the request comes from a sandbox without network access, the page has no network access either.
- **Files outside the project.** `~/.claude/keyline/` holds the list of projects that have a board, the port, and the browser profile of the board window. The installation steps for other agents add entries to the settings of those agents; every step is described in `references/`.
- **No telemetry.** Nothing is sent to the author or to third parties. The AI agent itself sends your conversation and files to its provider according to that provider's terms.

## Reporting a vulnerability

Please use "Report a vulnerability" on the Security tab of this repository instead of opening a public issue. Include the version, the operating system and the steps to reproduce the problem.
