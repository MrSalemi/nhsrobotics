# NHS Robotics — Project

Home folder for the robotics curriculum. Three files:

- **`STATUS.md`** (this file) — what is being worked on right now.
- **[DECISIONS.md](DECISIONS.md)** — settled calls, numbered and permanent.
- **[REFERENCE.md](REFERENCE.md)** — durable knowledge: guide production, what the course
  teaches and why, measured hardware behaviour, and the silent failure modes.

## Where these live, and why it matters

**These three files live in `robotics`, the robotics repo.** Ray moved them
here on 2026-08-09, out of `Class Development`.

The reason is the rule, not the tidy-up: **`Class Development` holds more than
one class.** Physics and Engineering are in there too, and each class needs its
own threads and its own history. A single `PROJECT.md` at the top of a folder
shared by three courses would mix them, and a thread about Physics would open
by reading the state of Robotics.

So: **never put `STATUS.md`, `DECISIONS.md` or `REFERENCE.md` in
`Class Development`.** Each class keeps its own set, in its own home.

## Folders involved

- **`robotics`** (`~/vaults/robotics`) — **this folder, and home
  for the project.** The folder was renamed from `nhsrobotics`; the GitHub
  repo is still `mrsalemi/nhsrobotics`. Older DECISIONS entries and memory
  notes that say `nhsrobotics` mean this folder. The code: student scaffolds in `projects/`, reference
  answers in `solutions/`, the shared library in `nhs_lib/`, guide source in
  `guides/`, the builder symlinked as `shared/`, the
  testbench in `tests/`. Guides are generated from the markdown in `guides/`
  and never hand-edited. **The
  repo is also the Obsidian vault** — see [DECISIONS #35](DECISIONS.md).
- **`~/vaults/shared`** — the guide builder, `MrSalemi/vault-shared`, cloned
  once and linked into every vault. Not a submodule — see
  [DECISIONS #45](DECISIONS.md). Every vault lives directly under `~/vaults/` on
  both machines so that `../shared` resolves the same way on each.
- **`Class Development`** — the documents, and NOT home. Deployed robotics
  guides land in `Robotics/Project Guides/`, retired old-voice guides in its
  `Previous Versions/`, capstone specs and the pacing plan under `Robotics/`,
  and the school calendar at the top level. Physics and Engineering also live
  there and are out of scope for this project.

  It is one Drive folder owned by `rdsalemi@gmail.com` and shared to
  `rsalemi@natickps.org`, so its local path differs per machine — `My
  Drive/Teaching/Class Development` at home, `.shortcut-targets-by-id/<id>/Class
  Development` at school. ~~The builder finds it by searching rather than by a
  stored path; see [DECISIONS #45](DECISIONS.md).~~ — 2026-10-23: superseded.
  The builder reads `CLASS_DEV_DIR`, set once per machine in `~/.zshrc`; see
  [shared/TOOLS.md](shared/TOOLS.md) §4.

**The Cowork project mounts exactly these three, and nothing else:**

```
robotics             the work
shared               the builder, reached from the vault by symlink
Class Development    where -d deploys
```

**`Classroom` is not `Class Development`.** Google Drive holds a separate
`My Drive/Classroom`, and adding that one instead leaves a thread unable to
deploy while everything looks mounted. On 2026-09-04 a thread spent several
exchanges on this. If `ls` on the mount root shows `Classroom` and no
`Class Development`, the wrong folder is in Context.

A Context folder added mid-thread does not appear — the mount set is fixed
when the session starts. Change it, then start a new thread.

`shared` has to be its own entry. The vault reaches it through
`shared -> ../shared`, and a symlink resolves only to something that is also
mounted — mounts land side by side under one root, so `..` from inside the
vault finds the others.

`Class Development` is needed only because a *thread* deploys. ~~`build-all.sh`
searches `$HOME/Library/CloudStorage` and `/sessions/*/mnt`; on Ray's Mac the
first finds it, but in a thread's sandbox `$HOME` has no `Library`, so only the
mount can match.~~ — 2026-10-23: superseded. `build-all.sh` reads
`CLASS_DEV_DIR` and searches nothing; a thread sets it to the mount (see
Sandbox setup). Drop it from Context if deploying becomes Ray's job alone.

~~Mount `~/vaults` rather than a single vault.~~ — 2026-08-30: superseded. A
Cowork project takes several Context folders, so the three above are named
directly. Mounting `~/vaults` also works but hands every project all five
courses and lists `robotics` twice.

## Sandbox setup

Nothing per-session. Per *machine*, the guide pipeline needs `node`, `soffice`
(LibreOffice), `pdftoppm` (Poppler), `mpremote`, the **Carlito** font, and
`~/vaults/shared/node_modules` from one `npm install`. Both of Ray's Macs were
brought to matching versions on 2026-08-30. **The school network blocks npm**, so `npm install` has to happen at home.
GitHub is not blocked for Ray at school (Ray, 2026-11-29).

Full list with verified versions, and why each is needed, is in
[shared/TOOLS.md](shared/TOOLS.md) §3. Check any machine with:

```bash
for t in node npm git soffice pdftoppm mpremote; do
  printf "%-12s " "$t"; command -v $t >/dev/null && echo ok || echo MISSING
done
printf "%-12s %s\n" carlito "$(fc-list | grep -ic carlito) faces (want 4)"
[ -d ~/vaults/shared/node_modules ] && echo "node_modules ok" || echo "node_modules MISSING"
```

~~The fonts Carlito **and Roboto Mono**.~~ — 2026-08-30: Roboto Mono is no
longer used. See [DECISIONS #46](DECISIONS.md).

`build-all.sh` now catches a missing `node_modules` itself and prints the
command, instead of dying in a node stack trace.

**A thread that deploys** has no `CLASS_DEV_DIR` in its shell. Point it at the
mount for each run, from `guides/`:

```bash
CLASS_DEV_DIR="$HOME/mnt/Class Development" ../shared/build-all.sh -d p09.md
```

## Current unit

**2026-12-15: P10 The Line Racer is finished. P11 Rock, Paper, Scissors is
the current build, and the class is working it now.** P11's guide V06, scaffold V05 and solution V07 are
deployed. Robots now pair over the radio with `sb.pair()`; the roster is gone
([DECISIONS #64](DECISIONS.md), [docs/radio_connection.md](docs/radio_connection.md)).
A robot keeps its number in NVS. One with no number asks "Which bot am I?"
the first time it runs, so students set their own; only
`init_bot/set_bot_number.sh -c` clears one.
~~Not yet run on a robot: first check is `./set_bot_number.sh 7`, then `-c`,
on one robot, then sync the new library to every robot.~~ — 2026-12-15:
superseded, no numbering pass is needed; ~~Ray syncs each robot with
`./initialize_robot.sh -d nhs_robot` as students line up~~ — 2026-12-18:
superseded, Ray runs `./initialize_all.sh -d nhs_robot` and swaps each robot
out when its Nano LED turns green ([DECISIONS #65](DECISIONS.md)). Students
pick their number on the first run.
Students had made little progress on scaffolds V01-V03, so they restart from
scaffold V05 after the sync (Ray, 2026-12-15).


**This repo also carries the Physics and Engineering robot payloads.**
~~`init_bot/` holds four source trees — `nhs_robot`, `phy_robot`, `eng_bot`
and the `factory_alivk` archive — and all three live ones point `lib` at
the same `../../nhs_lib`.~~ — 2026-12-19: `init_bot/phy_robot/` is gone
([DECISIONS #66](DECISIONS.md)). Physics programs (`marsRoverDrop.py`, `move.py`) live in `physics/`,
symlinked into `init_bot/nhs_robot/physics` alongside `lib`, `projects`, and
`tests`. (`STATION_CARD.md` moved to `physics/guides/unit-01/`.)
`init_bot/` holds `nhs_robot`, `eng_bot`, and the `factory_alivk` archive.
So a physics program is built and synced from here even though the physics
*course* lives in the `physics` vault.

~~As of 2026-09-04 `phy_robot` boots into `accelerator.py`, the lesson 1.8
constant-acceleration activity~~ — 2026-09-08: superseded. `accelerator.py`
became **`move.py`** and grew from one acceleration profile into three
selectable modes — STOPPED, CONSTANT and ACCELERATE — picked with
left/right and locked with OK, so one program serves three stations.
~~`phy_robot/main.py` imports `move`. `marsRoverDrop.py` is still on the
robot and is wanted later.~~ — 2026-12-19: `phy_robot/` is removed. Both
`marsRoverDrop.py` (V10, for Physics Lab 05.06) and `move.py` sit in
`physics/` on every synced `nhs_robot`; import `physics.marsRoverDrop` or
`physics.move`, or copy into `/workspace`.

**P00 First Lights is new, and P08-P09 have still never been run on a robot.** — 2026-10-11: P07 has run on real robots, and the class has already turned it in, ahead of the sheet (Ray).

P00 was written 2026-08-29 as a day-one project that needs nothing but a USB
cable — no WiFi, no browser, no Bluetooth, no controller. Four steps in one
loop: left red / right green, swap, both yellow, dark. The one real idea is
that yellow is not on the list of colors and has to be made from red plus
green. The three setup lines are GIVEN here and typed by hand in P01.

Numbering it zero was deliberate — nothing above it moved, so no guide, scaffold
or cross-reference was renumbered.

**P00 is on the robots and its guide is deployed.** It has not been taught, and
it is not in the calendar.

| # | Project | State |
|---|---|---|
| P00 | First Lights — two LEDs, a pattern, and a USB cable | Guide V01, scaffold V01, solution V01. Deployed and on the robots. Never taught. |
| P07 | The Parking Sensor — seconds on the OLED, blink rate from distance, then drive | Guide V08, scaffold and solution written. Run on real robots; turned in by the class as of 2026-10-11. |
| P08 | The Security Bot — patrol, stop and warn, and run away. Introduces the state machine | Guide V05, scaffold V04, solution V04. Being taught now, due 10/30. |
| P09 | The Sumo Bot — patrol, turn at the rim, plus two states the student designs | Guide V05, scaffold V05, solution V05 (WORK 1 only). Deployed. Never run on a robot. |
| P10 | The Line Racer | Finished. |
| P11 | Rock, Paper, Scissors — two robots pair over the radio and play | Guide V06, scaffold V05, solution V07. Deployed. Radio library not yet run on a robot. |
| P12 | Follow the Leader — radio broadcast, sender filter, 6 LEDs, FLEX out-and-back dance | Guide V02 (6 pages, 4 illustrations), scaffold V01, solution V01, leader script V01. Deployed. Not yet run on a robot. |

**P08 is no longer the line-sensor project.** Line alignment moved to Term 2 —
see [DECISIONS #26](DECISIONS.md). Its solution is parked at `solutions/sol1x_line_alignment.py`.


## What's done

**2026-12-24 — BMA400 hardware FIFO driver and `marsRoverDrop.py` V12 live-tested.**

- **`nhs_lib/nhs_robotics/bma400.py` V04** (zero-dependency; no SparkFun Python/MicroPython BMA400 package exists): shares `OLED.i2c` at 400 kHz (`peripherals.py`), exported from `nhs_robotics/__init__.py` (V06). Uses the chip's 1 KB hardware FIFO (`0xE0` continuous 12-bit XYZ ring buffer, `0xB0` flush) with FIFO-specific `LSB[3:0], MSB[11:4]` decoding and stride-7 `0x9E` header alignment for wrapped buffers.
- **`dev/bma400_drop_test.py` V05** and **`physics/marsRoverDrop.py` V12**: switched Lab 05.06 to BMA400 FIFO only (no built-in IMU fallback; shows `NO BMA400` + red LED if unplugged), `SAFE_FORCE_NEWTONS = 30.0 N` (`15.0 G`), `TOUCHDOWN_TRIGGER = 3.5 G`, and a ~50 ms console waveform printout. OLED matches the Lab 05.06 sheet (`Peak: __ N`, `Limit: 30.0 N`, `STATUS: SAFE` / `FAIL` + skull). All three files wrapped to PEP 8 (≤ 79 chars).
- **Hardware drop results (0.20 kg, padded blue tray):** `Rest: 0.99 G` (live and FIFO); bare/clipped `50.7 N (25.4 G)`; quick folded paper pad `10 cm -> 21.2 N` (rising to `32.7 N` as crushed), `15 cm -> 22.3–29.0 N`, `20 cm -> 33.1–34.2 N`; bubble-wrap airbag in ziplock `25.8–27.9 N` (`SAFE`, smooth bell curve).
- **Tests:** 8 BMA400 checks in `tests/regression_bma400.py` wired into `run_host_regression.py`; 11 MarsRover checks in `tests/regression_mars_rover.py` V02 (including missing-BMA400 error exit). Host suite: **201 pass, 0 fail, 9 skip** (solution suite: **88 pass, 0 fail, 9 skip**).
- **`shared/RAY.md` V13:** added PEP 8 rule for all Python code.

**2026-12-20 — Project 12: Follow the Leader built, illustrated, and deployed.**

- **P12 guide V02** (6 pages, 3 duplex sheets, deployed to Drive `Project Guides/`), **scaffold V01** (`projects/p12_follow_the_leader.py`), **solution V01** (`solutions/sol12_follow_the_leader.py`), and **leader script V01** (`solutions/leader_p12_colors.py`).
- **Four B&W-legible illustrations** in `guides/images/`: `p12_broadcast.png`, `p12_colors.png`, `p12_nesting.png`, and `p12_flex_moves.png` (added after the 3-role gauntlet review flagged nesting, solid/dashed key, and blank page 8).
- **Guide illustration rule** recorded in `shared/RAY.md` (V09), [DECISIONS #68](DECISIONS.md), and `review-gauntlet/SKILL.md` (V04): illustrate guides where pictures clarify concepts, and the gauntlet's Student judge checks image existence and effectiveness.
- **Tests:** 5 checks in `tests/regression_p12.py` wired into `run_solution_regression.py` (mutation-tested leader filter and FLEX return move), and `p12.md` added to `tests/regression_guides.py`. Host suite: **193 pass, 1 fail (pre-existing P10 obstacle check), 9 skip**.

**2026-12-19 — `phy_robot/` removed into `physics/`, and `marsRoverDrop.py` V10.**

- **`init_bot/phy_robot/` is deleted** ([DECISIONS #66](DECISIONS.md)).
  `marsRoverDrop.py` and `move.py` moved to `physics/`, symlinked as
  `init_bot/nhs_robot/physics -> ../../physics`. `STATION_CARD.md` moved to
  `~/vaults/physics/guides/unit-01/`.
- **`physics/marsRoverDrop.py` V10:** fixed fatal `oLED` import
  (now `OLED`, checking `self.oled.display is not None`), switched
  `GRAVITY_EARTH` to `10.0` (limit `5.4 N` matching `g = 10 m/s²` on
  `L0506.md` V08), made `get_g_force()` None-safe, kept `initial_g` as the
  starting `max_g_seen`, dropped the OLED write during the 500 ms capture
  window, polled with `sleep_ms(1)`, rounded the `SAFE`/`FAIL` comparison to
  match the displayed 1-decimal numbers, shortened line 1 to `Peak: X.X N`,
  and added Cancel exits plus a non-blocking result blink loop.
- **Tests and docs:** added `get_accelerations()` and `OLED` fakes to
  `tests/tb/` and 11 checks in `tests/regression_mars_rover.py` wired into
  `tests/run_solution_regression.py` (mutation-tested `initial_g` retention
  and rounded `SAFE`/`FAIL` boundary). Updated `regression_move.py`,
  `regression_initbot.py`, `init_bot/setup_bot.sh`, `init_bot/README.md`,
  and `REFERENCE.md`.
- **Hardware drop test:** raw `mpremote` logs showed the Alvik's STM32
  firmware locks the built-in IMU at `±2.0 G` per axis and ~50 Hz (~20 ms
  packets). Ray ordered a SparkFun BMA400 Qwiic accelerometer (`±16 G`,
  `800 Hz`, I2C `0x14`). [DECISIONS #67](DECISIONS.md).

**2026-12-18 — `initialize_all.sh` keeps watching, and P11 guide V06.**

- **`initialize_all.sh` V04** syncs every robot plugged in, then keeps
  watching until Ctrl-C. A finished robot's Nano LED turns green and the
  script prints `DONE: Bot 7 on <port>` (or the port alone if it has no
  number). A failed sync turns red, is not retried until unplugged, and the
  rest go on. Runs from any folder and is safe to source.
  [DECISIONS #65](DECISIONS.md).
- **Six new checks** in `tests/regression_initbot.py` (V12), each
  mutation-tested. Host suite 177 pass, 1 fail (the old P10 obstacle check),
  9 skip.
- **P11 guide V06**, deployed: Step 2 now says the radio check at the top of
  the loop already fills in `their_pick`, so `WAITING` only looks at it.
- **To run a solution on a robot**, copy it as the student file the guide
  names and point `main.py` at it: `/workspace/p11.py` and
  `import workspace.p11`. Lowercase matters; the robot's file system tells
  `P11` and `p11` apart.

**2026-12-15 — P11 rebuilt, and robots pair over the radio.**

- **P11 guide V05, scaffold V05, solution V07**, deployed. The guide explains
  the game and the state machine first; WORK 1-3 are marked in one place in
  the scaffold and are build steps, not grading points.
- **The roster is gone** ([DECISIONS #64](DECISIONS.md)). New `memory.py`
  (NVS) and `pairing.py`; `radio.py` V04 and `superbot.py` V08 add
  `sb.pair()`, `sb.send()`, `sb.broadcast()`, `sb.receive()`.
  `register_bot.sh` and `roster.py` are deleted; `set_bot_number.sh` is new.
  Design in `docs/radio_connection.md`.
- **Tests:** `regression_pairing.py` runs several robots on a simulated radio
  (`tests/tb/air.py`); every check is mutation-tested. Host suite 171 pass,
  1 fail (the P10 obstacle check, which was failing before), 9 skip.
- **Review gauntlet:** student, PEP, architect and Ray judges all gave a
  thumbs up in round 3.

**2026-10-22/23 — P09 rebuilt as the term-ending project, and the tests that
would have caught its breakage.**

- **P09 had been broken since P08 V04 (10/20).** Its guide quoted an
  `ADVANCING` state and a retreat with no back-up that P08 no longer had, and
  its scaffold used a gamepad that [DECISIONS #7](DECISIONS.md) bans. A
  student agent read it cold and found 37 problems.
- **P09 V05** is the design in [DECISIONS #60](DECISIONS.md): students write
  WORK 1, design WORK 2 and WORK 3 from a menu, and invent a state for the
  FLEX. The match starts on OK, P04's pattern. The catch-all comes last.
  A second student agent built the whole project from the guide alone; its only
  struggles were in designing its own states, which is the point.
- **`tests/regression_guides.py`** fails when a code block in P09 is no longer
  in an earlier guide or P09's own scaffold, or when the guide names a constant
  no scaffold defines. Run against the old P09 it reports four stale quotes.
- **The P09 testbench** now checks: stays in the ring for a minute, turns at the
  rim while shoving, waits for OK, Cancel works before the start, the 19 cm floor
  echo changes nothing, and no `RobotGamepad`. Every check mutation-tested.
  Host suite 64 pass, 0 fail, 9 skip.
- **The builder keeps a colon lead-in with what it introduces** —
  [DECISIONS #62](DECISIONS.md). And `preflight.sh` writes its CI log to a fresh
  temp file; a stale `/tmp/preflight-ci.log` owned by another user had made the
  gate fail for good.
- **P08's scaffold** no longer says an empty view reads 999; it reads the floor
  at about 19 cm.
- **Things 3:** "Measure the sumo ring" for 10/27, and "Move P08's catch-all
  else out of WORK 1" for 1/19, the first day of midterms.

**2026-09-14 — the constant-speed robot slowed down, and the Nano LED
started counting the seconds.**

- **CONSTANT is 5 cm/s, not 10.** Ray watched it on the floor and it ran
  about twice as fast as the printed table said. Marks are now
  5/10/15/20/25/30 cm. **Only that mode changed** — both ACCELERATE runs
  are exactly the numbers they were. See [DECISIONS #53](DECISIONS.md).
- **Nothing in the code explains the 2x.** The whole chain was read: the
  program asks in cm/s, the Alvik library converts cm/s to mm/s
  correctly, and its wheel diameter and max-RPM constants match the
  hardware spec. The run loop is closed on `get_pose()`, so it should
  already absorb any delivery-ratio error on its own, and it did not.
  That is the open question, not the speed number.
- **The Nano LED marks each second with its own colour** — white at the
  go, then red, yellow, green, cyan, magenta on seconds one to five. The
  last colour holds three seconds and **going out** is the "run over,
  reset it" signal. Students were losing count watching a moving robot.
  [DECISIONS #54](DECISIONS.md).
- **`tests/regression_move.py` covers all of it**, including that the six
  signals are distinct and none reads as white. Solution suite 42 pass /
  0 fail / 9 skip; host 58 / 0 / 9.

**2026-09-08 — `accelerator.py` became `move.py`, with three modes.**

Never written down at the time; recovered from the code and the commit
log on 2026-09-14.

- **Three selectable modes in one program** — STOPPED, CONSTANT,
  ACCELERATE — so the three stations run the same file. Left and right
  step through, OK locks one in, and the only way back to selection is a
  restart.
- **A three-flash countdown on the Nano LED**, on a 600 ms beat, with the
  robot starting on the fourth beat. An accelerating robot is invisible
  for its first half second, so the start has to be announced rather than
  watched for.
- **The countdown works to absolute deadlines**, not by adding up sleeps.
  Reading a touch pad is an I2C round trip and is not free, so adding
  sleeps ran each beat long and the error compounded — on the robot the
  beat came out at 723 ms instead of 600. `reset_pose()` also moved to
  *before* the countdown, because it is a round trip too and it was
  delaying the go light.
- **Run extended to 6.5 s with readings to 6 s**, and the forwards
  acceleration set to 1.5 cm/s² so the last reading stays clear of the
  speed ceiling.
- **`initialize_robot.sh` is at v33**, not v31: v32 restored the exec bit
  and moved to single-bracket `=`, v33 made the script safe to source.

**2026-09-04 — the physics accelerator, and the sync stopped deleting the
robot's driver.**

- **`init_bot/phy_robot/accelerator.py` V01 is written and on one robot.**
  Physics lesson 1.8: marks at 10/20/30/40/50 cm beside a metre stick, the
  robot's own touch pads for UP, DOWN and CANCEL, no OLED, brake at 52 cm so
  neither run stops on a mark somebody is timing. UP runs from rest at
  +0.010 m/s², DOWN from 0.080 m/s at −0.005 m/s². Both numbers were forced
  by the robot's top speed and by Ray's requirement that the two runs not be
  mirrors — see [DECISIONS #49](DECISIONS.md). `phy_robot/main.py` now
  imports it instead of `marsRoverDrop`.
  — 2026-09-08: the file is `move.py` now and the activity is three modes
  rather than two runs. The acceleration figures above still stand; the
  constant-speed mode joined them and was halved on 2026-09-14.
- **It steers on the pose rather than commanding speed.**
  [DECISIONS #50](DECISIONS.md). Simulated times land within 0.09 s of the
  profile at every mark, which is inside what a student can read.
- ~~**`tests/regression_accelerator.py`** — eleven checks~~ — renamed
  `tests/regression_move.py` with the program. It is well past eleven
  checks now, every one mutation-tested, folded into
  `run_solution_regression.py` and therefore into the host suite.
- **The testbench's model of the 0.21 s lag changed.**
  [DECISIONS #51](DECISIONS.md). It used to stop the robot dead for 210 ms
  after *any* command change, which makes a ramp impossible. It now slews.
  `plant.py` also gained a `max_speed_cms` knob, because without one the sim
  accelerates forever and a profile that saturates on the real floor passes
  every check.
- **`initialize_robot.sh` refuses to run on a broken symlink.** It was v31
  here; it is **v33** as of 2026-09-08.
  [DECISIONS #52](DECISIONS.md). Its banner also said v29 while the header
  said v30; fixed. Four laptop-side checks in
  `tests/regression_initbot.py`, one of which reads the three real source
  trees as they sit on disk.

~~**Nobody has run `accelerator.py` on the floor.**~~ — 2026-09-14: Ray
has now run `move.py` on the floor. That is how the constant-speed
problem was found.

**2026-08-29 — the builder stopped being a submodule, and the guides got their
fonts and spacing settled.** A long session; the detail is in DECISIONS #45 and
#46. In short:

- **`shared/` is a symlink to `../shared`, one clone at `~/vaults/shared`,
  linked into all five vaults.** A submodule is right for code you consume and
  wrong for code you author — every builder edit had cost two commits in two
  repos plus a pointer bump per vault, on top of a preflight for detached HEAD,
  missing fetch refspec, and a stale checkout. [DECISIONS #45](DECISIONS.md).
- **The builder finds Class Development by searching** `~/Library/CloudStorage`
  for the folder named in `deploy.txt`, which now holds the whole path
  (`Class Development/Robotics/Project Guides`). One line works on a machine
  that owns the folder and on one that reaches it through a shortcut.
- **Guides are set in Carlito and Courier New, at 1.2 line spacing.** Both
  earlier choices — Calibri and Roboto Mono — rendered differently on Ray's two
  Macs, and the Roboto Mono failure was silent: school fell back to a serif
  *proportional* face for code and the build reported success.
  [DECISIONS #46](DECISIONS.md).
- **`guides/worksheet.js` had been broken since 2026-08-16**, still pointing at
  `../builder/` after the move to `shared/`. Fixed.
- **All ten guides plus the worksheet rebuilt and deployed** from one machine,
  so Drive is internally consistent for the first time today.

**2026-08-30 — the builder documents and defends itself.** Same session, into
Sunday morning.

- **[shared/TOOLS.md](shared/TOOLS.md) is new** — the operator manual, as
  opposed to `README.md`'s user manual. Every tool and how it is invoked, what
  makes a guide stale, how to add a check, the external programs and fonts with
  verified versions, how deploy finds Class Development, and the push gate. It
  ends with a list of everything that has bitten. `start-thread` now reads it.
- **`shared/preflight.sh` is the gate, and a `pre-push` hook runs it.** It
  checks the tools, checks the installed tree matches `package.json` the way
  `npm ci` will on the runner, then runs the suite twice: as the machine is, and
  with `NO_SOFFICE=1`, which is what CI sees. **`build-all.sh` wires the hook
  itself** on the first build after a clone, so there is nothing to remember.
- **The GitHub Action was red and is green.** A check added with the `folder:`
  feature ran a real `-d` deploy, so it needed LibreOffice, which the runner
  deliberately does not have. PDF-dependent checks now report `SKIP` by name.
  The workflow also moved off node 20, which GitHub has deprecated.
- **Two silent bugs found and fixed.** `math.js` was missing from
  `BUILDER_FILES`, so editing it left every guide reporting "up to date" and the
  change never appeared. And a check hunted for tools in a hardcoded list of
  directories, which stopped finding `node` the moment it moved to Homebrew —
  it then withheld node from its own fixture and failed naming the wrong tool.
- **`start-thread`, `close-out-thread` and `save-memory` take the vault from
  the project instructions** rather than scanning for `STATUS.md`. Scanning
  found one when a single vault was mounted and five when `~/vaults` was; the
  project already knows which course it is. Named, or ask — see
  [DECISIONS #47](DECISIONS.md).

- ~~**The builder is now a shared submodule at `builder/`**, the same repo and
  the same commit Engineering uses~~ — 2026-08-29: superseded. It is a symlink
  to a sibling clone now, not a submodule, and the path is `shared/` not
  `builder/`. See [DECISIONS #45](DECISIONS.md). The rest of #43 still stands:
  `guide_builder/` is gone, the guides and their pictures are in `guides/`, and
  one builder serves every course. [DECISIONS #43](DECISIONS.md).
- **The worksheet is generated and deployed with the guides.**
  `guides/worksheet.js` is the source and writes
  *Robotics_Project_Worksheet.pdf*; `guides/extras.txt` gets one
  `build-all.sh -d` to remake and deploy the guides and the worksheet together.
  It used to exist only in Drive as a `.docx`, with no source anywhere.
  [DECISIONS #44](DECISIONS.md).
- **P01-P06 are rebuilt and in the new voice.** Version and approval status
  live in [REFERENCE.md](REFERENCE.md) in this folder. P04 is rebuilt but Ray has not
  approved it.
- **Dates live in the Red Blue 2627 sheet.** Read it directly. The
  `CALENDAR.md` copy was retired 2026-12-17 (planning DECISIONS #45).
  There is still **no P10 anywhere in the sheet.**
- **Term 1 is 22 Red class days, 8/28-10/30** — counted from the sheet.
- **P09's build window is two periods**, with the battles now on 11/3 and 11/5.
  P08 Due sits on 10/26 with no work days scheduled before it. Every other project in the course also gets two periods;
  P07 gets three.
- **P07 is written and built.** Named *The Parking Sensor*. Guide V08 deployed to
  Project Guides at 8 pages (4 sheets), `projects/p07_parking_sensor.py`,
  `solutions/sol07_parking_sensor.py`. WORK 1 is now a seconds clock on the OLED,
  not a distance readout — see [DECISIONS #18](DECISIONS.md). **Nobody has run it on a robot.**
- **P08 The Security Bot is written.** Guide V04 at 8 pages (4 sheets),
  `projects/p08_security_bot.py`, `solutions/sol08_security_bot.py`. Four
  states, one elif tree. The retreat blocks on `move()`/`rotate()` because
  nothing needs watching during it — [DECISIONS #28](DECISIONS.md). The FLEX is a fifth state,
  `PEEKING`, implemented in the solution and marked so it can be cut in one
  edit.
- **P09 The Sumo Bot is written.** Guide V01 at 6 pages (3 sheets),
  `projects/p09_sumo_bot.py`, `solutions/sol09_sumo_bot.py`. Three states plus
  a guard above the tree — [DECISIONS #30](DECISIONS.md). It is a capstone in style: the guide
  prints code from P03, P04, P06 and P08 and the student adapts it, rather than
  printing the lines to type — [DECISIONS #29](DECISIONS.md).
- **The line-sensor threshold was measured**, 2026-08-09, marker on white paper:
  white reads about 50, a sensor on the line reads 300-650. `LINE_THRESHOLD = 200`.
  During rotation all three sensors swing 50-350. See [DECISIONS #21](DECISIONS.md). Still true;
  it now belongs to the Term 2 project.
- **The `GIVEN:` comment convention was extended to P01-P06 scaffolds.** Comments
  only; no code changed, so the approved guides still match.
- **`projects/` and `solutions/` hold P00-P09, and nothing else.**
  ~~Everything from P10 up is in `old_projects/` and `old_solutions/`.~~ —
  2026-08-29: those folders were deleted. They lived *inside* `projects/`, which
  is symlinked onto every student robot, so ten dead scaffolds with colliding
  numbers were shipping to the class. Git has them: they were moved in
  `09df78d`, so any file is recoverable with
  `git show 09df78d^:projects/p10_traffic_light.py`.
- **The solution testbench covers P08 and P09.** `tests/tb/plant.py` V02 gained a
  `Target` — stand, flee, chase or glued to the robot's nose, visible only
  inside a 30 degree cone — and a ring, so the line sensors read black-high
  inside and white-low on the rim. Nine new named tests. `run_solution_regression.py`
  reports 13 pass, 0 fail, 9 skip; `run_host_regression.py` reports 20 pass,
  0 fail, 9 skip. See [DECISIONS #22](DECISIONS.md) and [#31](DECISIONS.md).
- **A missing HuskyLens is no longer reported as an error.** `nhs_lib` change
  plus a test that patches the driver rather than poking I2C — [DECISIONS #32](DECISIONS.md).
- **`initialize_robot.sh` is at v30.** It strips `__pycache__`, `.DS_Store` and
  stray `.pyc` from the staging copy, and deletes them from the robot ahead of
  the whitelist check — [DECISIONS #33](DECISIONS.md).

**2026-08-12 — the guides became PDFs and the repo became a vault.** None of
this changed a word of any guide; all nine still render identically to what was
approved.

- **The printed guide is a PDF.** Word left the chain entirely: a `.docx` is
  built in a temp folder, converted, and deleted. The nine `.docx` files are out
  of `Project Guides` and into its `Previous Versions`.
  [DECISIONS #36](DECISIONS.md).
- **Built guides are no longer committed.** The markdown is the source and the
  build reproduces it. [DECISIONS #37](DECISIONS.md).
- **`build-all.sh` v04 skips guides that are already current**, the way make
  does, and takes `-f` to force. A full no-op run is under a second instead of
  about a minute. [DECISIONS #38](DECISIONS.md).
- **The builder understands links and Obsidian image embeds**, and a link prints
  as its label only. [DECISIONS #39](DECISIONS.md).
- **Pictures are capped at 6.5 × 4.5 inches** and no longer chain together
  across a page break. [DECISIONS #40](DECISIONS.md).
- **`shared/test-build.js`** — no robot and no Word, building into a temp
  folder. It was 26 checks when written; it is well past 300 lines now and
  covers deploy behaviour, page layout, math and idempotence. Run it after any
  builder change. [DECISIONS #41](DECISIONS.md).
- **The three project files carry real links now**, and `Home.md` is the vault's
  front door.

**Current page counts, measured 2026-08-29:** P00 6, P01 8, P02 8, P03 8, P04 8,
P05 8, P06 10, P07 8, P08 10, P09 6. That is **40 sheets per student**, duplex,
up from 31.

The guides grew when the builder came forward to `aa57c06`, Ray's 2026-08-20
print-readability change: 12pt body, open line spacing, left-aligned rather
than justified, following the British Dyslexia Association's print guidance and
WCAG 1.4.8. Written for Engineering and inherited by Robotics on 2026-08-29.
The 12pt and the ragged right are kept as written; the spacing was cut from 1.5
to 1.2 after comparing rendered pages, which gave back four sheets a student and
reads better. See [DECISIONS #46](DECISIONS.md).

## What's open

**Lab 05.06 BMA400 integration (`physics/marsRoverDrop.py`)** — 2026-12-19.
~~grab a Qwiic cable from school, plug the ordered SparkFun BMA400 (`0x14`) into the Alvik's second Qwiic port, add BMA400 I2C reads to `physics/marsRoverDrop.py`, run test drops, and set the safe limit before Red Fri `01/08` (Blue Mon `01/11`).~~ — 2026-12-24: superseded, BMA400 FIFO driver and `marsRoverDrop.py` V12 (`30.0 N` / `15.0 G` limit) are written, live-tested, and pushed ([DECISIONS #69](DECISIONS.md)). Remaining before Red Fri `01/08` (Blue Mon `01/11`): buy dry reusable cushion materials (bubble wrap, dry polyurethane foam/car-wash sponges, cotton balls, straws), verify `0.20 m` / `30.0 N` on the actual 13 mm EVA foam mat at school, and decide whether to keep `_print_waveform()` console output in `marsRoverDrop.py` V12. [DECISIONS #67](DECISIONS.md).

**The radio library has not run on a robot yet.** First real test is P11 in
class after the sync. 2026-12-16: Ray loaded the P11 solution as `p11.py` on
two robots to try it; the result is not recorded here.

**`initialize_all.sh` V04 has not run on a real robot.** The green and red
lights drive the Nano LED's pins low, since it is common anode
(`NanoLED` in `peripherals.py`). If a done robot shows magenta instead of
green, the polarity is backwards.

**Term 2 project to come back to: the Box Bulldozer** — 2026-10-13

Ray: "This is a fine idea... It will be a project." Set aside to explore other
ideas; not numbered yet. Agreed so far:

- No build and no servo. The robot pushes with its face. A blade cannot work:
  anything in front of the robot blocks the built-in front distance sensor.
- Boxes are Ray's 20 handmade warehouse boxes with the AprilTag pulled off.
  Enough for four rings of five.
- Uses the P09 ring and the P09 edge guard.
- PUSH ends when the robot sees the edge AND the box disappears from the
  distance sensor at the same moment: box delivered. Then back off and hunt
  again. The edge guard fires only at the edge with no box in front.
- Competition: two robots, five boxes (odd, so no ties), timed round (about
  90 s) that the robot ends itself with a timer. The referee counts whose
  pushes put boxes out.
- Open: may robots push each other? Nothing on the robot can tell a box from
  a robot. Proposed: allowed; a robot pushed out sits out the round.
- Test first: the box's fork opening may let the sensor read "far" while
  touching. Face a solid side toward the robot.

**Term 2: line following is in** — 2026-10-13

Not done this year (P00-P09 have none). Material that already exists:
`nhs_lib/nhs_robotics/line_follower.py` (PID, three sensors, reached as
`sb.follow_line()`), and the old `p12_follow_the_line.py` and
`p14_line_racer.py` scaffolds and solutions, recoverable with
`git show 09df78d^:projects/p12_follow_the_line.py`. Last year's Drive has a
"Project xx—The Line Racer" folder.

**Term 2 idea being explored: a run of projects ending in swarm behavior** — 2026-10-13

Robots message each other over ESP-NOW (direct radio, no router). Early
stage; nothing decided. Facts so far:

- ESP-NOW is on by default in MicroPython's ESP32 port (`MICROPY_PY_ESPNOW 1`
  in `ports/esp32/mpconfigport.h`), and the `ARDUINO_NANO_ESP32` board file
  does not turn it off. **Not yet run on one of our robots.** Check:
  `mpremote exec "import sys, espnow; print(sys.version); print('espnow ok')"`
- Receiving needs no peer; sending does. Every robot hears every broadcast,
  so "is this message for me?" is part of the job.
- ESP-NOW needs every radio on the same WiFi channel. `controller.py` and
  `web_gamepad.py` start an access point and set no channel.
- Sketch of a ladder, not agreed: Doorbell, Simon Says, Relay Race, Convoy,
  then a team version of the Box Bulldozer.
- 2026-10-13: Ray likes **Fireflies** and **Flocking** ("the emergent
  behavior would be cool").
  - Fireflies: each robot blinks on its own `ticks_ms` timer (P07) and
    broadcasts on each blink. Hearing a blink nudges its own timer forward.
    No leader; the room drifts into sync. No driving.
  - Flocking: the robots cannot see sideways, so they tell instead. Each
    broadcasts ID, x, y and heading about 5 times a second; each steers by
    align, cohere and separate. The front sensor is a backup bumper.
    **Ray OK'd a taped starting grid** so all poses share one frame.
    Risks: pose drift over long runs, `atan2`-level math, and floor space for
    6-8 robots.
- Ray's ideas, 2026-10-13, both leader-driven:
  - **Robot Rockettes**: robots side by side on the taped line, each with
    `MY_SLOT` at the top of its file. An LED wave runs left to right, either
    passed slot to slot by message or timed from one broadcast beat. The
    leader broadcasts dance moves on the beat.
  - **Aerobics class**: an instructor robot is driven by the gamepad and
    broadcasts its wheel speeds; the class copies them. Facing the instructor
    means left and right swap, which is the "mirror" lesson. No safety
    features: Ray does not want them in projects (a 200 g robot). The instructor runs the
    gamepad's access point and ESP-NOW together, so the channel must be pinned.
    Test before designing Aerobics (Ray, 2026-12-15): on two robots, run the
    gamepad and `sb.broadcast()` at the same time and check both still work.
    The radio uses channel 1 (`RobotRadio.CHANNEL`).
  - Possible order, each giving up more central control: Rockettes or
    Aerobics (a leader), then Fireflies (no leader, timing only), then
    Flocking (no leader, timing plus driving). Not agreed.

The warehouse bot (last year's P18) is NOT the Term 2 target. Ray, 2026-10-13:
"I don't want to align our work on that project."


**The constant-speed robot ran 2x fast and nobody knows why**

This is the biggest open thing in the physics program. On 2026-09-14 Ray
watched CONSTANT on the floor and it covered roughly twice the printed
distance. The speed was halved to 5 cm/s so the station works, but that
is a workaround and the cause is untouched.

What was ruled out by reading the code: the program asks `drive()` in
cm/s and reads `get_pose()` in cm, both defaults, both correct; the
library's `convert_speed` cm/s→mm/s is right; `WHEEL_DIAMETER_MM` 34 and
`MOTOR_MAX_RPM` 70 match the hardware. Nothing doubles anything.

What makes it strange: the run loop is **closed** on the pose. It
computes where the profile says the robot should be, reads where it
actually is, and corrects. A robot delivering twice the commanded speed
should have been pulled back within a second or two. Either the pose is
not telling the loop the truth, or the correction is not reaching the
motors. Printing `should_be_at` beside `gone` on every pass of one real
run would separate those two in a single session.

**`move.py` still needs a full floor check**

Run each mode at full charge and again at half, since the ceiling moves
with the battery. The tell for trouble on the accelerating run is the last
two marks coming in late while the early ones are fine — that is the speed
ceiling, and the acceleration has to come down. Each run prints its own
mark times over USB, so the robot can be checked against a stopwatch.

**The sixth reading has no colour**

The Nano LED marks seconds one to five, but `READINGS` still logs a 6 s
reading and the run still goes to 6.5 s, so the robot is moving for a
second and a half after the last colour. Either add a sixth colour or drop
the 6 s reading. Ray's call; deliberately left alone on 2026-09-14.

**Physics 1.8 is only half specified**

Ray's note covered the two runs. How a student controls the change from
forward to backward was parked, deliberately, and the program answers it the
simplest way: two buttons, one run each, and the robot has to be carried
back. Nobody has said that is the procedure they want.

**How the Alvik follows a *changing* speed setpoint has never been measured**

Every number in `move.py` rests on it, and the testbench now assumes
a first-order response with a 0.21 s time constant
([DECISIONS #51](DECISIONS.md)). The measured 0.21 s was a startup lag from
standstill; nobody has watched the base track a ramp. This is the single
thing most likely to make the real robot miss the printed times — and the
2x above is the first hard evidence that the model and the floor disagree.
One bench run, commanding a ramp and logging the pose, settles this and
probably the 2x with it.

**The real top speed is somewhere between 11.5 and 12.5 cm/s**

70 RPM on a 34 mm wheel is 12.46 cm/s, and `drive()` delivers 92.6% of what
you ask, but whether the deficit applies before or after the motors run out
of RPM is unknown. Both accelerator runs stay under 10.2 cm/s so that it does
not matter. Anything faster needs the measurement first.

**Submodule checkout is a live hazard on both machines**

`nhs_lib/arduino_alvik`, `nhs_lib/qwiic_i2c` and `nhs_lib/qwiic_buzzer.py`
are symlinks into `libs_on_github/`. With those submodules not checked out,
they dangle. The school Mac was repaired on 2026-09-04 and all three still
resolved on 2026-09-14; the home Mac has not been checked.
`git submodule update --init --recursive` works with no network, since the
objects are already in `.git/modules`.

**The other four vaults have not had the font and spacing change deployed**

`shared` is one clone linked into all five vaults, so `engineering`,
`advrobotics` and `physics` pick up Carlito, Courier New and 1.2 spacing the
moment anyone rebuilds — but their guides in Drive are still the old rendering,
and their page counts will move when they are rebuilt. Their guide folders are
`guides/unit01`, `guides/unit02`, `guides/squarebot` and `lectures/`. Robotics
only was rebuilt on 2026-08-29.

Each also needs its own Cowork project with the three Context folders, and its
own `~/vaults/shared` clone on whichever machine has not got one.

**The home machine has not run a `-d` build since the font change**

Everything on 2026-08-30 was verified on the school Mac and in a thread's
sandbox. Home built `p00.md` and matched, but has not deployed, and its
`preflight.sh` and `pre-push` hook have not been exercised. Nothing suggests
they will not work; nobody has watched them.

**P07**

- ~~**The name.**~~ — 2026-08-09: settled, *The Parking Sensor*.
- ~~**Does an unthrottled OLED write bog the loop or flicker?**~~ — 2026-08-09:
  moot. The screen is now written once a second by design. See [DECISIONS #18](DECISIONS.md).
- ~~**P07 has never been run on a robot.**~~ — 2026-10-11: superseded. P07 has run on real robots and the class turned it in. ~~The guide, scaffold and solution are all
  written and unverified.

~~**Line alignment — moved to Term 2, 2026-08-09**~~ — 2026-10-13: dropped from the course. Ray: "Let's throw out line-alignment. It sucked." Line *following* goes into Term 2 instead. The notes below are kept for the record only.

Ray ran it on hardware and it aligns well from an oblique approach and badly
near square. The design that works stops on the CENTRE sensor and spins it
through an arc, using the outer two only to pick the spin direction; because
the centre sensor sits on the centreline its arc peaks exactly at square, so
the two crossings are symmetric for any approach angle and there is no maximum
oblique angle. See [REFERENCE.md](REFERENCE.md). It was moved out of Term 1 because the guide
would have to teach the arc-and-mirror argument, which is a geometry lesson
rather than a state-machine one — [DECISIONS #26](DECISIONS.md).

Still unresolved, for whenever it comes back:

- **The forward coast before the pose is zeroed** and the rotational coast at
  the end both push the correction the same way, so the robot over-turns.
  Sensitivity goes as 1/sin of the approach angle, which is why it is worst
  near square. One cheap measurement settles the size: print theta at the
  instant of the trigger and again after the settle.
- **A minimum approach angle exists and has not been found.** Trial and error.
- `solutions/sol1x_line_alignment.py` is the parked file. The nine testbench
  checks for it are written for a LATER design than that file and are skipped
  on purpose; see the guard at the top of each in `tests/regression_solutions.py`.

**~~P07,~~ P08 and P09 have never been run on a robot** — 2026-10-11: P07 has now run on real robots.

The guides, scaffolds and solutions are all written and all unverified against
hardware. The testbench covers P08 and P09 against a modelled robot, which is
not the same thing.

**P09 numbers that are still guesses** — a Things task measures them on 10/27.

- **`EDGE_THRESHOLD = 200`** in the sumo solution and scaffold. Nobody has put a
  line sensor on the real ring. Black floor should read high and the white rim
  low; the number between them is assumed.
- **The 3 cm and 5 cm in the guide's Charge idea.** Ray states the ToF returns a
  usable number at 3 cm and that floor false positives start further out, around
  5 cm. Not measured on the ring. What an empty ring reads is also unknown.

**P09 tournament rules**

How a bout starts beyond the ~~CROSS press~~ OK press (2026-10-23: no gamepad),
how it ends, how students place, and how many robots per bout. Ray's ruling
2026-08-09: not a design input for the code, so the project was written without
them. 2026-10-23: the FLEX no longer depends on them — it is "invent your own",
not "win".

**The deadlock nothing solves**

Two sumo bots meet head-on, both see something inside 3 cm, both charge, and
neither moves. ~~The three given states cannot break it. This is deliberate — it
is where a student's own fourth state, and the podium, are won.~~ — 2026-10-23:
superseded. "Break the standoff" is now one of the three menu ideas for WORK 2
and WORK 3.

**P08's catch-all sits in WORK 1** — students did not see that new states go
above it. Leave it until P08 is turned in; fix it at midterms the way P09 does
it. Things task for 1/19.

**Other vaults repaginate on their next build.** The 10/22 builder change keeps
a colon lead-in with its block, so every guide in every vault is stale until
rebuilt, and page breaks can move. Only P09 has been rebuilt.

**Renumbering not yet done in the repo**

- ~~`projects/p07_sumo_skills.py` and `solutions/sol07_sumo_skills.py` still carry
  the old number~~ — 2026-08-09: Ray moved them out of `projects/` and
  `solutions/` himself.
- ~~`projects/p09_robot_timers.py` and `solutions/sol09_robot_timers.py` must
  become P07~~ — 2026-08-09: superseded. P07 was written fresh as
  `p07_parking_sensor.py`; the old timer files went to `old_projects/`.
- ~~Two cross-references chase the swap~~ — 2026-08-09: both files are now in
  `old_projects/` and out of the deploy path.
- `Capstone1_Sumo_Tournament_Spec.docx` still needs its fate decided — rewrite as
  a project guide, or retire. P09 is written and does not use it. Note that
  "capstone" is now only a description of how P09's guide works, not a
  designation; [DECISIONS #8](DECISIONS.md) still stands. Whether Capstone 2 Navigation Race
  keeps its designation is also undecided.
- **`tests/tb` is on the robots.** It is now in `init_bot/nhs_robot/.robotignore`
  so it will not be uploaded again, but a whitelisted path is one the sync
  leaves alone, so any copy already on a robot needs one `mpremote rm -r :tests/tb`.
- **`projects/old_projects` is on the robots**, same trap. The folder is gone
  from the repo as of 2026-08-29, but the sync only stops *sending* it — every
  robot already initialised keeps its copy until it gets one
  `mpremote rm -r :projects/old_projects`. Ten dead scaffolds with numbers that
  collide with the real ones, in a folder students can open.

**Library work owed**

- **A buzzer passthrough** if the non-visual proximity cue is wanted. A Qwiic
  buzzer already exists in `nhs_lib/nhs_robotics/peripherals.py` with note
  constants and effects including a siren, and `RobotUI` already plays effects.
  There is no `sb.` passthrough. Any `nhs_lib` change needs a test.
- Version prints still missing in `gamepad.py`, `ui.py`, `navigation.py`,
  `vision.py`, `line_follower.py`, `controller.py`. `vision.py` was edited
  2026-08-09 and deliberately did NOT get one — Ray was cutting boot noise at
  the time.
- ~~`sb.drive_to_line()` passthrough before P11 is printed~~ — 2026-08-09:
  P11 is in `old_projects/`. Revisit only if a redesigned P11 needs it.
- **An `sb.get_line_sensors()` passthrough.** The parked line-alignment solution
  and P09's given `edge_detected()` both call `alvik.get_line_sensors()`
  directly. Not urgent, and any `nhs_lib` change needs a test.

**Deferred to October, deliberately** — 2026-10-13: October is here and Term 2 planning has started; see the Term 2 notes at the top of this section and the Line Racer notes under "Current unit".

P10 through P14, the home for lists, whether P10 Traffic Light survives now that
P08 teaches state machines, where line alignment lands in Term 2, and the total
project count. P07-P09 now exist on disk, so a recount is allowed — but nothing
past P09 has been designed.

**Long-standing**

- The worksheet is now generated by `guides/worksheet.js` and deploys as
  *Robotics_Project_Worksheet.pdf* — see [DECISIONS #44](DECISIONS.md). Part A's
  wording and Part B question 1 are still Ray's to settle; change them in the
  script, not in the output.
- `dev/curve_pose_test.py` has never been run. It measures `rotate()`, `drive()`
  with both arguments, and whether pose y survives a curve. P05 rests on the
  second of those, and P09's curved hunt patterns now do too.

## Paths not taken

- **Keeping a private copy of the builder.** Held until 2026-08-13 on the
  grounds that Robotics is its own course. Every one of #38, #39, #40 and #41
  ends "Affects both repos," and each was hand-carried; that was the argument
  against it. [DECISIONS #43](DECISIONS.md).
- **The worksheet as a `.docx`.** It had always been one, and it was rebuilt as
  one first. Reversed the same day: a Word file invites a hand-fix the next build
  discards, and a form is where reflow hurts most. [DECISIONS #44](DECISIONS.md).
- **Five ToF zones for opponent bearing.** Rejected 2026-08-05 in favour of the
  3 cm threshold. Students never see the zones.
- **`get_distance_top()` / `get_distance_bottom()` for opponent detection.**
  Proposed and wrong: those face perpendicular to the top and bottom of the
  robot, not forward, so neither can see an opponent. The white-floor problem is
  IR reflection into the horizontal zones, not geometry.
- **Controller rumble as the proximity cue.** No rumble exists anywhere in the
  codebase; it would need robot-side and browser-side work plus a regression
  test. The buzzer already there does the same job.
- ~~**Two independent timers in P07**~~ — 2026-08-09: reversed. P07 has two timer
  checks, introduced one WORK apart. See [DECISIONS #18](DECISIONS.md).
- **P07 as a distance-sensor project** ("drive to the wall and stop at a
  distance"). Dropped — that is `p04_drive_to_the_wall_and_back.py`'s WORK 2
  verbatim, with `WALL_THRESHOLD_CM` already given at the top of the file.
- **P08 as timers plus a state machine.** Superseded when timers moved to P07.
- **Writing line alignment's three sequential `while` loops.** Wrong: each is
  a blocking wait that deafens the robot to everything else, and the sequence
  branches on which sensor trips first, since the approach angle is arbitrary.
  It needs one loop with a state variable.
- **A four-state alignment machine with no STOP.** Tried and wrong on hardware. Without
  a state that brakes and then watches the pose until it stops changing, the
  robot rolls onto the band during the 0.2 s the base takes to act, and the
  sweep measures nothing. See [DECISIONS #20](DECISIONS.md).
- **Re-issuing `drive()` every pass of the loop.** The robot went straight over
  the line without seeing it. `drive()` sets a speed that stays set.
- **The Guard Bot with two thresholds.** P08 was first written as a guard that
  became alarmed at 20 cm and calmed at 35, with the gap doing the work of
  forcing the state variable. Killed by the robot: the alert state spun, which
  swung the sensor off the intruder and read 999, so the gap never did anything.
  A state cannot both turn away from the thing its exit test is about and use
  that test. See [DECISIONS #27](DECISIONS.md).
- **Line alignment as the Term 1 state-machine project.** Moved to Term 2 —
  [DECISIONS #26](DECISIONS.md).
- **A timed state anywhere in P09.** There is nowhere left for one: the retreat
  blocks, the countdown is a human calling "one, two, three, go", and the
  gamepad wait is given. [DECISIONS #14](DECISIONS.md) said timed states were P09's new idea;
  that part of it is retired — [DECISIONS #30](DECISIONS.md).
- **Leaving the state machine at P10 Traffic Light.** Rejected — P10 is in the
  undesigned zone, so the course Ray actually runs this fall would never teach
  the SWBAT.
- **The Variable Blinker's up/down button interval control.** Replaced by a
  rate driven by the distance sensor, which removes the button-debounce problem
  that was the old material's biggest source of confusion.
- **A "Confirming Target" disambiguation state for P09.** Moot — the 3 cm
  threshold replaces it.
- **Gamepads in the sumo tournament.** Removed entirely. This also removes
  pairing, WiFi, Chrome focus and the silent flat-battery failure from
  tournament day.
