# NHS Robotics — Decision Log

Numbers are permanent. A reversal is struck with its reason, not deleted.

Current state is in [STATUS.md](STATUS.md); durable knowledge is in
[REFERENCE.md](REFERENCE.md).

Entries 1-6 were written in `nhsrobotics/DECISIONS.md` on 2026-08-05 and are
carried here verbatim; that copy is now superseded and points here. Unless
noted, a decision affects both repos.

1. **Sumo (Capstone 1 tournament) is numbered P09, not P07.** — 2026-08-05

2. ~~**P07 is the line-alignment project**: drive until a line sensor sees the
   line, then square up on it regardless of approach angle (angle assumed
   acute). It introduces the line sensors, which P09 Sumo Skills previously
   did as a side effect of its edge guard.~~ — 2026-08-05
   — **2026-08-07: reversed by #10.** Line alignment is P08. P07 is the timer
   project. The reasoning above still holds for the project itself, only the
   number changed.

3. **Fall Term 1 is 22 periods (8/28-10/30); Term 2 is 21 (11/3-1/14).** Read
   from Ray's own calendar (`Red Blue 2627 Calendar.xlsx`, column G) and
   confirmed by him. — 2026-08-05

4. **Term 1's last period is not slack.** Students start P10 on 10/30 and
   finish it in Term 2 — the term boundary is a grading boundary, not a work
   boundary. — 2026-08-05
   — **2026-08-07: the calendar does not say this.** Column G's 10/30 cell
   reads only "End of Term 1"; P10 appears nowhere in the sheet. 10/30 is a
   real class day with no project assigned. The principle may still be Ray's
   intent, but it is not recorded anywhere and P10 is deferred to October.

5. **Cross-course date collisions are not treated as scheduling conflicts.**
   Ray's ruling: "we are not a one-room schoolhouse." A Robotics due date
   landing on a Physics exam day is not a problem to solve. — 2026-08-05

6. **The class's SWBAT for the state-machine unit is the `elif` tree keyed on
   a state variable** — not "state machines" as a general topic, and not any
   specific theme. Whatever project teaches it, a new state must be forced by
   real ambiguity or by a memoryless bug, never added to pad the count.
   — 2026-08-05

7. **Sumo (P09) is autonomous only. No gamepads.** Four robots start back to
   back, each runs a hunting pattern, and a robot charges when it detects
   another robot directly in front of it. Hitting the ring edge is a
   manoeuvre — back up, turn, resume hunting — not a veto on a human driver.
   The hunting pattern is where student individuality lives now that driver
   skill is gone. — 2026-08-07

8. **P09 is no longer designated Capstone 1.** It is a normal project, which
   means it may teach new material rather than only combining earlier work.
   — 2026-08-07

9. **Opponent detection is a 3 cm charge threshold. The five ToF zones are not
   taught.** The white floor produces IR false positives in the horizontal
   zones; rather than filtering them, the robot only believes readings close
   enough that an opponent is essentially touching it. Charge means shove from
   near-contact, so matches turn on the quality of the hunt pattern rather than
   on sensing range. — 2026-08-07

10. **The sequence through the designed portion of the course is P07 timers,
    P08 line sensor, P09 sumo.** This reverses #2 — line alignment moves from
    P07 to P08. P07 becomes the old P09 "Robot Timers" material; P07 and P09
    swap numbers in the repo. — 2026-08-07

11. **P07 is a driveable proximity alarm, built from the old Robot Timers
    material.** WORK 1 read the distance sensor and show it on the OLED while
    holding the robot in your hand. WORK 2 add a blink that speeds up as the
    distance closes. WORK 3 add tank drive, so display, blink and driving all
    run at once. FLEX: refuse positive motor speeds inside 5 cm, reverse always
    allowed. The split is deliberately additive — nothing rewrites an earlier
    WORK, so the one-checkpoint rule needs no exception. — 2026-08-07

12. **P07 has exactly one timer.** There is no display-refresh clock; the OLED
    is written every lap. `ticks_ms` appears in WORK 2, at the moment the
    student would otherwise reach for `sleep()` and discover it freezes the
    display they just built. Two independent clocks in one loop was considered
    and rejected as too much at once. — 2026-08-07

13. **P07 blinks both Alvik LEDs together via `sb.light_both_leds()`**, the
    helper P02 teaches and P04 uses. Individual `left_led` / `right_led` calls
    are for cases where the two differ, as in P06. The guide is built around
    the callback: P02 gave students a `blink()` that works by freezing the
    robot, and P07 is the same blink on the same lights, made not to freeze.
    — 2026-08-07

14. **The state machine is introduced at P08 and scaled at P09.** P08's
    alignment cannot be written as three sequential `while` loops: each is a
    blocking wait, and the sequence branches on which sensor trips first
    because the approach angle is arbitrary. So P08 gets one loop with a state
    variable on a job that ends. P09 reuses the shape for hunt, charge and
    edge recovery on a loop that never ends, and adds timed states — "how long
    have I been in this state" — as its one new idea. — 2026-08-07

15. **Every robot has an OLED, set up by students on the first day. Projects
    may assume it.** — 2026-08-07

16. **No controller rumble.** It exists nowhere in the codebase and would need
    robot-side and browser-side work plus a regression test. The Qwiic buzzer
    already in `peripherals.py` covers the same non-visual cue and needs only
    an `sb.` passthrough. — 2026-08-07

17. **Design work stops at P09.** P10 through P14 are decided in October, after
    Ray has run the class. No P10+ project may be used as an argument about
    P07-P09, because those slots may be rewritten or cut. — 2026-08-07

18. **P07 has two timer checks, not one. This reverses #12.** WORK 1 is a
    seconds clock on the OLED — divide elapsed milliseconds by 1000 and write
    the screen only when the whole number changes. WORK 2 adds the blink
    interval. The two arrive one WORK apart rather than together, which is what
    #12 rejected. The `sleep()` reasoning under #12 is also withdrawn: the
    course never offers `sleep()` as the timing tool, and P02's freezing
    `blink()` already supplied the pain. — 2026-08-09

19. **P07 is named "The Parking Sensor."** — 2026-08-09

20. **A P08 state machine alternates orders and watchers**, and every order is
    given exactly once by a state that exists to give it. `START_DRIVE` then
    `WATCH_DRIVE`, and so on. Re-issuing `drive()` on every pass floods the link
    to the STM32 and the robot stops seeing the line. A STOP state is required
    after first contact: brake, then watch the pose until it stops changing.
    Never assume a command has taken effect — the base is about 0.2 s behind.
    Affects `nhsrobotics` solutions. — 2026-08-09

21. **`LINE_THRESHOLD = 200`**, measured on marker over white paper: white reads
    about 50, a sensor on the line reads 300-650. During rotation all three
    sensors swing between 50 and 350, so while turning the robot looks at *only*
    the sensor it is waiting for. — 2026-08-09

22. **Solutions get a regression testbench, and it is for us, not students.**
    `nhsrobotics/tests/tb/` models the robot's world — pose, line, sensors — and
    shadows `arduino_alvik`, `nhs_robotics` and `time` on `sys.path` so the real
    solution files run unmodified. The DUT's own `sleep_ms` drives a simulated
    clock, so the suite finishes in under a second with no robot. Checks compute
    expectations from the world model, never from the solution's own arithmetic.
    The measured hardware defects are knobs, so an immunity claim can be a test
    rather than a comment. Run with `tests/run_solution_regression.py`; it is
    also folded into `tests/run_host_regression.py`. No pytest — Ray's call.
    Affects `nhsrobotics`. — 2026-08-09

23. **Scaffold `GIVEN:` comments say why the line is there, not just that it is
    given.** Applied across P01-P06 on 2026-08-09. Comments only; no code
    changed, so the approved guides still match. Affects `nhsrobotics`.
    — 2026-08-09

24. **`int(a / b)`, never `a // b`.** Floor division is a second operator to
    explain for no gain; `int()` is a function, and functions are a shape
    students already own from P02. Affects guides and code. — 2026-08-09

25. **Projects P08 and up were moved out of the active folders.**
    `projects/old_projects/` and `solutions/old_solutions/` hold P08-P14, moved
    with `git mv`. `projects/` and `solutions/` are P01-P07 only, so a deploy
    cannot push a stale numbered file. Affects `nhsrobotics`. — 2026-08-09

26. **Line alignment leaves Term 1 and becomes a Term 2 project.** It works on
    hardware — the version that stops on the CENTRE sensor and sweeps its arc
    aligns well from any oblique approach — but the guide would have to teach
    the arc-and-mirror argument to justify halving the angle, and that is a
    geometry lesson wearing a state machine's coat. Term 2 can carry it. The
    solution is parked at `solutions/sol1x_line_alignment.py`; its nine
    testbench checks are written for a later design than that file and skip on
    purpose. Affects both repos. — 2026-08-09

27. **A state may not turn away from the thing its own exit test measures.**
    P08 was first written as a Guard Bot with hysteresis: alarmed inside 20 cm,
    calm past 35, and the gap between them forcing the state variable. The
    alert state spun in place, which swung the distance sensor off the intruder
    and read 999 — past the calm threshold — so the alert ended in a few
    degrees and the two thresholds never did anything. The lesson generalises:
    if a state's exit depends on a reading, the state's actions must keep that
    reading meaningful. — 2026-08-09

28. **P08 is The Security Bot.** Patrol on green, advance slowly on anything
    inside 60 cm, and then one of two things: it fled past 90 cm, or it never
    moved and is now inside 15 cm, in which case turn 135 degrees and run.
    "It did not flee" is a fact about a stretch of time, not about a reading,
    which is the honest argument for a state variable. The retreat uses
    blocking `move()` and `rotate()` — the opposite of P07's rule, for the
    opposite reason: nothing needs watching while you leave. 135 and not 180 so
    the robot does not retrace its own path and bounce between two walls.
    Affects both repos. — 2026-08-09

29. **P09's guide prints code from earlier projects, not the lines to type.**
    Every other guide prints what to write. This one shows the student what
    they wrote in P03, P04, P06 and P08 to solve the same problem, and asks
    what has to change. "Capstone" here describes that method only; DECISIONS
    #8 stands and P09 is not designated Capstone 1. Affects `Class Development`.
    — 2026-08-09

30. **P09's one new idea is a guard above the elif tree, and it has no timer.**
    The edge test cannot live inside a branch — a robot must leave the rim
    whether it was patrolling or charging — so it sits above the tree and takes
    effect on the same pass, which is exactly what P08 taught transitions do
    not do. That contrast is the lesson. The consequence: the screen write must
    sit BELOW the guard, or a state the guard sets and the tree clears on one
    pass is never displayed. This also retires the timed-state half of
    DECISIONS #14 — the retreat blocks, the countdown is a human voice, and the
    gamepad wait is given, so there is nowhere for a clock. Affects both repos.
    — 2026-08-09
    — 2026-10-23: the guard above the tree still stands. The rest is
    superseded by [#60](DECISIONS.md): there is no gamepad wait, and student
    states in WORK 2 and WORK 3 may use a clock (Re-aim, Break the standoff).

31. **The solution testbench models targets and rings, and every check is
    mutation-tested.** `tests/tb/plant.py` V02 adds a `Target` (stand, flee,
    chase, or glued to the nose, visible only in a 30 degree cone) and a ring
    (black inside, white rim, radius and width). A check is only trusted once
    the code has been broken on purpose and the check has failed: deleting
    P09's guard sends the robot 4.8 m from the ring centre and is caught;
    inverting P08's `distance < SPOT_CM` is caught by the empty-room test and
    NOT by the reaches-every-state or ordering checks. Affects `nhsrobotics`.
    — 2026-08-09

32. **Absent hardware is news, not a fault.** `RobotVision` reported a missing
    HuskyLens with `log_error` on every boot of every robot, and almost no
    robot has one. Downgraded to `log_info`, and the three per-attempt search
    prints dropped. A suite or a robot that cries wolf teaches everybody to
    skim past the word ERROR. Covered by a test that patches `QwiicHuskylens`
    rather than poking I2C, so it runs the same on a laptop and on a robot.
    Affects `nhsrobotics`. — 2026-08-09

33. **The deploy never ships the laptop's droppings.** `initialize_robot.sh`
    v30 strips `__pycache__`, `.DS_Store` and stray `.pyc` from the staging
    copy, and deletes them from the robot BEFORE the whitelist check. The order
    matters: a `.robotignore` entry means "leave this alone", so naming junk
    there preserves it instead of removing it. `.robotignore` is read from the
    folder passed to `-d`, not from `init_bot/`. Affects `nhsrobotics`.
    — 2026-08-09

34. **`PROJECT.md`, `DECISIONS.md` and `REFERENCE.md` live in the class's own
    repo, never in `Class Development`.** Moved into `nhsrobotics` on
    2026-08-09. `Class Development` holds Physics and Engineering as well as
    Robotics, and each class needs its own threads and its own history; one set
    of project files at the top of a shared folder would mix them, and a thread
    about one course would open by reading the state of another. Affects
    `nhsrobotics` and any future class repo. — 2026-08-09

35. **The robotics repo is the Obsidian vault, and the vault root is the repo.**
    Not a folder inside it and not a separate vault: a second copy of the guides
    would be a second source of truth, which is what the builder exists to
    prevent. `builder/node_modules` and `libs_on_github` are excluded from
    search. `.obsidian/` is committed except `workspace.json`, which is
    per-machine layout. Affects `nhsrobotics`. — 2026-08-12

36. **The printed guide is a PDF. Word is not in the chain.** A `.docx` is built
    in a temp folder, converted by LibreOffice, and deleted. No office suite is
    needed to make a guide or to print one, and — the real reason — there is no
    editable copy, so an edit that is not in the markdown cannot survive and
    therefore cannot be made by accident. The nine deployed `.docx` moved to
    `Project Guides/Previous Versions/`. Affects both repos. — 2026-08-12

37. **Built guides are not committed.** The markdown is the source and the build
    reproduces it, so the repo stays text — which was the point of moving to
    Obsidian. A rebuilt file always looks modified to git anyway, because the
    format carries a creation time. The copies that matter live in
    `Project Guides`, with retired ones in its `Previous Versions`. Affects both
    repos. — 2026-08-12

38. **`build-all.sh` only rebuilds what is stale, the way make does.** A guide is
    rebuilt when its markdown, one of its pictures, or the builder itself
    (`build.js`, `parse.js`, `make.js`) is newer than the PDF; `-f` forces.
    Pagination is measured by running the file through LibreOffice, so a full
    no-op run went from about a minute to under a second. With `-d` the deployed
    copy is compared too, so a guide built earlier without `-d` still gets
    copied. Affects both repos. — 2026-08-12

39. **A link prints as its label and nothing else, and a bare link to another
    guide is refused.** Guides are read on paper, where a clickable target is
    worthless and a filename is noise, so `[[p03|Gamepad Driving]]` and
    `[Gamepad Driving](p03.md)` both print *Gamepad Driving*. A bare `[[p03]]`
    prints "p03", a name no student has ever seen, and it is the first thing
    Obsidian's autocomplete offers — so the build refuses it and says what to
    write. A guide is recognised by there being a `.md` of that name in the
    builder folder, so the rule needs no list. Frontmatter is exempt: `related:`
    is bare links on purpose and is never printed. Obsidian's `![[picture.png]]`
    embed is understood and resolved against `images/`. Affects both repos.
    — 2026-08-12

40. **A picture is capped at 6.5 × 4.5 inches, and carries `keepNext` only when
    the next block is not a picture.** Height was never capped before, so a
    portrait screenshot rendered seven inches tall and owned a sheet. And
    `keepNext` on every picture chained consecutive ones into a single
    unbreakable block; a block taller than a page shunted the whole run to the
    next sheet and left the current one empty. Both were found in the imported
    engineering guides, but the fix belongs to both builders. Affects both
    repos. — 2026-08-12

41. **The guide builder has its own test suite, `builder/test-build.js`.**
    24 checks: every guide builds, links print as labels, a bare guide link is
    refused, frontmatter properties change nothing on the page, and two builds
    of the same markdown produce the same document. It builds into a temp folder
    so it never touches the deployed guides, and needs no robot and no Word.
    Every check was mutation-tested — broken on purpose and confirmed to fail.
    Affects both repos. — 2026-08-12

    2026-08-13: it moved into the shared builder with everything else (#43), so
    it is run as `node ../builder/test-build.js` from `guides/` and is pointed at
    a course's guides folder rather than assuming the guides sit beside it. Two
    checks were added — a guides folder with no `course.js` is refused, and the
    count is no longer 24.

42. **Guide frontmatter carries `tags` and `related`.** The builder reads only
    `out`, `version`, `title`, `number` and `scaffold`, so the extra keys are
    inert and provably change nothing in the output. They exist to make the
    Obsidian graph and backlinks show how projects feed each other — P09's
    `related` names P03, P04, P06 and P08, which is [DECISIONS #29](DECISIONS.md)
    made visible. Affects both repos. — 2026-08-12

43. **The builder is one shared repository, `rsalemiTeaches/guide-builder`, a
    submodule at `builder/` in both courses.** `guide_builder/` is gone. The
    guides, `images/` and the built PDFs are in `guides/`.

    Entries #38, #39, #40 and #41 each end "Affects both repos," and every one
    of them was carried across by hand. That was the argument: the copies never
    diverged on purpose, only by neglect. Engineering reversed its own decision
    to keep a separate copy — its DECISIONS #5, reversed by #11 — and this is
    the same call from this side.

    **Each course pins its own commit**, so a change arrives when the pin moves
    and not before. Bumping a pin means rebuilding and *looking at* the guides in
    both courses: pagination is the shared failure mode and it fails quietly.
    Moving to the shared builder repaginated P06 — the same eight pages and the
    same words, but the breaks fall differently, because a picture no longer
    glues itself to the heading underneath it.

    Three things had to change for one builder to serve two courses:

    - **The builder holds no course text.** `SAVE`, `PARTA` and `GRADING` moved
      out of `build.js` into `guides/course.js`, which is called with the
      guide's frontmatter — that is how `SAVE` still gets the project number and
      the scaffold filename. A guides folder without a `course.js` is refused
      rather than guessed at. This is the one thing that genuinely differs
      between the courses, and it is now the only thing.
    - **The builder does not assume it sits beside the guides.** Pictures and
      sibling guides resolve against the folder the markdown is in, and the
      deploy target is named in `guides/deploy.txt` rather than hardcoded.
    - **A guide is a letter and two digits**, `p07.md` or `e07.md`. The glob was
      `e*.md`, which is Engineering's naming and found nothing here.

    Robotics also gains what Engineering had found in the meantime: markdown
    tables, a preflight that names a missing `soffice` or `pdftoppm` instead of
    exiting silently, and `extras.txt` for the things that ship with the guides
    but are not guides. — 2026-08-13

44. **The project worksheet is generated, not written.**
    `guides/worksheet.js` is the source and writes
    *Robotics_Project_Worksheet.pdf*; it is gitignored like the guides and never
    edited by hand, for the same reason no guide has an editable copy. It is
    listed in `guides/extras.txt`, so one `build-all.sh -d` remakes and deploys
    the guides and the worksheet together. Until now the worksheet lived only in
    Drive, with no source anywhere and nothing to rebuild it from.

    **It is a PDF, not the `.docx` it used to be.** A Word file invites a
    hand-fix that the next build throws away, and a form is exactly where reflow
    between Word versions hurts — ruled lines and box widths move. It reaches PDF
    through the builder's `topdf.js`, the same temp-and-discard chain a guide
    uses, so no editable copy exists anywhere.

    The builder does not make it: the sheet is a form, not a guide — ruled
    write-on lines, checkbox glyphs, and answer space measured in blank lines.
    It borrows the builder's `docx` package rather than keeping a second one.
    Engineering's checkoff sheet works the same way; see its DECISIONS #13.

    Two things changed in the move, both because the old layout said something
    it did not mean:

    - **The two redo gates get their own row.** "Robot works" and
      "Explanations OK" were spread across the four score columns, which read as
      though passing explanations belonged to Late and Redo. They are conditions
      on the whole sheet.
    - **Ruled answer lines are table rows, not bordered paragraphs.** Word treats
      a run of adjacent paragraphs with identical borders as one bordered block
      and draws the rule once around the group, so four ruled lines came out as
      a single line with a lot of white above it. — 2026-08-13

45. **The shared builder is a sibling directory reached by a symlink. It is not a
    submodule.**

    The builder is cloned once at `~/vaults/shared`, and every vault holds
    `shared -> ../shared`, a committed relative symlink. All vaults sit directly
    under `~/vaults/` on both machines, which is what makes the relative path
    work regardless of the account name — `rsalemi` at school, `raysalemi` at
    home.

    **A submodule is right for code you consume and wrong for code you author.**
    The Qwiic libraries are the right shape: third-party, rarely changed, pinned
    on purpose, and moving to a new version is a deliberate event. The builder is
    the opposite in every dimension. Ray writes it, it changes weekly, all vaults
    want the newest, and it has no stable interface — changing the format of
    `deploy.txt` required coordinated edits in three consumers, which is exactly
    what pinning does not help with.

    The cost was ceremony. Every builder change meant two commits in two repos
    plus a pointer bump per vault, on top of a preflight for detached HEAD, a
    missing fetch refspec, and a stale local checkout. On 2026-08-29 the local
    copy was eight commits and 106 lines of `build-all.sh` behind while looking
    perfectly healthy; the edit was written against the stale file and had to be
    thrown away and redone. When a routine edit needs a 130-line checklist, the
    container is wrong.

    **What this gives up is pinning.** A bad builder commit now breaks every
    course at once instead of leaving Engineering insulated until it chooses to
    move. That isolation was mostly theoretical — [#43](DECISIONS.md) records
    that every fix was hand-carried into both repos anyway — and recovery is one
    `git checkout` in `~/vaults/shared`.

    **No paths change.** `guides/../shared/topdf.js` still resolves,
    `worksheet.js` needs no edit, `node ../shared/test-build.js` still runs. The
    symlink is committed, matching the `lib`, `projects` and `tests` links in
    `init_bot/nhs_robot/`, so a fresh clone gets it and fails loudly and
    obviously if `~/vaults/shared` is not there.

    **Paths not taken.** Putting the builder on `PATH` is architecturally
    cleaner — it is a tool, not content, and `build-all.sh` already resolves its
    own location and takes the guides from `pwd`. But `worksheet.js` resolves
    `../shared/node_modules/docx` and `../shared/topdf.js` as siblings, so it
    would need a refactor in every vault, and a cloned vault would carry no hint
    that a builder exists at all. Keeping a private copy per repo is #43's
    rejected option and the reason the submodule existed in the first place.
    — 2026-08-29

46. **Guides are set in Carlito and Courier New, and Robotics keeps the 12pt
    readability settings.**

    Two font changes and one inherited setting, all settled the same evening.

    **Carlito, not Calibri, for body text.** Calibri ships with Microsoft
    Office, so whether a machine has it — and how many of its four faces — is an
    accident of what else is installed. Ray's home Mac had Regular and Bold
    only, which means italic text was a *synthesised* slant of Regular, and a
    synthesised slant is not the width of a real italic. The school Mac had no
    Calibri at all. Carlito is the free metric-compatible clone, installs as a
    complete family (`brew install --cask font-carlito`), and every machine then
    lays out from the same file instead of from something merely compatible.

    **Courier New, not Roboto Mono, for code.** Roboto Mono installs as a
    *variable* font (`RobotoMono[wght].ttf`), and LibreOffice's handling of
    those is not dependable. Two Macs with byte-identical font files and the
    same LibreOffice build disagreed: one embedded `RobotoMono-Regular`, the
    other silently fell back to Linux Libertine G — **a serif proportional
    face**. Code set in a proportional font is a broken handout, and the build
    reports success either way, so the failure is invisible until somebody opens
    the PDF. Courier New ships with macOS and Windows, Drive's viewer has it,
    and where it is absent LibreOffice substitutes Liberation Mono, its exact
    metric clone. Both machines now produce structurally identical documents.

    **The guides got bigger, and the spacing came back down to 1.2.** Coming
    forward to the current builder brought `aa57c06`, the 2026-08-20
    print-readability change — 12pt body, 1.5 line spacing, left-aligned rather
    than justified, following the British Dyslexia Association's print guidance
    and WCAG 1.4.8. It was written for Engineering, and Robotics inherited it.

    The 12pt and the ragged right are kept exactly as written; they are doing
    most of the work and they cost little. The spacing was cut from 1.5 to 1.2
    after comparing rendered pages side by side: at 1.5 the paragraphs stopped
    holding together as blocks and the page read as airy rather than open. 1.2
    keeps the lines clearly separated, which is what the guidance protects. A
    full set went 31 sheets per student → 44 at 1.5 → **40 at 1.2**.

    `LINE` is now an environment override, so the next comparison needs no edit:
    `LINE=312 ./build-all.sh -f p00.md`. The test that guarded this asserted
    `w:line="360"` exactly, which pinned the digit rather than the decision and
    failed the moment the number moved; it now asserts a floor, so the value can
    be tuned but a guide cannot quietly fall back to single spacing.

    **The lesson underneath all three:** a font named in the source is a
    *request*, not a guarantee. What actually rendered is in the PDF, and
    `pdffonts` is the only honest answer. Page-count drift between two machines
    is the visible symptom of a silent substitution somewhere. — 2026-08-29

47. **A thread is told which vault it is in. It does not go looking.**
    *(affects every vault, and `start-thread`, `close-out-thread`,
    `save-memory`.)*

    Those three skills used to find home by scanning the mounted folders for one
    containing `STATUS.md`, with "more than one found" as a stop-and-ask. That
    rule only worked while exactly one vault was ever mounted. It gives zero
    matches if `~/vaults` is mounted, since the vaults are a level down, and
    five if you scan a level deeper. Neither number is information.

    So the rule is now: **the Cowork project instructions name the vault, and
    that vault is home. Otherwise ask.** No scan, no fallback, no cleverness.
    The project already knows which course it is; the instructions just say so
    out loud, and they are injected into every thread automatically, so the
    thread knows before it does anything. A project whose instructions do not
    name a vault gets asked, which is the right failure — it tells Ray exactly
    what one line is missing.

    **The Cowork project mounts three Context folders**, not one and not the
    parent: the vault, `shared`, and `Class Development`. A Cowork project takes
    several — the documentation says "add a local folder" and I read that as a
    limit; it is not.

    `shared` must be its own entry because the vault reaches it through
    `shared -> ../shared`, and a symlink resolves only to something that is also
    mounted. Mounts land side by side under one root, so `..` from inside the
    vault reaches its siblings — verified by building a symlink of that shape
    and watching it resolve. `Class Development` is needed only so a *thread*
    can deploy: `build-all.sh` searches `$HOME/Library/CloudStorage` and
    `/sessions/*/mnt`, and in a sandbox `$HOME` has no `Library`.

    **Paths not taken.** Mounting `~/vaults` alone works and is one entry
    instead of three, but hands every course project all five vaults. Mounting
    only the vault leaves `shared/` dangling, which is what started this. — 2026-08-30

48. **The builder guards its own push, and installs the guard itself.**
    *(affects `shared`, and therefore every vault.)*

    `shared/preflight.sh` runs the test suite twice — as the machine is, and
    with `NO_SOFFICE=1`, which is what the CI runner sees — plus a tools check
    and the `npm ci` consistency check the runner will make. A `pre-push` hook
    in `.githooks/` runs it and refuses the push when it fails.

    Git does not track `.git/hooks`, so a fresh clone has none and would need
    `git config core.hooksPath .githooks` run by hand. **`build-all.sh` does it**
    on the first build after a clone. A thing somebody has to remember is a bug
    with a delay on it, and the whole point of a gate is that it does not depend
    on anyone's memory. Ray's words: *"No technical debt, that includes having
    to remember stuff."*

    This exists because the Action was red at `9b109ff` and had been for a
    while. A check added with the `folder:` feature ran a real `-d` deploy, so
    it needed LibreOffice, which the runner deliberately does not install — the
    run stays at about fifteen seconds and needs no office suite. Checks that
    need a real PDF now report **SKIP** by name. A skip is loud on purpose: a
    check that quietly vanishes is worse than one that fails, and anything
    touching conversion or deployment still has to be run somewhere with
    LibreOffice.

    **Paths not taken.** Installing LibreOffice on the runner would let every
    check run, at the cost of minutes per push and a runner that has to be
    maintained. Leaving `preflight.sh` as a documented manual step was the first
    version of this and was rejected on the same grounds as the hook wiring.
    — 2026-08-30

49. **Physics 1.8 runs at +0.010 and −0.005 m/s², and the two runs are
    deliberately not mirrors.** *(affects `init_bot/phy_robot` and the
    `physics` vault's lesson 1.8.)*

    Ray's first sketch was +0.2 m/s² measured at t = 1, 2, 3 s, and a second
    robot at −0.1 from 0.4 m/s. None of it is reachable. **70 RPM on a 34 mm
    wheel is 0.125 m/s**, so constant 0.2 m/s² runs out of speed at 0.62 s,
    and t = 1 s alone would need 1.6× flat out. The 0.4 m/s start is 3.2×.

    What the robot's speed actually buys, in one line: **an accelerating run
    covers at most 6.25 cm per second of runtime.** Distance is therefore
    bought with time, and the 1 : 4 : 9 ratio that is the whole point of the
    lesson holds at any acceleration — so the fix is to scale the number
    down, not to redesign the activity.

    Settled: marks at 10, 20, 30, 40, 50 cm beside a metre stick, timed in
    both directions. UP from rest at +0.010; DOWN from 0.080 m/s at −0.005.
    Times 4.5/6.3/7.7/8.9/10.0 s and 1.3/2.7/4.3/6.2/8.5 s.

    **Both magnitudes were chosen against constraints, not for neatness.**
    +0.010 peaks at 0.100 m/s at the last mark, 87% of the ceiling, so a
    half-charged battery cannot flatten it. −0.005 is still doing 0.037 m/s
    crossing the last mark, about double the speed at which the motors go
    mushy — a decelerating run that reaches zero on a mark produces a
    plausible, wrong reading, which is worse than an obvious failure. The
    closest pair of times at any shared mark is 1.5 s apart, fifteen times a
    student's 0.1 s precision.

    **Not mirrors, on Ray's instruction.** ±0.010 would have made run 2 the
    exact time-reverse of run 1 — every reading ten seconds minus the other —
    which is elegant and lets a student shortcut the second run entirely. The
    2× difference removes that. Both are still parabolas, which is the
    lesson; one curves up and one curves down.

    **Paths not taken.** Keeping +0.0125 (Ray's own pick, and better numbers)
    puts the 50 cm mark at 0.112 m/s, 97% of theoretical top speed, with the
    real ceiling unknown. Keeping the runs at equal magnitude was rejected
    above. Reaching zero velocity at the last mark was rejected because the
    final centimetres are the least trustworthy part of the run.
    — 2026-09-04

50. **The physics accelerator steers on the pose. It does not command
    speed.** *(affects `init_bot/phy_robot/accelerator.py`.)*

    `drive()` delivers about 92.6% of the speed asked for and takes 0.21 s to
    answer, so a program that commands `a * t` open-loop is 8% slow with a
    dead patch at the start — worst exactly where t is small and a student's
    relative error is already largest. Each pass the program instead computes
    where the profile says it should be, reads the pose to see where it is,
    and corrects. Distance against time is then right by construction, and
    that is the only quantity anybody measures.

    This is the opposite of REFERENCE's standing ruling that students never
    see the velocity error and `nhs_lib` never compensates for it. That ruling
    is about the robotics course, where the error is hidden by project design
    and tuning absorbs it. A physics activity prints the acceleration on the
    worksheet, so the number has to be true. The compensation lives in the
    physics program, not in `nhs_lib`, so nothing about robotics changes.

    The correction is proportional, at 10 Hz, clamped to 11.5 cm/s. 10 Hz and
    not every pass because of [#20](DECISIONS.md) — flooding the link to the
    STM32 stops the robot listening.

    **Paths not taken.** Dividing the command by 0.926 by hand fixes the
    scale but not the startup lag, and pins a measured constant into a
    student-facing program. A rolling start for the DOWN run was built and
    then removed: the base answers in about 0.2 s and the first mark is not
    until 1.3 s, so the correction absorbs a standing start on its own, and
    one timing procedure beats two. `PREROLL_CM` is still there, at zero, if
    hardware disagrees. — 2026-09-04

51. **The testbench models the 0.21 s lag as a slew toward the new speed,
    not a dead stop after every command change.** *(affects `tests/tb`, and
    therefore every project the suite scores.)*

    `plant.py` used to deliver nothing at all for 210 ms after any change of
    command. That was invisible while every project set a speed once and held
    it, and it makes a ramp *impossible* — a command that changes every
    100 ms means the robot never moves, at all, forever. Measured against
    that model the accelerator looked broken when it was the model that was.

    The 0.21 s in REFERENCE was a startup lag from standstill. Nobody
    measured the base tracking a changing setpoint, and reading a
    from-rest measurement as "a full stall after every change" was an
    assumption, not data. It now approaches the commanded speed with the same
    0.21 s time constant, so a **held** command still loses about `v * tau`
    of distance getting going — which is what was actually measured — while a
    changing one is followed with a lag. Every existing check passes
    unchanged.

    `plant.py` also gained **`max_speed_cms`**, defaulting to 11.5. Without a
    ceiling the sim accelerates forever, so a profile that saturates on the
    real floor passes every check — the same shape of failure as a test suite
    that cannot see a page.

    **This is a model of measured hardware that is now partly assumed, and
    that is a debt.** One bench run — command a ramp, log the pose — settles
    it. Until then the accelerator's numbers rest on the assumption.
    — 2026-09-04

52. **`initialize_robot.sh` refuses to run when a symlink in the source tree
    points at nothing.** *(affects `init_bot`, and every robot.)*

    The cleanup deletes anything on the robot that is not in the source tree,
    and decides that with `[ -d ]` and `[ -f ]`. Both follow symlinks, so a
    link pointing at nothing is indistinguishable from a file somebody
    deleted on purpose — and the source trees are mostly symlinks:
    `lib -> ../../nhs_lib`, and inside that, `arduino_alvik`, `qwiic_i2c` and
    `qwiic_buzzer.py` all point into `libs_on_github/`.

    On 2026-09-04 those three submodules were not checked out. The sync
    deleted the **entire Alvik driver** off a robot, printed a tick, and did
    it again on the next run. A robot in that state cannot import
    `arduino_alvik`, so nothing runs at all, and there is no diagnosing it
    mid-class from a success message.

    `find -L … -type l` is the check, because following links is what makes a
    broken one report as a link, and it reaches links nested inside a linked
    directory — which is exactly where these live. It runs before the port is
    even detected, so a bad tree cannot touch a robot. The error names each
    dead link and gives the repair, including that it needs no network, which
    matters at school where GitHub is blocked.

    Four checks in `tests/regression_initbot.py`. The important one replaces
    `mpremote` with a stub and fails if it is called at all: a guard that
    fires *after* the deletion loop would satisfy a weaker test and protect
    nothing. Another reads the three real source trees as they sit on disk,
    and fails on a machine whose submodules are not checked out — which is
    the check that would have caught this before a robot was plugged in.

    **Paths not taken.** Making the cleanup treat a dangling link as "leave
    it alone" would let a genuinely deleted file live on the robot forever,
    and quietly. `.robotignore` cannot help: a whitelisted path is one the
    loop preserves, so naming the libraries there would protect a stale copy
    instead of shipping the right one. — 2026-09-04

53. **The constant-speed mode is 5 cm/s, and only that mode changed.**
    *(affects `init_bot/phy_robot/move.py` and the physics vault's lesson
    1.8.)*

    Ray ran CONSTANT on the floor and it covered about twice the distance
    the printed table says. Halved to 5 cm/s, so the marks are
    5/10/15/20/25/30 cm.

    **The two ACCELERATE runs were left exactly as they were.** The first
    attempt at this halved all three modes together, on the argument that
    scaling v0 and a by the same factor halves the distance at every
    reading time and leaves all three graphs the same shape. That is true
    and it was wrong: Ray had watched one mode and formed a judgement
    about one mode. The others he had not looked at, and rewriting numbers
    he had already accepted is not a tidy-up, it is throwing away his
    work. **A request names its own scope.**

    **This is a workaround, not a fix, and that matters.** The whole drive
    chain was read and nothing in it doubles anything: the program asks
    `drive()` in cm/s and reads `get_pose()` in cm, both library defaults;
    `convert_speed` from cm/s to mm/s is correct; `WHEEL_DIAMETER_MM` 34
    and `MOTOR_MAX_RPM` 70 match the hardware.

    What makes it genuinely strange is that the run loop is **closed on
    the pose** ([#50](DECISIONS.md)) — it compares where the profile says
    the robot should be against where it is, and corrects. A robot going
    twice as fast as commanded should have been reeled in within a second.
    So either the pose is not reporting truthfully or the correction is
    not reaching the motors, and until one of those is established every
    number in this program is resting on the same unknown. This is
    [#51](DECISIONS.md)'s unpaid debt showing up on the floor.
    — 2026-09-14

54. **The Nano LED counts the seconds in colour, and going out means the
    run is over.** *(affects `init_bot/phy_robot/move.py` and
    `tests/regression_move.py`.)*

    Students were losing the count: reading a metre stick and counting
    seconds are two jobs, and the robot only stops for one of them. So
    the light does the counting. White at the go, then red, yellow,
    green, cyan and magenta on seconds one to five.

    **White is reserved for the go**, and no mark may read as white,
    because a mark mistaken for the go puts a whole run out by one
    reading. The five marks also carry a dark channel each so they stay
    distinguishable across a room. The colour additionally says *which*
    reading it is, so a missed one is obvious instead of silently
    shifting every later number up by one.

    **The last colour holds three seconds and then goes out, and the
    going out is the signal.** It was previously extinguished the instant
    the robot braked — the one moment when everybody is still writing the
    last reading down. The hold is measured from when the mark landed,
    not from the end of the run, so it deliberately outlives the motion.

    A consequence worth knowing: a test can no longer find the start of a
    run by looking for "the light that stays on", because every colour
    change is a light coming on. `regression_move.py` counts past the
    three countdown flashes instead.

    **Left undecided:** `READINGS` still logs a 6 s reading and the run
    still lasts 6.5 s, so the sixth reading has no colour and the robot
    keeps moving after magenta. Either a sixth colour or a shorter run
    settles it; both change what students are asked to measure, so it is
    Ray's. — 2026-09-14

55. **Line alignment is dropped from the course.** *(affects `robotics`:
    `solutions/sol1x_line_alignment.py` and its skipped testbench checks are
    now dead.)* Ray: "Let's throw out line-alignment. It sucked." This
    reverses the Term 2 placement in [#26](DECISIONS.md); #26's reason for
    leaving Term 1 still stands. Line *following* takes its place in Term 2
    ([#57](DECISIONS.md)). — 2026-10-13

56. **Term 2 is not built toward last year's Amazon Warehouse Bot.**
    *(affects Term 2 planning.)* Ray: "I don't want to align our work on that
    project." Ray's own run (`InventoryBot` video, Drive, SY2526 Archive)
    worked, but only because the pallet faced the start. `align_to_tag`
    cannot square up to a turned pallet: the HuskyLens reports where the tag
    is on screen and how wide it looks, not which way it faces, so the
    routine only fixes a sideways offset, and it estimates distance from tag
    width, which reads long at an angle. It also needs a HuskyLens per
    robot, which the class does not have.

    **Paths not taken.** A Term 2 sequence rebuilt around the warehouse
    (servo gate, gamepad forklift, line alignment, dock-and-lift, warehouse
    run) was proposed and rejected for the same reason. A Lego blade for a
    pushing project was rejected because anything in front of the robot
    blocks its built-in front distance sensor. A claw grabber was judged a
    stretch with the class's Lego Technic kits. — 2026-10-13

57. **Line following is in Term 2, and the Line Racer is the next project
    to build.** *(affects `robotics`.)* The class has done no line following
    this year. Last year's *Project 10—The Line Racer* and the deleted
    summer-2026 P11-P14 files are the starting material; see "Line Racer —
    notes for the next thread" in STATUS. Its number and place in Term 2 are
    not decided. — 2026-10-14

58. **Projects carry no safety features.** *(affects every project.)* Ray:
    "I do not care a wit about safety in my projects. The robot weighs
    200g." No watchdog stops, no "safety" WORKs. A behaviour like braking
    when the line is lost is kept only if the task needs it. — 2026-10-13

59. **The Box Bulldozer will be a Term 2 project.** *(affects `robotics`.)*
    Ray: "It will be a project." Pushes boxes out of the P09 ring with the
    robot's face, using Ray's 20 handmade warehouse boxes with the tag
    removed. A box is delivered when the robot sees the edge and the box
    disappears from the distance sensor at the same moment (Ray's rule).
    Two-robot timed bouts, referee counts. Details and open questions are in
    STATUS. — 2026-10-13

60. **P09 is the term-ending project: students write WORK 1, then design
    two states of their own.** *(affects `robotics`: guide, scaffold,
    solution, tests.)*

    - **WORK 1** is `PATROLLING` → `TURNING` → `PATROLLING`, with the edge
      guard above the tree as the only thing that causes a turn. Students
      write all of it from P08's patterns and P03's wheel line.
    - **WORK 2 and WORK 3** are two new states, picked from a menu: Charge,
      Re-aim, Break the standoff. Each needs a name, its own light, a branch
      at the end of the chain, and a way in.
    - **The FLEX** is a third state of their own, not on the menu — so every
      student can earn it, not just a tournament winner.
    - **The match starts on OK**, P04's pattern. No gamepad, per
      [#7](DECISIONS.md); the V01 scaffold had one, and a test now fails if
      `RobotGamepad` comes back.
    - **The solution is WORK 1 only.** Students never see it; it exists for
      the testbench.
    - **The guide prints only earlier projects' code**, as
      [#29](DECISIONS.md) says, and does not print code a student already
      learned (P09 does not give `now`; P07 and P08 taught it).
    - **Struggling to design a new state is the point** of WORK 2 and WORK 3.
      The menu says what each idea does and which pattern it uses, and stops
      there.

    **Paths not taken.** Giving WORK 1 as working code ("It's the least they
    can do"). A guide that prints P09's own lines, which is what V01 tried
    to avoid and V02 briefly did. Requiring Charge (a patrolling robot
    already shoves whatever it drives into). A spinning search state (useless
    with a 3 cm range). The FLEX as "win the tournament". WORK 3 as the guard
    alone with `TURNING` in WORK 1 — the guard belongs with the states it
    serves. — 2026-10-23

61. **The catch-all `else` comes last, in the last WORK that adds a state.**
    *(affects every state-machine project.)* With the `else` in WORK 1,
    every later WORK has to go above it, and P08's students did not see
    that. P09 does it this way now. P08 changes at midterms, after the class
    has turned it in (Things task, 1/19). — 2026-10-22

62. **The builder keeps a sentence ending in a colon on the same page as the
    code, list or table it introduces.** *(affects `shared`, and every vault
    on its next build.)* "This is how P08 wrote its patrol:" at the foot of
    a page, with the code on the next, reads as nothing. Only the lead-in
    gets Word's keep-with-next, so nothing chains. Four checks in
    `test-build.js`. — 2026-10-22

63. **A guide that quotes earlier projects is tested against them.**
    *(affects `robotics/tests`.)* `regression_guides.py` fails when a code
    block in P09 appears in neither an earlier guide nor P09's own scaffold,
    or when the guide names a constant no scaffold defines. P09 broke
    silently on 10/20 when P08 changed under it; this is the check that
    would have caught it. — 2026-10-22

64. **Robots keep their own bot number and find each other over the
    radio. The roster is gone.** *(affects `robotics`: `nhs_lib`,
    `init_bot`, P11, tests.)* Adding a robot used to mean re-syncing
    every robot. Now each robot keeps its number in its ESP32's NVS;
    one with none asks "Which bot am I?", and only
    `init_bot/set_bot_number.sh` changes it after that. Every packet
    carries the sender's number, so robots learn each other's addresses
    from what they hear. The library has two ways to talk:
    `pair()` + `send()` for one partner (P11), and `broadcast()` for
    everyone (aerobics, fireflies); `receive()` serves both and never
    filters. 20 bots. No watchdog. A duplicate number shows a screen and
    flashes the Nano LED until the program stops. Full design and the
    decided list: `docs/radio_connection.md`.

    **Paths not taken.** Sharing the roster between robots over the
    radio (copies that disagree). A dynamic list of robots on the choose
    screen (it changes under the cursor). Announcing for the whole game
    (needless traffic). A watchdog heartbeat (traffic, and a slow
    partner looks dead). P11 on `broadcast()` (one missed pick freezes
    both robots). — 2026-12-15

65. **`initialize_all.sh` keeps watching, and the robot says when it is
    done.** *(affects `robotics`: `init_bot/initialize_all.sh`, tests.)*
    It syncs every robot plugged in, then keeps looking for new ones until
    Ctrl-C, so Ray can swap robots without restarting it. Each finished
    robot's Nano LED turns green: the robot itself is the signal, so no
    bot number is needed to know which one to unplug. A failed sync turns
    red and is not retried until that robot is unplugged; the rest go on.
    A port that disappears is forgotten, because the Mac names a port
    after the USB socket, so the next robot in that socket has the same
    name. The bot number is printed when the robot has one.

    **Paths not taken.** Telling robots apart by bot number (every robot
    would have to be numbered first). Reading the list of robots once at
    the start, as V03 did (a swapped-in robot was never synced). Stopping
    the whole run on one failed robot, as V03's `set -e` did.
    — 2026-12-18

66. **`init_bot/phy_robot/` is removed. Physics programs live in `physics/`,
    symlinked into `init_bot/nhs_robot/physics`.** *(affects `robotics`:
    `physics/`, `init_bot/nhs_robot/`, `tests/`.)* A second robot tree
    duplicated `lib`, `demo`, `resources`, and utility scripts for two
    physics programs (`marsRoverDrop.py`, `move.py`; `STATION_CARD.md` moved
    to `physics/guides/unit-01/`).
    Keeping them in `physics/` and linking that folder into `nhs_robot/`
    means one robot image to maintain; a program can be imported directly
    (`import physics.marsRoverDrop`) or copied into `/workspace`.
    — 2026-12-19

67. **Lab 05.06 uses a SparkFun BMA400 Qwiic accelerometer (`±16 G`, up to
    `800 Hz`, I2C `0x14`), not the Alvik's built-in IMU.** *(affects
    `robotics`: `physics/marsRoverDrop.py`; and `physics`: Lab 05.06.)*
    Hardware logs on 2026-12-19 showed the STM32 firmware locks the built-in
    LSM6DSOX at `±2.0 G` per axis (`ax = ±2.0`, `az = -1.97` to `-1.98`) and
    ~50 Hz (~20 ms packets) with no MicroPython setting to raise either.
    Bare flat drops stall near `5.4 N` while crooked padded drops clip all
    three axes up to `6.7 N`, and a 5 cm pad's stop fits inside one 20 ms
    sample so neither peak force nor `Δt` works on the built-in IMU.

    **Paths not taken.** Raising the limit to `6 N` (bare drops pass, padded
    drops fail); dropping from `30 cm` (still exceeds `2 G` on a 5 cm pad);
    averaging clipped readings (dilutes the clipped peak so bare scores
    softer); dropping eggs; buying the 4× pricier 9DoF ISM330DHCX ($45.74 vs
    $10.50). — 2026-12-19

68. **Illustrate student guides where pictures clarify concepts, and gauge
    image existence and effectiveness in the gauntlet.** *(affects `robotics`,
    `shared`, `review-gauntlet`.)* Guides were previously text-heavy because
    Claude could not draw well; Antigravity should illustrate guides wherever
    visuals help students understand a concept or step (legible in B&W print,
    no decorative clutter). The review gauntlet's student judge checks both
    whether helpful images exist and whether each one effectively clarifies
    its step. — 2026-12-20

69. **Lab 05.06 uses a custom zero-dependency BMA400 hardware-FIFO driver
    with no fallback to the built-in IMU, and a `30.0 N` (`15.0 G`) safe
    limit.** *(affects `robotics`: `nhs_lib/nhs_robotics/bma400.py`,
    `physics/marsRoverDrop.py`, `dev/bma400_drop_test.py`.)* SparkFun ships
    only a C++/Arduino library for the BMA400, not a Python/MicroPython
    package. Polling in MicroPython pauses 20–36 ms on the Alvik's
    background thread and misses sharp impact peaks, so `bma400.py` V04
    reads the chip's 1 KB hardware FIFO (`LSB[3:0], MSB[11:4]` packing,
    stride-7 `0x9E` alignment after ring-buffer wrap). If the BMA400 is
    unplugged, `marsRoverDrop.py` V12 shows `NO BMA400` and exits rather
    than reading the clipped built-in IMU. Setting `SAFE_FORCE_NEWTONS` to
    `30.0 N` (`15.0 G`) places the failure line just below the `±16 G` clip
    ceiling so any clipped drop is automatically `FAIL`.

    **Paths not taken.** Adding a third-party submodule (`micropython-bma400`
    or Soldered's library); falling back to the built-in LSM6DSOX IMU;
    polling single samples with `sleep_ms(1)` or `ticks_us()` (still hit
    20–36 ms stalls). — 2026-12-24

70. **All Python code follows PEP 8 conventions.** *(affects `shared/RAY.md`
    and all vaults.)* Added to `shared/RAY.md` V13 (79-character lines,
    4-space indent, two blank lines between top-level defs/classes,
    `snake_case` functions/variables, `CamelCase` classes, `UPPER_CASE`
    constants). — 2026-12-24
