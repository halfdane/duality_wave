# Proposal: simple automatic routing of the matrix

Status: idea, not started.
Start with the spike in stage 0.
Stop there if the spike shows that simple rules do not route the layout.

## Problem

The wiring of the keyplate is hand-routed.
`ergogen/wave.wiring.yaml` holds the coordinates of every trench vertex and every diode pocket.
The coordinates do not follow the layout, the dimensions or the print profile (R-36).
Each change needs a visit to the visual editor, where the vertices that miss their terminals are moved by hand.

Example: the fit coupons raised `plate_clearance` from 0.02 mm to 0.05 mm.
The plate got 0.03 mm smaller, and the wall of one diode pocket fell from 0.80 mm to 0.78 mm.
The fix was to move one pocket by more than 2 mm and one trench end by hand.

The machinery for this is large:

- `src/duality_wave/wiring/` is about 1,300 lines.
- The editor (`scripts/wiring_editor.html`, `scripts/wiring_editor.py`) is about 1,000 lines.
- The wiring file is 430 lines.
- The wiring tests are about 300 lines.
- `docs/WIRING.md` explains the file and the editor.

Before commit 2e77393 the keyplate had a simple router of about 90 lines (`_cut_connectors` in `builders/keyplate.py`).
It cut a 2 mm wide channel along every column and every row of switch posts, between the clusters and to the XIAO.
It had no diodes and no checks, but the routing itself was probably fine!


## Idea

Keep what the hand-routing learned: diodes, narrow trenches, the checks and the channel.
Replace the hand-placed coordinates with a few simple rules that compute them from the layout.

The checks in `duality_wave/wiring/check.py` stay.
They are the oracle for the rules.
A rule set is good when the checks pass on both halves.

## Design

### Trenches

The coupon result is 0.8 mm wide and 1.2 mm deep (`trench_width`, `trench_depth`).
One enamelled wire of 0.3 mm lies in a trench.
There is room for two wires if a net ever needs it.
Do not change the profile.

### Diode pockets

The pocket of a diode lies beside the cutout of its key.
13 of the 17 notches of the left half already have the same values: side -1 and y = -1.5 mm.
The rule:

1. Start with side -1 and y = -1.5 mm for every key.
2. If the pocket breaks a wall rule, try other values of y in steps of 0.25 mm, moving away from the start value, then the other side.
   The wall rules are the walls to the cutouts, the outline, the screws and the other pockets.
3. Take the first value that passes.
4. If no value passes, stop the build with a message that names the key.
5. List the diodes whose anode lead crosses the cutout, as the check does now. They need a sleeve.

### Nets

The nets stay as they are in `wiring/nets.py`: one per column, one per row, the thumbs as the last row.
The terminals stay too: the contact p1 for a column, the cathode end of the diode for a row.

### Trenches of the matrix

A column net is one trench through the contacts p1 of its keys, from the lowest key to the highest, and then to the channel.
A row net is one trench through the cathode ends of its diodes, and then to the channel.
Where a straight piece would break a keep-out or a wall, add one vertex that goes around the obstacle.
Round the corners as `wiring/rounded.py` does now.

### Channel, power switch, top face

These stay as they are.
The channel and the two power trenches are few and fixed.
Leave them in the wiring file, or compute them from the XIAO position.
Decide this in stage 1.

## Stages

### Stage 0: spike

Write a script that applies the rules for the left half and the right half.
Run the checks on the result.
Report the violations per rule and per net.

Decision gate:

- Most nets pass without a hand fix: go on.
- Many nets need a fix: stop.
  Keep the editor and the file.
  Use only the diode rule, to write the notches.

### Stage 1: generator

The script writes `ergogen/wave.wiring.yaml` in the format that exists today.
Add a task for it.
The builder, the checks and the editor stay unchanged.
Hand fixes in the editor are still possible.
The risk is low, and nothing is deleted.

### Stage 2: remove the hand routing

Do this only when the generator needs no hand fix after a few changes of the layout and the print profile.

- The build computes the routing.
- A small file holds the exceptions, for example one notch that needs a different y.
- Delete the editor, its tests and the editor parts of `docs/WIRING.md`.
- Keep the checks, as an assertion at build time.

## Work to do

1. Stage 0.
2. Decide at the gate.
3. Stage 1, with the task and a short section in `docs/WIRING.md`.
4. Reword R-36 in `docs/SPEC.md`: the file no longer holds the coordinates of every vertex.
   R-37 to R-42 describe outcomes and can stay.
   Do not change a requirement without asking.
5. Tests, following `AGENTS.md`:
   - The generated wiring passes the checks on the real layout. This catches a collision or a thin wall that would waste a print.
   - The diode rule on a small plate built in the test file. This guards the branches of the rule.
6. Stage 2, if the gate allows it.

## Open questions

- Does a wire that crosses a switch cutout work?
  A straight line from one contact to the next crosses the cutout of the key between them.
  The old connectors did the same.
  Check how they behaved on the old print.
- Can a row wire reach the next cathode end in a straight line?
  The cathode end lies on the -X side of its key, so a straight piece may cut through the cutout of the next key.
  The hand-routed file goes around these cutouts.
  The spike must show how many detours the rules need.
- Is crossing of a row trench and a column trench acceptable?
  Enamelled wire is insulated, and R-40 forbids only parallel runs closer than 0.5 mm.
- Where should the channel and the power trenches come from?

## Risks

- The keyplate is tight.
  Simple rules may fail near the outline and in the thumb cluster.
  The thumb keys take the column of the nearest free matrix column, which is an unusual net.
- Without the editor there is no visual way to repair a bad result.
  The exception file is the fallback.
- An automatic route is less tidy than a hand route.
  It may use more of the channel.
- The wiring has been tested with coupons only.
  No keyplate with the current routing has been printed yet.
  Print one before you decide that the hand routing is a problem.
