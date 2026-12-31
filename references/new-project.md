# New projects

There are no earlier decisions, no baseline and no command that produces a picture, so three steps build them up first. After the user's first confirmation, continue with the cycle in SKILL.md.

Do not write a requirements document or a long plan; the framework on the board is the plan. Projects that start with tens of pages of planning often go through dozens of commits before the user sees a result and notices that the core has not been touched.

## Step 1: set the framework

Only two things are needed: a one-sentence goal stating what it does, for whom and what counts as success, and a framework that makes the whole task visible from the start.

- Do not ask again what the user has already said. Write down what you can infer as your understanding and invite corrections; this takes less effort than answering an open question. Ask only for what you cannot continue without, one thing at a time.
- Record the goal with `init`, at most 30 words per item.
- Read before you write: the material provided, similar projects nearby, existing programs. A comparable older project usually contains established rules and data formats.
- Record every open question with `unknown`, and the less certain it is, the higher its `--risk`. Typical ones: where the input comes from and in what format, whether the hardest part is feasible, the scale, what the result is used for, dependencies on other people's work.
- This list helps you to decide what comes first. Do not send it to the user as a whole; mention only the most important item and how you intend to resolve it.
- Create the project folder. If the user has not said where, place it next to their other projects and tell them the location. If this skill's folder contains `local.md`, use the location given there. Do not create it inside another project or a skill library.
- Initialise git and make the first commit.
- Set the initial plan with `plan`: which visible results the user will encounter between start and goal, in 4 to 8 blocks, with what affects what, the order, and the least certain point. All blocks are still empty, which is exactly what the user should see.
- Deliver a card and wait. Include the goal in the question so that the user can correct it. This is where users say which block is missing or unnecessary, which costs far less than finding out halfway.

## Step 2: choose a direction

For the matter with the greatest influence on the direction, prepare two or three visible drafts, place them side by side in one picture, let the user choose, and wait. With several pictures side by side, the choice usually takes only minutes.

- The drafts must differ substantially, each representing one direction. The same idea in another colour or spacing does not count. A cutting aid for a workshop, for example, could be a printed cutting list, a bar chart per length on screen, or step-by-step instructions for the next cut.
- Do not skip this step because you could finish the product in minutes. Faced with a finished product, users say yes or no; faced with several directions, they say what they want.
- Stop as soon as the drafts can be compared. The data may be invented, but the picture must say so.
- For tasks without a visual form, such as algorithms and background services, the drafts are two or three sample inputs and outputs that show which result is wanted.
- Skip this step only if the user has provided a sample, an interface or a definite method, and state on the next card which material was followed.
- Keep drafts in `pdd/drafts/` and delete them after the choice; do not turn them into production code. They have no checks and no error handling, and once they are mixed in, nobody dares to touch them.
- After the choice, record it with `decide` and close the corresponding open question. The framework often changes once the direction is set; update it with `plan`.

## Step 3: complete one path

Take a single real example all the way from input to output, so that the user sees a real result for the first time.

- **Use the user's real data.** Ask for a sample. With test data, the requirement the user cares about most often surfaces very late, because the faulty result was never visible. If no real data is available yet, state on the card that test data was used, and record "replace with real data" as a high-risk item.
- **Start with the least certain part.** Cover the rest in the simplest possible way and record the shortcuts with `unknown`.
- **Deliver a card as soon as this one example works.** Empty states, mobile layouts, further notations and edge cases belong to later cycles. The more is done before the user sees the first real result, the more has to be redone after a wrong guess.
- **Do not decide the rules of an algorithm for the user.** Where the example is ambiguous, for example how many hours a "full day" has, calculate with one interpretation, state on the card that it is an assumption, and ask the user to decide.
- **Prepare one command that produces the picture**, see `pictures.md`, and register it with `see add`. Every later cycle depends on it.
- **Ask about irreversible matters just before acting**: which technology, how data is stored, units and coordinates, external interfaces. One at a time, stating what a later change would cost. Where a later change can be kept easy, decide yourself and do not ask.

Deliver the card; once the user confirms, store the first baseline with `confirm`, quoting the user's words.

## Afterwards

Return to the cycle. Every cycle resolves one open question and adds one check. To report progress, refer to the board and say how many questions remain and which matters most; do not state a percentage.
