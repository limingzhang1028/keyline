# First use in an existing project

Do not disturb established practice; add only what is missing. The project's own conventions take precedence over this skill.

1. **See what is there.** Read CLAUDE.md and README first, then look for decision records, tests and regressions, ways to preview or render results, and the rules for committing and pushing.

   | This process needs | The project may call it | If missing |
   |---|---|---|
   | Decisions and their basis | decision log, ADR | `decide` |
   | Checks | tests, regression, self-check | `check add` |
   | Results the user confirmed | baseline, snapshot, reference output | `see add`, `confirm` |
   | One command that produces a picture | preview, screenshot script | add one, see `pictures.md` |
   | Open questions | to-do list, issue list | `unknown add` |
   | Blocks | architecture diagram, module list, folders | `part add` |

2. **Run the existing checks.** Clarify the cause of any failure first: fix it, or ask the user to accept it. If checks fail from the start, new problems go unnoticed.

3. **Where records say "done", sample the final result.** Records, attributes and descriptions can all be right while the result is missing. Tell the user immediately about any wrong record and correct it.

4. **Do not add the basis of all earlier decisions at once.** Add it when you come across a decision. When source material is revised, list the decisions that used it and compare each one with the new content: update the basis where it still agrees, and ask the user only where it does not. Mark replaced decisions as superseded; otherwise someone will restore the old state later.

5. **Create blocks and show the board to the user.** Use the names the user normally uses. Give every block an existing picture and leave it empty where there is none. The user knows the project and spots a wrong division immediately, so show the board before you continue.

6. **For a task with several steps, set an initial plan first.** It is drawn on the existing blocks: those to be changed are numbered, new ones are dashed, so the user sees what is affected.

7. **For the first cycle, choose a small real task and complete it**, so that the user sees how the process works.

8. **Make large changes in a copy or on a branch** and merge them after confirmation. Before starting, check whether another session is changing the same folder.
