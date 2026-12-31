# Turning an answer into a check

A check is a command. It returns 0 if it passes and something else if it fails, and prints what differs and by how much.

## Check the result, not the label

Start from how the user would notice that something is wrong, and check what they finally receive.

| The user says | Checks the label, useless | Checks the result |
|---|---|---|
| There should be a hole here | whether an attribute contains "hole" | look along the axis of the hole: is anything in the way? |
| The two panels do not meet | whether both use the same position parameter | the offset in millimetres across the joint |
| Nothing happens when I click the button | whether an event handler is attached | open the page, click, and see whether the result appears |
| The layout wastes material | whether the optimiser is called | the utilisation that was actually achieved |

## See it fail first

Write the check before changing the code. One question decides whether it is a good check: can it be run against the previous version without changing a character? If so, it checks the result. If not, it checks a function you just wrote and becomes useless with the next implementation. Put check scripts into the project's test folder, or into `pdd/checks/` if there is none.

`check add` runs the check once immediately.

- **It fails:** it detects the problem. Continue until it passes.
- **It already passes:** this proves nothing. Run it with `check prove` against the previous version or a deliberately broken one and see whether it reports the fault.
- **It did not run:** if the program does not exist yet, the check fails of course, which proves nothing either. Register it now; once the program works, produce a faulty result on purpose and prove the check with `check prove`.

## When the user objects

- Record the user's own words first, then consider how the user noticed it, and turn that observation into a check.
- The check must cover the whole class, not only the spot that was pointed out. If one joint is open, check all joints of that kind.
- Deliver again once the check passes; do not ask the user to look after every single change.

## When the user confirms

Store what the user saw, not internal lists. If internal counts, ids or notations change while the appearance stays the same, nothing should be reported.

- Let the command that produces the picture also write its data, for example `data.json`; comparing data is more reliable. If a picture is meant for people only, exclude it with `--ignore "*.png"`.
- Two runs of the same code must give the same result. Fix random seeds and do not write the current time.
- Set a reasonable tolerance with `--tol` for numbers and `--pix` for pictures. If it is too strict, it raises false alarms, and after a few of those nobody trusts it.

## Point the basis at specific content

`--basis "drawing.json::json:elevations.*.holes"` reports only when the holes change. If the whole file is recorded, any unrelated edit is reported, and a new revision raises dozens of questions again.

## Keep it fast

A check finishes within a few seconds; otherwise nobody runs it every time. Narrow or split slow checks, but do not leave out anything that needs checking for the sake of speed.

## What is not checked

State what a check does not cover with `--not-checked`, and state it on the card as well. Exemptions and skipped items count as not checked. If an exemption exists only in a code comment, the report says that all is well, and the user has to discover the fault in the picture.

## Accepted conflicts

If the user decides to leave a problem for now, record it with `accept`. The check lets through only the places named there; the same problem elsewhere is still reported. A registered result that has changed can be accepted only after the user has seen it.
