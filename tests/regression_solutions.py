# tests/regression_solutions.py -- solution-level regression. V06
#
# Runs the real files out of solutions/, unmodified, inside the testbench.
# Every test returns (status, message) the way the rest of the suite does:
# 1 pass, 0 fail, 2 skip.

import os

from tb import scoreboard
from tb.env import Environment, HardStop, project, solution
from tb.peer import Opponent, PickPlayer
from tb.plant import Plant, Target, Track, DEFAULT_DEFECTS
from tb.stimulus import ApproachStimulus, Coverage

# Line alignment. Parked for Term 2 and renamed to sol1x. The checks
# below are kept because they are good checks, but they are written for a
# LATER design than the file now on disk -- the one that announced
# WATCH_DRIVE, WATCH_SEARCH and so on. Pointed at the current file they
# hang rather than fail, which is noise, so they are skipped on purpose.
# When the project comes back in Term 2, delete the LINE_PARKED guard at
# the top of each one and they run again.
LINE = "sol1x_line_alignment.py"
LINE_PARKED = ("parked for Term 2; the file on disk is an earlier design "
               "than these checks expect")
LINE_STATES = ("WATCH_DRIVE", "WATCH_SEARCH", "WATCH_ALIGN", "WATCH_APPROACH")

P08 = "sol08_security_bot.py"
P08_STATES = ("PATROLLING", "WARNING", "TURNING", "RUNNING")

# What the robot's distance sensor reads with nothing in front of it,
# measured by Ray on the classroom floor, 2026-10-20.
FLOOR_ECHO_CM = 19.0
P08_WARNING_MS = 5000

P09 = "sol09_sumo_bot.py"
P09_STATES = ("PATROLLING", "TURNING")

# The sumo ring: radius and rim width, in centimetres.
RING = (40.0, 7.6)

# Bumped when a run needs longer; a run that needs more than this is a bug.
WATCHDOG_MS = 90000


def _have(name):
    return os.path.exists(solution(name))


def _run_approach(stim, watchdog_ms=WATCHDOG_MS):
    plant = Plant(line_point=(40.0, 0.0),
                  line_angle_deg=stim.line_angle_deg,
                  start=stim.start_pose(),
                  defects=stim.defects)
    env = Environment(plant=plant, watchdog_ms=watchdog_ms)
    env.run(solution(LINE))
    return env


def _first_failure(*checks):
    for status, message in checks:
        if status == 0:
            return 0, message
    return 1, ""


# --------------------------------------------------------------------------
# Line alignment -- parked for Term 2, still checked
# --------------------------------------------------------------------------

def test_line_squares_up_from_one_approach():
    """One directed case, so a failure has a readable repro."""
    return 2, LINE_PARKED
    stim = ApproachStimulus(seed=1)
    env = _run_approach(stim)
    return _first_failure(
        scoreboard.check_run_completed(env.result),
        scoreboard.check_squared_up(env),
        scoreboard.check_on_the_line(env),
        scoreboard.check_no_rotate(env.monitor),
        scoreboard.check_stopped_cleanly(env.monitor),
    )


def test_line_random_approaches():
    """Generated approaches, both sides, defects on.

    This is the test that matters. Every seed puts the line somewhere
    else, aims the robot at it from a different acute angle, and picks a
    fresh theta over-report out of the measured range. The check is
    against the plant's truth, so a DUT that agrees with its own bad
    odometry still fails.
    """
    return 2, LINE_PARKED

    coverage = Coverage()
    failures = []
    for seed in range(40):
        stim = ApproachStimulus(seed)
        env = _run_approach(stim)
        coverage.sample(stim, env.monitor)
        status, message = _first_failure(
            scoreboard.check_run_completed(env.result),
            scoreboard.check_squared_up(env),
            scoreboard.check_on_the_line(env),
        )
        if status == 0:
            failures.append("%r: %s" % (stim, message))
            if len(failures) >= 3:
                break

    holes = coverage.holes(LINE_STATES)
    if failures:
        return 0, "%d/%d approaches failed. First: %s" % (
            len(failures), coverage.runs, failures[0])
    if holes:
        return 0, "all approaches passed but coverage has holes: %s" % "; ".join(holes)
    return 1, ""


def test_line_immune_to_odometry_scale():
    """The halving claim, made executable.

    P08 works by taking half of a measured angle, so a consistent scale
    error on theta must divide out. Sweep theta_scale well past its
    measured 8-13% -- from honest to absurd -- and the robot must still
    end up square. If somebody ever "fixes" the halving toward yaw, or
    hard-codes a turn, this is what catches it.
    """
    return 2, LINE_PARKED

    for scale in (0.80, 1.00, 1.08, 1.13, 1.50):
        stim = ApproachStimulus(seed=7)
        stim.defects["theta_scale"] = scale
        env = _run_approach(stim)
        status, message = _first_failure(
            scoreboard.check_run_completed(env.result),
            scoreboard.check_squared_up(env),
        )
        if status == 0:
            return 0, "theta_scale=%.2f: %s" % (scale, message)
    return 1, ""


def test_line_reaches_every_state():
    return 2, LINE_PARKED
    env = _run_approach(ApproachStimulus(seed=3))
    return _first_failure(
        scoreboard.check_run_completed(env.result),
        scoreboard.check_reached_states(env.monitor, LINE_STATES),
    )


def test_line_dead_sensors_never_drive():
    """Sensors that never come up must stop the run, loudly and still.

    This is the silent-failure case: a robot that treats 'no answer' as
    'no line' drives forward forever, certain the floor is clear.
    """
    return 2, LINE_PARKED

    defects = dict(DEFAULT_DEFECTS)
    defects["sensor_dead_ms"] = 10 ** 9         # never report
    plant = Plant(defects=defects)
    env = Environment(plant=plant, watchdog_ms=20000)
    env.run(solution(LINE))

    return _first_failure(
        scoreboard.check_run_completed(env.result),
        scoreboard.check_never_moved_before_sensors(env, env.monitor),
        scoreboard.check_lights_out(env.monitor),
    )


def test_line_slow_sensors_still_work():
    """Sensors dead for the first 150 ms, then fine. Must still square up."""
    return 2, LINE_PARKED
    stim = ApproachStimulus(seed=11)
    stim.defects["sensor_dead_ms"] = 150
    env = _run_approach(stim)
    return _first_failure(
        scoreboard.check_run_completed(env.result),
        scoreboard.check_squared_up(env),
    )


def test_line_survives_clock_rollover():
    """Start ticks_ms() just short of its rollover.

    Anything using plain subtraction instead of ticks_diff() stops working
    the moment the counter wraps, and does it silently.
    """
    return 2, LINE_PARKED
    stim = ApproachStimulus(seed=5)
    plant = Plant(line_point=(40.0, 0.0),
                  line_angle_deg=stim.line_angle_deg,
                  start=stim.start_pose(),
                  defects=stim.defects)
    env = Environment(plant=plant, watchdog_ms=WATCHDOG_MS,
                      start_ticks_ms=(1 << 30) - 3000)
    env.run(solution(LINE))
    return _first_failure(
        scoreboard.check_run_completed(env.result),
        scoreboard.check_squared_up(env),
    )


def test_line_works_with_no_screen():
    """A loose OLED shows nothing and raises nothing. The robot must still
    do its job -- no project may depend on the display to function."""
    return 2, LINE_PARKED
    stim = ApproachStimulus(seed=13)
    stim.defects["oled_present"] = False
    env = _run_approach(stim)
    return _first_failure(
        scoreboard.check_run_completed(env.result),
        scoreboard.check_squared_up(env),
    )


def test_line_cancel_stops_it():
    """Cancel held from the start: no motion, clean shutdown."""
    return 2, LINE_PARKED

    class HoldCancel:
        def touch(self, name, env):
            return name == "cancel"

    plant = Plant()
    env = Environment(plant=plant, stimulus=HoldCancel(), watchdog_ms=20000)
    env.run(solution(LINE))
    if env.result.error is not None:
        return 0, "DUT raised %s" % env.result.error
    if env.plant.distance_travelled_cm > 1.0:
        return 0, "moved %.1f cm with Cancel held" % env.plant.distance_travelled_cm
    return scoreboard.check_stopped_cleanly(env.monitor)


# --------------------------------------------------------------------------
# P08 -- the security bot
# --------------------------------------------------------------------------

def _run_security_bot(target, watchdog_ms=WATCHDOG_MS, defects=None,
                      stimulus=None):
    plant = Plant(target=target, defects=defects)
    env = Environment(plant=plant, stimulus=stimulus, watchdog_ms=watchdog_ms)
    env.run(solution(P08))
    return env


def _ran_without_raising(env):
    if env.result.error is not None:
        return 0, "DUT raised %s" % env.result.error
    return 1, ""


FLOOR = dict(DEFAULT_DEFECTS, floor_echo_cm=FLOOR_ECHO_CM)


def _state_spans(monitor):
    """(state, entered_ms, left_ms) for each state the screen showed, in
    order. The last one is left when the run ends."""
    spans = []
    for stamp, _kind, args in monitor.of("display"):
        name = args[1].strip()
        if not name.isupper():
            continue
        if spans and spans[-1][0] == name:
            continue
        if spans:
            spans[-1][2] = stamp
        spans.append([name, stamp, None])
    if spans:
        spans[-1][2] = monitor.clock.now_ms
    return spans


def _first_span(monitor, state):
    for span in _state_spans(monitor):
        if span[0] == state:
            return span
    return None


def test_p08_stands_its_ground_runs_the_whole_machine():
    """A target that never moves has to walk the robot through every
    state: spot it, warn it, fail to scare it, turn, run, peek. The floor
    echo is on, because that is the classroom."""
    if not _have(P08):
        return 2, "%s not written yet" % P08
    env = _run_security_bot(Target(80.0, 0.0, "stand"), watchdog_ms=40000,
                            defects=FLOOR)
    states = env.monitor.states_shown()
    return _first_failure(
        _ran_without_raising(env),
        scoreboard.check_reached_states(env.monitor, P08_STATES),
        (1, "") if states[:3] == ["PATROLLING", "WARNING", "TURNING"]
        else (0, "went %s, expected patrol then warn then turn"
              % " -> ".join(states[:3])),
        _backs_up_before_turning(env.monitor),
        scoreboard.check_stopped_cleanly(env.monitor),
    )


def _backs_up_before_turning(monitor):
    """The retreat starts by reversing away from the clown, so the turn
    does not swing a corner into it."""
    blocking = [(t[1], t[2][0]) for t in monitor.transactions
                if t[1] in ("move", "rotate")]
    if not blocking:
        return 0, "never retreated"
    kind, amount = blocking[0]
    if kind != "move" or amount >= 0:
        return 0, "retreat began with %s(%s), expected a move backwards" % (
            kind, amount)
    if len(blocking) < 2 or blocking[1][0] != "rotate":
        return 0, "did not turn after backing up"
    return 1, ""


def test_p08_warns_for_five_seconds_standing_still_and_flashing():
    """A clown that will not leave gets the full warning: about five
    seconds, the robot standing still, the red light going on and off,
    and no move() or rotate() until it is over."""
    if not _have(P08):
        return 2, "%s not written yet" % P08
    env = _run_security_bot(Target(80.0, 0.0, "stand"), watchdog_ms=40000,
                            defects=FLOOR)
    span = _first_span(env.monitor, "WARNING")
    if span is None:
        return 0, "never warned: %s" % " -> ".join(env.monitor.states_shown())
    _name, start, end = span
    lasted = end - start
    if not P08_WARNING_MS <= lasted <= P08_WARNING_MS + 300:
        return 0, "warned for %d ms, expected about %d" % (lasted,
                                                          P08_WARNING_MS)

    inside = [t for t in env.monitor.transactions if start <= t[0] < end]
    blocking = [t[1] for t in inside if t[1] in ("move", "rotate")]
    if blocking:
        return 0, "called %s during the warning" % ", ".join(blocking)
    moving = [t[2] for t in inside if t[1] == "drive" and t[2] != (0, 0)]
    if moving:
        return 0, "drove at %s during the warning" % (moving[0],)

    colours = [t[2][1] for t in inside if t[1] == "led" and t[2][0] == "left"]
    changes = sum(1 for a, b in zip(colours, colours[1:]) if a != b)
    if (1, 0, 0) not in colours:
        return 0, "red never came on during the warning"
    if any(c not in ((1, 0, 0), (0, 0, 0)) for c in colours):
        return 0, "showed a colour other than red or off: %s" % (
            sorted(set(colours)),)
    if changes < 10:
        return 0, "light changed %d times in the warning; it should flash" % (
            changes)
    return 1, ""


def test_p08_lets_a_fleeing_target_go():
    """The clown backs off during the warning and the robot goes back on
    patrol -- nothing frightened it, so no retreat. With the floor echo
    on, a clown that has gone reads about 19 cm, not 999, so this is the
    check that FLED_CM sits below the floor."""
    if not _have(P08):
        return 2, "%s not written yet" % P08
    # The clown notices only once the robot is inside SPOT_CM and
    # rolling to a stop, so the warning is real before it moves.
    env = _run_security_bot(
        Target(80.0, 0.0, "flee", speed_cms=25.0, notice_cm=9.0),
        watchdog_ms=25000, defects=FLOOR)
    states = env.monitor.states_shown()
    if states[:3] != ["PATROLLING", "WARNING", "PATROLLING"]:
        return 0, "went %s, expected patrol then warn then patrol" % (
            " -> ".join(states[:4]))
    if env.monitor.saw("rotate") or env.monitor.saw("move"):
        return 0, "retreated from a clown that left"
    return _ran_without_raising(env)


def test_p08_floor_is_not_a_clown():
    """The sensor sees the floor at about 19 cm. An empty classroom must
    never make the robot warn."""
    if not _have(P08):
        return 2, "%s not written yet" % P08
    env = _run_security_bot(None, watchdog_ms=20000, defects=FLOOR)
    states = env.monitor.states_shown()
    if states != ["PATROLLING"]:
        return 0, "left patrol in an empty room with the floor at %.0f cm: %s" % (
            FLOOR_ECHO_CM, " -> ".join(states[:6]))
    return _first_failure(_ran_without_raising(env),
                          scoreboard.check_stopped_cleanly(env.monitor))


def test_p08_empty_room_never_leaves_patrol():
    """Nothing in front of it means get_closest_distance() reports 999.
    A robot that advances on 999 has its comparison backwards."""
    if not _have(P08):
        return 2, "%s not written yet" % P08
    env = _run_security_bot(None, watchdog_ms=20000)
    states = env.monitor.states_shown()
    if states != ["PATROLLING"]:
        return 0, "left patrol with an empty room: %s" % " -> ".join(states)
    return _first_failure(_ran_without_raising(env),
                          scoreboard.check_stopped_cleanly(env.monitor))


def test_p08_works_with_no_screen_either():
    """A loose OLED shows nothing and raises nothing. The robot still has
    to run -- but with no display there is no state to read, so this only
    checks that it survives and moves."""
    if not _have(P08):
        return 2, "%s not written yet" % P08
    env = _run_security_bot(Target(80.0, 0.0, "stand"), watchdog_ms=40000,
                            defects=dict(DEFAULT_DEFECTS, oled_present=False))
    if env.plant.distance_travelled_cm < 10.0:
        return 0, "barely moved without a screen"
    return _first_failure(_ran_without_raising(env),
                          scoreboard.check_stopped_cleanly(env.monitor))


# --------------------------------------------------------------------------
# P09 -- the sumo bot
# --------------------------------------------------------------------------

class _HoldOkAt:
    """The student's finger. Holds the robot's OK pad from this moment
    on -- P04's start. No gamepad anywhere in P09 (DECISIONS #7)."""

    def __init__(self, sim_ms):
        self.sim_ms = sim_ms

    def touch(self, name, env):
        return name == "ok" and env.clock.now_ms >= self.sim_ms


class _HoldCancel:
    def touch(self, name, env):
        return name == "cancel"


P09_SCAFFOLD = os.path.join(os.path.dirname(os.path.dirname(solution(P09))),
                            "projects", "p09_sumo_bot.py")


def _run_sumo(target=None, start_ms=200, watchdog_ms=WATCHDOG_MS,
              stimulus=None, defects=None, path=None):
    plant = Plant(ring=RING, target=target, defects=defects,
                  start=(0.0, 0.0, 0.0))
    env = Environment(plant=plant,
                      stimulus=stimulus or _HoldOkAt(start_ms),
                      watchdog_ms=watchdog_ms)
    env.run(path or solution(P09))
    return env


def _stays_in_the_ring(path):
    env = _run_sumo(watchdog_ms=60000, path=path)
    return _first_failure(
        _ran_without_raising(env),
        scoreboard.check_stayed_in_ring(env),
        scoreboard.check_reached_states(env.monitor, ("PATROLLING", "TURNING")),
        scoreboard.check_stopped_cleanly(env.monitor),
    )


def test_p09_stays_in_the_ring():
    """WORK 1 in one check. An empty ring, a full minute, and the robot
    has to still be on it. Checked against the plant's own position --
    a robot with a broken edge test says nothing, it just drives away."""
    if not _have(P09):
        return 2, "%s not written yet" % P09
    return _stays_in_the_ring(solution(P09))


def test_p09_edge_beats_a_shove():
    """A target glued to the robot's nose, so the patrol pushes it
    forever. The only thing that can stop the robot following it off
    the ring is the guard above the tree."""
    if not _have(P09):
        return 2, "%s not written yet" % P09
    env = _run_sumo(target=Target(10.0, 0.0, "glued", gap_cm=2.0),
                    watchdog_ms=45000)
    if "TURNING" not in env.monitor.states_shown():
        return 0, "pushed forever and never turned at the rim"
    return _first_failure(_ran_without_raising(env),
                          scoreboard.check_stayed_in_ring(env))


def test_p09_waits_for_ok():
    """Armed is not started. Nothing may turn a wheel before OK."""
    if not _have(P09):
        return 2, "%s not written yet" % P09
    start_ms = 5000
    env = _run_sumo(start_ms=start_ms, watchdog_ms=25000)
    return _first_failure(
        _ran_without_raising(env),
        scoreboard.check_no_motion_before(env.monitor, start_ms),
    )


def test_p09_cancel_stops_it_before_the_match():
    """Cancel has to work while the robot is still waiting for OK.
    Without that the only way out is the battery."""
    if not _have(P09):
        return 2, "%s not written yet" % P09
    env = _run_sumo(stimulus=_HoldCancel(), watchdog_ms=20000)
    if env.result.watchdog:
        return 0, "Cancel did not get out of the wait for OK"
    if env.plant.distance_travelled_cm > 1.0:
        return 0, "moved %.1f cm with Cancel held" % env.plant.distance_travelled_cm
    return _first_failure(_ran_without_raising(env),
                          scoreboard.check_stopped_cleanly(env.monitor))


def test_p09_stays_in_with_the_floor_echo():
    """The sensor sees the floor at about 19 cm. WORK 1 ignores the
    distance sensor, so the floor must change nothing."""
    if not _have(P09):
        return 2, "%s not written yet" % P09
    env = _run_sumo(watchdog_ms=30000, defects=FLOOR)
    extra = set(env.monitor.states_shown()) - {"PATROLLING", "TURNING"}
    if extra:
        return 0, "showed %s with the floor at %.0f cm" % (
            ", ".join(sorted(extra)), FLOOR_ECHO_CM)
    return _first_failure(_ran_without_raising(env),
                          scoreboard.check_stayed_in_ring(env))


def test_p09_has_no_gamepad():
    """DECISIONS #7: sumo is autonomous, and a bout starts on the robot's
    own OK pad. A gamepad brings pairing, WiFi and a flat controller back
    to tournament day."""
    for path in (solution(P09), P09_SCAFFOLD):
        if not os.path.exists(path):
            continue
        with open(path) as handle:
            if "RobotGamepad" in handle.read():
                return 0, "%s uses RobotGamepad" % os.path.basename(path)
    return 1, ""


# --------------------------------------------------------------------------
# P10 -- the line racer
# --------------------------------------------------------------------------

P10 = "sol10_line_racer.py"
P10_SCAFFOLD = os.path.join(os.path.dirname(os.path.dirname(solution(P10))),
                            "projects", "p10_line_racer.py")

# The board: line from x = 0 to x = 150, a black end region past each
# end, and an obstacle on the line halfway.
P10_TRACK_END_CM = 150.0
P10_OBSTACLE = (75.0, 0.0)
# Pitsco TETRIX MAX channel (32 mm x 32 mm cross-section): corner radius 2.26 cm.
P10_OBSTACLE_RADIUS_CM = 2.3
P10_ROBOT_HALF_WIDTH_CM = 5.0


class _HoldPadAt:
    """Holds one touch pad from sim_ms on. OK starts the race, Center
    starts ping-pong."""

    def __init__(self, pad, sim_ms=500):
        self.pad = pad
        self.sim_ms = sim_ms

    def touch(self, name, env):
        return name == self.pad and env.clock.now_ms >= self.sim_ms


class _TracePlant(Plant):
    """A plant that remembers where the robot has really been."""

    def __init__(self, *args, **kwargs):
        self.trace = []
        Plant.__init__(self, *args, **kwargs)

    def _advance_pose(self, distance_cm, turn_deg):
        Plant._advance_pose(self, distance_cm, turn_deg)
        self.trace.append((self.x, self.y))


def _run_racer(pad, watchdog_ms, path=None, obstacle=True):
    target = None
    if obstacle:
        target = Target(P10_OBSTACLE[0], P10_OBSTACLE[1], "stand",
                        radius_cm=P10_OBSTACLE_RADIUS_CM)
    plant = _TracePlant(track=Track(0.0, P10_TRACK_END_CM),
                        start=(2.0, 0.0, 0.0), target=target)
    env = Environment(plant=plant, stimulus=_HoldPadAt(pad),
                      watchdog_ms=watchdog_ms)
    env.run(path or solution(P10))
    return env


def _went_round_on_the_left(trace):
    """Truth from the plant: beside the obstacle the robot was on its
    left (+y, for a robot heading along +x), and never inside it."""
    ox, oy = P10_OBSTACLE
    clear = P10_OBSTACLE_RADIUS_CM + P10_ROBOT_HALF_WIDTH_CM - 1.0
    beside = [y for x, y in trace if abs(x - ox) < 3.0]
    if not beside:
        return 0, "never drew level with the obstacle"
    for x, y in trace:
        if ((x - ox) ** 2 + (y - oy) ** 2) ** 0.5 < clear:
            return 0, "drove into the obstacle at (%.1f, %.1f)" % (x, y)
    if min(beside) < 0:
        return 0, "passed the obstacle on the right"
    return 1, ""


def test_p10_races_to_the_end():
    """OK starts the race. The robot follows the line, goes round the
    obstacle to the LEFT, finds the line again and follows it to the
    end -- all judged on where the plant says it really went."""
    if not _have(P10):
        return 2, "%s not written yet" % P10
    env = _run_racer("ok", watchdog_ms=60000)
    trace = env.plant.trace
    after = [abs(y) for x, y in trace
             if P10_OBSTACLE[0] + 30.0 < x < P10_TRACK_END_CM - 5.0]
    if not after:
        return 0, "never got past the obstacle"
    if min(after) > 1.5:
        return 0, "never found the line again after the obstacle"
    end = [abs(y) for x, y in trace if abs(x - P10_TRACK_END_CM) < 2.0]
    if not end or min(end) > 3.0:
        return 0, "did not follow the line to the end"
    return _first_failure(_ran_without_raising(env),
                          _went_round_on_the_left(trace))


def test_p10_race_runs_off_the_end():
    """In a race the robot just runs blind past the end; a student
    picks it up. Only Center turns it around."""
    if not _have(P10):
        return 2, "%s not written yet" % P10
    env = _run_racer("ok", watchdog_ms=60000)
    furthest = max(x for x, _y in env.plant.trace)
    if furthest < P10_TRACK_END_CM + 15.0:
        return 0, "turned back at the end in a race (got to x=%.0f)" % furthest
    return _ran_without_raising(env)


def test_p10_ping_pong():
    """Center starts the FLEX. All three sensors on an end region spin
    the robot round, so it shuttles end to end, round the obstacle on
    its own left each way, and stays on the board."""
    if not _have(P10):
        return 2, "%s not written yet" % P10
    env = _run_racer("center", watchdog_ms=150000)
    trace = env.plant.trace
    visits = []
    for x, _y in trace:
        end = "far" if x > P10_TRACK_END_CM - 5.0 else (
            "near" if x < 5.0 else None)
        if end and (not visits or visits[-1] != end):
            visits.append(end)
    if visits.count("far") < 2:
        return 0, "reached the far end %d time(s): %s" % (
            visits.count("far"), visits)
    for x, y in trace:
        if abs(y) > 25.0 or not -15.0 < x < P10_TRACK_END_CM + 15.0:
            return 0, "left the board at (%.0f, %.0f)" % (x, y)
    return _ran_without_raising(env)


def test_p10_scaffold_runs():
    """The given code in the scaffold runs as handed out: the two-button
    start, the line-sensor reader and the screen, with no state yet."""
    if not os.path.exists(P10_SCAFFOLD):
        return 2, "scaffold not written yet"
    for pad in ("ok", "center"):
        env = _run_racer(pad, watchdog_ms=5000, path=P10_SCAFFOLD)
        status = _ran_without_raising(env)
        if status[0] == 0:
            return 0, "started on %s: %s" % (pad, status[1])
        if env.plant.distance_travelled_cm > 1.0:
            return 0, "the bare scaffold moved the robot"
    return 1, ""


# --------------------------------------------------------------------------
# P11 -- Rock Paper Scissors, against a scripted robot on the radio
# --------------------------------------------------------------------------

P11 = "sol11_rock_paper_scissors.py"

BLUE, YELLOW, MAGENTA = (0, 0, 1), (1, 1, 0), (1, 0, 1)
GREEN, RED, WHITE = (0, 1, 0), (1, 0, 0), (1, 1, 1)


def _run_game(opponent, player, watchdog_ms=120000):
    env = Environment(stimulus=player, peer=opponent,
                      watchdog_ms=watchdog_ms)
    env.run(solution(P11))
    return env


def _sent(env):
    """What the DUT sent the opponent and was told had arrived."""
    return [args[1] for _, kind, args in env.monitor.transactions
            if kind == "radio_send" and args[2]]


def _screens(env):
    return env.monitor.display_lines()


def _results(env):
    """Each round's result, from the bottom line of the result screen."""
    return [line3 for _, _, line3 in _screens(env)
            if line3 in ("YOU WIN", "YOU LOSE", "TIE")]


def _left_led(env):
    """The left light's colours in order, repeats squeezed out."""
    colours = []
    for _, kind, args in env.monitor.transactions:
        if kind == "led" and args[0] == "left":
            if not colours or colours[-1] != args[1]:
                colours.append(args[1])
    return colours


def _finished_cleanly(env):
    if env.result.error is not None:
        return 0, "DUT raised %s" % env.result.error
    if env.result.watchdog:
        return 0, "never ended; the watchdog stopped it"
    return 1, ""


def _game(picks, their_picks, **opponent_options):
    opponent = Opponent(picks=their_picks, **opponent_options)
    return _run_game(opponent, PickPlayer(picks))


def test_p11_plays_and_keeps_score():
    """Four rounds, a win, a loss and two ties: the score and the lights
    are right, every pick goes out with its round number, and Cancel
    sends QUIT."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    env = _game(["ROCK", "PAPER", "SCISSORS", "ROCK"],
                ["SCISSORS", "SCISSORS", "SCISSORS", "ROCK"])
    status = _finished_cleanly(env)
    if status[0] == 0:
        return status
    if _sent(env) != ["1 ROCK", "2 PAPER", "3 SCISSORS", "4 ROCK", "QUIT"]:
        return 0, "sent %s" % _sent(env)
    results = _results(env)
    if results != ["YOU WIN", "YOU LOSE", "TIE", "TIE"]:
        return 0, "results shown: %s" % results
    last_score = _screens(env)[-1][0]
    if last_score != "Me 1 Bot 7: 1":
        return 0, "final score line %r" % last_score
    colours = _left_led(env)
    for colour, name in ((BLUE, "blue"), (YELLOW, "yellow"),
                         (GREEN, "green"), (RED, "red"), (WHITE, "white")):
        if colour not in colours:
            return 0, "the lights were never %s" % name
    if env.peer.got_quit is not True:
        return 0, "the opponent was never told the game ended"
    return 1, ""


def test_p11_screens_show_the_picks():
    """Waiting shows your pick. The result shows both picks and who won."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    env = _game(["PAPER"], ["ROCK"])
    screens = _screens(env)
    if not any(line2 == "You: PAPER" and line1.startswith("Me ")
               for line1, line2, _ in screens):
        return 0, "the waiting screen never showed 'You: PAPER'"
    if ("You: PAPER", "Bot 7: ROCK", "YOU WIN") not in screens:
        return 0, "no result screen with both picks: %s" % (screens,)
    for line in [line for screen in screens for line in screen]:
        if len(line) > 16:
            return 0, "%r is too long for the screen" % line
    return 1, ""


def test_p11_result_stays_up():
    """A result stays on the screen for SHOW_MS before the next round."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    env = _game(["ROCK", "ROCK"], ["PAPER", "PAPER"])
    shown = None
    for stamp, kind, args in env.monitor.transactions:
        if kind != "display":
            continue
        if args[2] in ("YOU WIN", "YOU LOSE", "TIE"):
            shown = stamp
        elif args[1] == "PICKING" and shown is not None:
            if stamp - shown < 3000:
                return 0, "the result was up for only %d ms" % (stamp - shown)
            return _finished_cleanly(env)
    return 0, "never went from a result back to PICKING"


def test_p11_magenta_when_they_picked_first():
    """The opponent picks while the DUT is still showing the last result.
    The DUT keeps that pick for the new round, turns magenta, and the
    round still scores right."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    env = _game(["ROCK", "PAPER", "ROCK"], ["ROCK", "ROCK", "SCISSORS"],
                delay_ms=-2000)
    status = _finished_cleanly(env)
    if status[0] == 0:
        return status
    if MAGENTA not in _left_led(env):
        return 0, "never turned magenta"
    results = _results(env)
    if results != ["TIE", "YOU WIN", "YOU WIN"]:
        return 0, "results shown: %s" % results
    return 1, ""


def test_p11_duplicates_are_harmless():
    """Copies of picks, both ways, change nothing: the DUT is told its
    first few sends failed, so it sends them again, and every one of the
    opponent's picks arrives twice."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    env = _game(["ROCK", "PAPER", "SCISSORS"],
                ["PAPER", "PAPER", "ROCK"], lose_acks=3, send_twice=True)
    status = _finished_cleanly(env)
    if status[0] == 0:
        return status
    results = _results(env)
    if results != ["YOU LOSE", "TIE", "YOU LOSE"]:
        return 0, "results shown: %s" % results
    if _screens(env)[-1][0] != "Me 0 Bot 7: 2":
        return 0, "final score line %r" % _screens(env)[-1][0]
    return 1, ""


def test_p11_ignores_other_robots():
    """Picks from a robot that is not the opponent change nothing."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    # The DUT is 3, the opponent 7, and bot 5 sends picks too.
    opponent = Opponent(picks=["ROCK", "ROCK"], stranger=5)
    env = _run_game(opponent, PickPlayer(["SCISSORS", "PAPER"]))
    status = _finished_cleanly(env)
    if status[0] == 0:
        return status
    results = _results(env)
    if results != ["YOU LOSE", "YOU WIN"]:
        return 0, "results shown: %s" % results
    if any("Bot 5:" in line1 for line1, _, _ in _screens(env)
           if line1.startswith("Me ")):
        return 0, "played bot 5 instead of bot 7"
    return 1, ""


def test_p11_opponent_quits():
    """The opponent sends QUIT: the DUT says so and ends on its own."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    opponent = Opponent(picks=["ROCK", "ROCK", "ROCK"], quit_after=1)
    env = _run_game(opponent,
                    PickPlayer(["PAPER", "PAPER", "PAPER"],
                               quit_after_ms=None))
    status = _finished_cleanly(env)
    if status[0] == 0:
        return status
    if "Bot 7 quit." not in _screens(env)[-1]:
        return 0, "last screen %s" % (_screens(env)[-1],)
    if "QUIT" in _sent(env):
        return 0, "sent QUIT back to a robot that had already quit"
    return 1, ""


def test_p11_opponent_gone():
    """The opponent is switched off after pairing: the pick fails after
    about 2 seconds, and the DUT says the other robot is gone and ends."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    env = _run_game(Opponent(picks=["ROCK"], gone_at_ms=2500),
                    PickPlayer(["ROCK"], quit_after_ms=None))
    status = _finished_cleanly(env)
    if status[0] == 0:
        return status
    if "Bot 7 is gone." not in _screens(env)[-1]:
        return 0, "last screen %s" % (_screens(env)[-1],)
    tries = [stamp for stamp, kind, _ in env.monitor.transactions
             if kind == "radio_send"]
    if not tries:
        return 0, "never tried to send"
    return 1, ""


class _Script:
    """Touch pads pressed at set times: (start_ms, end_ms, pad), and
    Cancel held from cancel_ms on, if given."""

    def __init__(self, presses, cancel_ms=None):
        self.presses = presses
        self.cancel_ms = cancel_ms

    def touch(self, name, env):
        now = env.clock.now_ms
        for start, end, pad in self.presses:
            if start <= now < end:
                return name == pad
        return (name == "cancel" and self.cancel_ms is not None
                and now >= self.cancel_ms)


def _ups_then_ok(start_ms, ups):
    """Up ups times, then OK, 300 ms apart, from start_ms."""
    presses = []
    at = start_ms
    for _ in range(ups):
        presses.append((at, at + 100, "up"))
        at += 300
    presses.append((at, at + 100, "ok"))
    return presses


def _run_pairing(opponent, presses, cancel_ms=None, watchdog_ms=20000):
    env = Environment(stimulus=_Script(presses, cancel_ms), peer=opponent,
                      watchdog_ms=watchdog_ms)
    env.run(solution(P11))
    return env


def _paired_screen(env):
    """Whether the DUT reached its first PICKING screen."""
    return any(line2 == "PICKING" for _, line2, _ in _screens(env))


def test_pair_asks_for_a_number():
    """A robot with no number asks "Which bot am I?", keeps the answer,
    and then pairs as that number."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    opponent = Opponent(dut_bot=None)
    opponent.dut_bot = 3            # what the student will choose
    opponent.chooses = 3
    presses = _ups_then_ok(300, 2) + _ups_then_ok(1500, 5)
    env = _run_pairing(opponent, presses, cancel_ms=8000)
    if _screens(env)[0] != ("Which bot am I?", "Bot 1", "Up/Down, then OK"):
        return 0, "first screen %s" % (_screens(env)[0],)
    if opponent.dut_nvs.get('bot') != 3:
        return 0, "kept %r as the number" % opponent.dut_nvs.get('bot')
    if not _paired_screen(env):
        return 0, "never paired; last screen %s" % (_screens(env)[-1],)
    return _finished_cleanly(env)


def test_pair_starts_on_the_last_choice():
    """The choose screen starts on the robot chosen last time, and OK
    alone pairs with it."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    opponent = Opponent()
    opponent.dut_nvs['last'] = 7
    env = _run_pairing(opponent, [(300, 400, "ok")], cancel_ms=6000)
    if _screens(env)[0] != ("I am Bot 3", "Play Bot 7?", "Up/Down, then OK"):
        return 0, "first screen %s" % (_screens(env)[0],)
    if not _paired_screen(env):
        return 0, "never paired; last screen %s" % (_screens(env)[-1],)
    return _finished_cleanly(env)


def test_pair_remembers_the_choice():
    """The robot chosen is kept for next time."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    opponent = Opponent()
    _run_pairing(opponent, _ups_then_ok(300, 5), cancel_ms=6000)
    if opponent.dut_nvs.get('last') != 7:
        return 0, "kept %r as the last choice" % opponent.dut_nvs.get('last')
    return 1, ""


def test_pair_looks_until_the_partner_starts():
    """A partner that starts late: "Looking for Bot 7..." until it does,
    then the game starts."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    env = _run_pairing(Opponent(starts_at_ms=6000), _ups_then_ok(300, 5),
                       cancel_ms=10000)
    looking = [stamp for stamp, kind, args in env.monitor.transactions
               if kind == "display" and args[0] == "Looking for"]
    playing = [stamp for stamp, kind, args in env.monitor.transactions
               if kind == "display" and args[1] == "PICKING"]
    if not looking or not playing:
        return 0, "looking %s, playing %s" % (looking, playing)
    if not looking[0] < 6000 <= playing[0]:
        return 0, "looked at %d, played at %d" % (looking[0], playing[0])
    return _finished_cleanly(env)


def test_pair_waits_to_be_chosen_back():
    """A partner that is still choosing: "Waiting for it to choose you."
    until it chooses this robot, then the game starts."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    env = _run_pairing(Opponent(chooses_at_ms=6000), _ups_then_ok(300, 5),
                       cancel_ms=10000)
    waiting = [stamp for stamp, kind, args in env.monitor.transactions
               if kind == "display" and args[0] == "Found Bot 7."]
    playing = [stamp for stamp, kind, args in env.monitor.transactions
               if kind == "display" and args[1] == "PICKING"]
    if not waiting or not playing:
        return 0, "waiting %s, playing %s" % (waiting, playing)
    if not waiting[0] < 6000 <= playing[0]:
        return 0, "waited at %d, played at %d" % (waiting[0], playing[0])
    return _finished_cleanly(env)


def test_pair_never_with_a_robot_that_chose_another():
    """A partner that chose someone else: the robot waits, and never
    plays or sends it a pick."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    env = _run_pairing(Opponent(chooses=5), _ups_then_ok(300, 5),
                       watchdog_ms=15000)
    if _paired_screen(env) or env.monitor.saw("radio_send"):
        return 0, "played a robot that never chose it back"
    if not any(line1 == "Found Bot 7." for line1, _, _ in _screens(env)):
        return 0, "never showed the waiting screen"
    return 1, ""


def test_pair_cancel_goes_back_to_choosing():
    """Cancel while looking goes back to the choose screen; Cancel there
    ends the program, having sent nothing."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    presses = _ups_then_ok(300, 5) + [(4000, 4100, "cancel"),
                                      (5000, 5100, "cancel")]
    opponent = Opponent(gone=True)
    env = _run_pairing(opponent, presses)
    chooses = [args for _, kind, args in env.monitor.transactions
               if kind == "display" and args[1] == "Play Bot 7?"]
    if len(chooses) < 2:
        return 0, "the choose screen came back %d times" % (len(chooses) - 1)
    if env.monitor.saw("radio_send"):
        return 0, "sent a message without pairing"
    if [t for t in opponent.dut_announces if t > 5100]:
        return 0, "still announced after Cancel ended the program"
    return _finished_cleanly(env)


def test_pair_room_goes_quiet():
    """Once paired, the robot never announces again."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    opponent = Opponent(picks=["ROCK", "ROCK"])
    env = _run_game(opponent, PickPlayer(["PAPER", "PAPER"]))
    status = _finished_cleanly(env)
    if status[0] == 0:
        return status
    if not opponent.dut_announces:
        return 0, "never announced"
    late = [t for t in opponent.dut_announces if t > opponent.paired_ms]
    if late:
        return 0, "announced %d times after pairing" % len(late)
    return 1, ""


def test_duplicate_number_while_looking():
    """Another Bot 3 appears while this robot is looking for its partner:
    the duplicate screen, and pairing never finishes."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    env = _run_pairing(Opponent(starts_at_ms=8000, duplicate_at_ms=3000),
                       _ups_then_ok(300, 5), watchdog_ms=12000)
    if not isinstance(env.result.error, HardStop):
        return 0, "the program went on: %r" % env.result.error
    if _paired_screen(env):
        return 0, "paired anyway"
    if _screens(env)[-1] != ("Another robot", "is also Bot 3.",
                             "See Mr. Salemi."):
        return 0, "last screen %s" % (_screens(env)[-1],)
    return 1, ""


def test_pair_announces_while_choosing():
    """A robot on the choose screen already says it is here, once a
    second, so a partner that chose it first finds it straight away."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    opponent = Opponent()
    _run_pairing(opponent, _ups_then_ok(4000, 5), cancel_ms=9000)
    choosing = [t for t in opponent.dut_announces if t < 4000]
    if not 3 <= len(choosing) <= 5:
        return 0, "announced %d times in its first 4 s" % len(choosing)
    return 1, ""


def test_pair_keeps_a_pick_sent_while_pairing():
    """The partner chooses back late and picks at once, so its pick
    arrives with its HELLO, while this robot is still pairing. The pick
    is kept for the first receive(), and the round scores right."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    env = _game(["PAPER", "ROCK"], ["ROCK", "ROCK"], chooses_at_ms=6000,
                delay_ms=0)
    status = _finished_cleanly(env)
    if status[0] == 0:
        return status
    if _results(env) != ["YOU WIN", "TIE"]:
        return 0, "results shown: %s" % _results(env)
    return 1, ""


def test_duplicate_number_stops_everything():
    """Another robot is also Bot 3: the screen says so, the Nano LED
    flashes red, yellow, green, and nothing returns."""
    if not _have(P11):
        return 2, "%s not written yet" % P11
    opponent = Opponent(picks=["ROCK"] * 5, duplicate_at_ms=6000)
    env = Environment(stimulus=PickPlayer(["PAPER"] * 5, quit_after_ms=None),
                      peer=opponent, watchdog_ms=20000)
    env.run(solution(P11))
    if not isinstance(env.result.error, HardStop):
        return 0, "the program went on: %r" % env.result.error
    if _screens(env)[-1] != ("Another robot", "is also Bot 3.",
                             "See Mr. Salemi."):
        return 0, "last screen %s" % (_screens(env)[-1],)
    colours = [args[0] for _, kind, args in env.monitor.transactions
               if kind == "nano_led"]
    for colour in ((255, 0, 0), (255, 255, 0), (0, 255, 0)):
        if colour not in colours:
            return 0, "the Nano LED never showed %s" % (colour,)
    return 1, ""


P11_SCAFFOLD = project("p11_rock_paper_scissors.py")


def _read(path):
    with open(path) as handle:
        return handle.read()


class _ChooseThenCancel:
    """Pair with bot 7, then hold Cancel from cancel_ms."""

    def __init__(self, cancel_ms=5000):
        self.script = _ups_then_ok(300, 5)
        self.cancel_ms = cancel_ms

    def touch(self, name, env):
        now = env.clock.now_ms
        for start, end, pad in self.script:
            if start <= now < end:
                return name == pad
        return name == "cancel" and now >= self.cancel_ms


def test_p11_scaffold_runs():
    """The given code in the scaffold runs as handed out: it pairs with
    the other robot, listens, and on Cancel tells it QUIT and ends. With no
    state yet it sends no pick."""
    if not os.path.exists(P11_SCAFFOLD):
        return 2, "scaffold not written yet"
    env = Environment(stimulus=_ChooseThenCancel(),
                      peer=Opponent(picks=["ROCK"]), watchdog_ms=20000)
    env.run(P11_SCAFFOLD)
    status = _finished_cleanly(env)
    if status[0] == 0:
        return status
    if _sent(env) != ["QUIT"]:
        return 0, "the bare scaffold sent %s" % _sent(env)
    if "You quit." not in _screens(env)[-1]:
        return 0, "last screen %s" % (_screens(env)[-1],)
    return 1, ""


def _code_lines(text):
    """Non-blank lines that are not comments, stripped."""
    return [line.strip() for line in text.split("\n")
            if line.strip() and not line.strip().startswith("#")]


def test_p11_scaffold_marks_work_in_one_place():
    """WORK 1, 2 and 3 are named once each, all in the one block where
    the state machine goes, and nowhere else in the file."""
    if not os.path.exists(P11_SCAFFOLD):
        return 2, "scaffold not written yet"
    lines = _read(P11_SCAFFOLD).split("\n")
    start = [i for i, line in enumerate(lines)
             if "===== YOUR STATE MACHINE =====" in line]
    if len(start) != 1:
        return 0, ("expected one YOUR STATE MACHINE block, found %d"
                   % len(start))
    end = start[0]
    while lines[end].strip().startswith("#"):
        end += 1
    for i, line in enumerate(lines):
        if "WORK" in line and not start[0] <= i < end:
            return 0, "line %d names WORK outside the block: %r" % (
                i + 1, line.strip())
    block = "\n".join(lines[start[0]:end])
    for label in ("WORK 1", "WORK 2", "WORK 3"):
        if block.count(label) != 1:
            return 0, "%s appears %d times in the block" % (
                label, block.count(label))
    return 1, ""


def test_p11_scaffold_is_the_solution_without_its_branches():
    """Every line of code in the scaffold is the solution's, and the only
    code missing is the three branches. Catches the two drifting apart."""
    if not os.path.exists(P11_SCAFFOLD) or not _have(P11):
        return 2, "scaffold or solution not written yet"
    sol = _read(solution(P11))
    sol = sol[sol.index('"""', 3) + 3:]
    start = sol.index("# WORK 1: PICKING.")
    end = sol.index("# GIVEN: a moment for the robot")
    want = _code_lines(sol[:start] + sol[end:])
    got = [line for line in _code_lines(_read(P11_SCAFFOLD))
           if line != "pass"]
    if got != want:
        for i, (a, b) in enumerate(zip(got, want)):
            if a != b:
                return 0, "code line %d: scaffold %r, solution %r" % (i, a, b)
        return 0, "scaffold has %d code lines, solution %d" % (
            len(got), len(want))
    return 1, ""


# --------------------------------------------------------------------------
# Every solution -- shape checks that need no per-project knowledge
# --------------------------------------------------------------------------

def _all_solutions():
    folder = os.path.dirname(solution("x"))
    return sorted(name for name in os.listdir(folder)
                  if name.startswith("sol") and name.endswith(".py"))


def test_every_solution_compiles():
    bad = []
    for name in _all_solutions():
        try:
            compile(open(solution(name)).read(), name, "exec")
        except SyntaxError as exc:
            bad.append("%s line %s: %s" % (name, exc.lineno, exc.msg))
    if bad:
        return 0, "; ".join(bad)
    return 1, ""


def test_no_solution_uses_floor_division():
    """House rule: int(a / b), never a // b."""
    bad = [name for name in _all_solutions()
           if "//" in open(solution(name)).read()]
    if bad:
        return 0, "floor division in %s" % ", ".join(bad)
    return 1, ""


def test_every_project_scaffold_compiles():
    folder = os.path.dirname(solution("x")).replace("solutions", "projects")
    bad = []
    for name in sorted(os.listdir(folder)):
        if not (name.startswith("p") and name.endswith(".py")):
            continue
        try:
            compile(open(os.path.join(folder, name)).read(), name, "exec")
        except SyntaxError as exc:
            bad.append("%s line %s: %s" % (name, exc.lineno, exc.msg))
    if bad:
        return 0, "; ".join(bad)
    return 1, ""


def test_every_scaffold_has_a_flex_line():
    folder = os.path.dirname(solution("x")).replace("solutions", "projects")
    missing = []
    for name in sorted(os.listdir(folder)):
        if not (name.startswith("p") and name.endswith(".py")):
            continue
        if "FLEX" not in open(os.path.join(folder, name)).read():
            missing.append(name)
    if missing:
        return 0, "no FLEX line in %s" % ", ".join(missing)
    return 1, ""


def coverage_report():
    """Run the generated approaches once more, purely to print coverage."""
    if True:
        return "  " + LINE_PARKED
    coverage = Coverage()
    for seed in range(40):
        stim = ApproachStimulus(seed)
        env = _run_approach(stim)
        coverage.sample(stim, env.monitor)
    return coverage.report(LINE_STATES)
