# Board only

Use this page for projects without code, such as theses, applications, proposals and research, when the user wants an overview on the board. **Maintain the board only.** The initial plan, checks, cards, baselines and commits described in SKILL.md do not apply; the project keeps its own working method and pace.

## Setting it up

Work in the project folder. This creates a `pdd` folder and `overview.html` and does not change the user's files.

1. Work out from the existing files and from what has been agreed which parts the project has and how far each one is. Do not ask the user what you can find out yourself.
2. State name and goal: `pdd init --name "Thesis" --what "Restructure the chapters and verify the conclusions" --short "Thesis revision"`. The name appears in the board window and in the list of projects; without it, the folder name is used.
3. Create 4 to 12 blocks in the units the user talks about, such as chapters, contributions or topics, not files. The links state what supports what, and how:
   ```
   pdd part add "Contribution 1"
   pdd part add "Chapter 3 Tests" --to "Contribution 1=experimental evidence"
   ```
4. State the progress of every block. A block without a statement is shown as "Not started", so do not forget finished parts:
   ```
   pdd mark "Chapter 3 Tests" in-progress "shorten the literature review, add an error analysis"
   pdd mark "Chapter 4 Model" confirmed "derivation and parameters are final" --note "Chapter 4 can stay as it is"
   ```
   There are five states: not-started, in-progress, needs-review, done and confirmed. **Use confirmed only for what the user has said explicitly**, and quote the user's own words; what you consider finished is "done".
5. Assign open questions that could affect the conclusions, and matters already decided, to their blocks:
   ```
   pdd unknown add "Whether the number of specimens supports the statistical conclusion" --risk high --part "Chapter 3 Tests"
   pdd decide --q "Keep chapter 5 as a separate chapter" --a "Merge it into chapter 4" --part "Chapter 4 Model"
   ```
6. Run `pdd board`, state the blocks in one or two sentences, and invite corrections without stopping for them.

## Keeping it up to date

- Before you start on something, run `pdd work "Chapter 3 Tests" "add the error analysis"`; the board highlights the block. Run it again when you move to another block.
- When the progress of a block changes, run `pdd mark` again; earlier statements remain visible in the block.
- Record what the user or a supervisor decides with `pdd decide`, adding `--moved "Contribution 1=wording to be aligned"` where other blocks are affected.
- Close open questions with `pdd unknown close` once they are resolved.
- Do not press the user for confirmation, and do not ask questions merely to maintain the board.

If code is added to the project later, that part follows the complete process in SKILL.md. Once a block has checks or results, its status follows from them and can no longer be set by hand.
