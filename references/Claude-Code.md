# Using the skill in Claude Code

SKILL.md is written for Claude Code and needs no translation of terms. This page describes one optional setting.

## Opening the board window together with a session

The board is shown in a window of its own, shared by all projects. The browser pane next to a session is not suitable for permanent display: only the agent can open it, which takes more than ten seconds; if the user switches to another session in the meantime, it is not shown; and the client closes it half an hour after the user has left the session.

If the user wants the window to appear when a session is opened, merge the following into the user settings `~/.claude/settings.json`. Explain the content and ask for permission first, and keep all other settings:

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume",
        "hooks": [
          {
            "type": "command",
            "command": "if command -v python >/dev/null; then python \"$HOME/.claude/skills/keyline/scripts/live.py\"; else python3 \"$HOME/.claude/skills/keyline/scripts/live.py\"; fi",
            "async": true,
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

- When a session is opened, the script starts the board service and the window in the background, usually within 5 to 15 seconds and before any message is sent. If the window is already open, it only switches to this project.
- The window switches to the project in which the user sends a message. With "Follow conversation" at the top of the window turned off, it stays on the current project.
- The window is displayed by Edge or Chrome without tabs or address bar. It uses a browser profile of its own in `~/.claude/keyline/window` and does not interfere with the user's browser.
- After the user closes the window, it does not reappear by itself until the client is restarted; run `pdd board --show` when the user asks for it.
- When a session is resumed, the script also reminds the agent to call this skill again if it was in use, which restores the delivery checks and the board activity.
- It acts only for projects that have used the board: the session folder is inside such a project, or exactly one such project lies directly below it. In all other sessions it exits immediately and writes nothing.
- The separate window is available on Windows only. On other systems the agent is reminded to open the board in the browser pane instead, which may fail if the user switches sessions quickly.
- The setting applies to sessions opened afterwards.
- Remove the entry to turn it off. It is not part of the skill folder and has to be added on every computer separately.
