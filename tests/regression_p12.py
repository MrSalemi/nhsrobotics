# tests/regression_p12.py -- Project 12: Follow the Leader. V01
#
# Runs solutions/sol12_follow_the_leader.py, projects/p12_follow_the_leader.py,
# and solutions/leader_p12_colors.py unmodified inside the testbench.
#
# Every test returns (status, message): 1 pass, 0 fail, 2 skip.

import os

from tb.env import Environment, REPO, solution, project
from tb.peer import mac_of, _raw

SOL12 = solution("sol12_follow_the_leader.py")
SCAFF12 = project("p12_follow_the_leader.py")
LEADER12 = solution("leader_p12_colors.py")

BROADCAST = b"\xff" * 6

ALL_COLORS = (
    ("RED", (1, 0, 0)),
    ("GREEN", (0, 1, 0)),
    ("BLUE", (0, 0, 1)),
    ("YELLOW", (1, 1, 0)),
    ("CYAN", (0, 1, 1)),
    ("MAGENTA", (1, 0, 1)),
)
COLOR_MAP = dict(ALL_COLORS)


class BroadcastAir:
    """Fake ESPNow link delivering scripted broadcasts and recording sends."""

    def __init__(self, dut_bot=3, events=()):
        """events: list of (at_ms, sender_bot, text)."""
        self.dut_nvs = {"bot": dut_bot}
        self.events = sorted(events)
        self._cursor = 0
        self.sent = []      # (now_ms, mac, text)

    def add_peer(self, mac):
        pass

    def config(self, **settings):
        pass

    def active(self, on):
        pass

    def send(self, mac, message, sync):
        from tb import wiring
        now = wiring.active().clock.now_ms
        self.sent.append((now, mac, message.decode()))
        return None if mac == BROADCAST else True

    def recv(self, timeout_ms):
        from tb import wiring
        now = wiring.active().clock.now_ms
        if self._cursor < len(self.events):
            at_ms, sender, text = self.events[self._cursor]
            if now >= at_ms:
                self._cursor += 1
                packet = ("%d|%s" % (sender, text)).encode()
                return _raw(mac_of(sender)), packet
        return None, None


def _ups_then_ok(start_ms, count, step_ms=100):
    presses = []
    now = start_ms
    for _ in range(count):
        presses.append((now, now + 40, "up"))
        now += step_ms
    presses.append((now, now + 40, "ok"))
    return presses


class ChooseAndCancel:
    """Choose a leader with Up presses + OK, then hold Cancel."""

    def __init__(self, ups, cancel_ms, start_ms=100):
        self.script = _ups_then_ok(start_ms, ups)
        self.cancel_ms = cancel_ms

    def touch(self, name, env):
        now = env.clock.now_ms
        for start, end, pad in self.script:
            if start <= now < end:
                return name == pad
        return name == "cancel" and now >= self.cancel_ms


def _led_colors(env, after_ms=0):
    return [(t, args[1]) for t, kind, args in env.monitor.of("led")
            if args[0] == "left" and t >= after_ms]


def _screens(env):
    return env.monitor.display_lines()


def test_p12_follows_all_six_colors():
    """Follower locks onto Bot 7 (default 1 -> +5 skips self Bot 3 -> 7),
    displays each color, and sets matching RGB LEDs without clearing."""
    events = [(2000 + i * 1000, 7, name) for i, (name, _) in enumerate(ALL_COLORS)]
    # DUT is Bot 3; choosing starts at 1: Up -> 2, Up -> 4, Up -> 5, Up -> 6, Up -> 7 (5 presses)
    env = Environment(stimulus=ChooseAndCancel(5, cancel_ms=9000),
                      peer=BroadcastAir(dut_bot=3, events=events),
                      watchdog_ms=15000)
    res = env.run(SOL12)
    if not res.ok or not res.finished:
        return 0, "expected clean exit, got %r" % (res,)

    screens = _screens(env)
    for name, rgb in ALL_COLORS:
        if ("Bot 7", name, "") not in screens:
            return 0, "missing OLED screen for %s; saw %s" % (name, screens)
    got_rgb = [c for _, c in _led_colors(env, after_ms=1500)]
    want_rgb = [rgb for _, rgb in ALL_COLORS]
    # Ignore the final (0, 0, 0) from finally:
    got_active = [c for c in got_rgb if c != (0, 0, 0)]
    if got_active != want_rgb:
        return 0, "expected LED sequence %s, got %s" % (want_rgb, got_active)
    if any(c == (0, 0, 0) for c in got_rgb[:-1]):
        return 0, "LED turned off between colors: %s" % (got_rgb,)
    return 1, ""


def test_p12_ignores_second_leader():
    """Two leaders (Bot 7 and Bot 2) broadcast interleaved colors; follower
    locked on Bot 7 ignores every Bot 2 broadcast."""
    events = [
        (2000, 2, "CYAN"),
        (2500, 7, "RED"),
        (3000, 2, "MAGENTA"),
        (3500, 7, "YELLOW"),
        (4000, 2, "BLUE"),
        (4500, 7, "GREEN"),
    ]
    env = Environment(stimulus=ChooseAndCancel(5, cancel_ms=6000),
                      peer=BroadcastAir(dut_bot=3, events=events),
                      watchdog_ms=15000)
    res = env.run(SOL12)
    if not res.ok or not res.finished:
        return 0, "expected clean exit, got %r" % (res,)

    screens = _screens(env)
    if any(s[0] == "Bot 2" for s in screens):
        return 0, "follower displayed ignored Bot 2 screen: %s" % (screens,)
    got_active = [c for _, c in _led_colors(env, after_ms=1500) if c != (0, 0, 0)]
    want_active = [(1, 0, 0), (1, 1, 0), (0, 1, 0)]
    if got_active != want_active:
        return 0, "expected only Bot 7 LEDs %s, got %s" % (want_active, got_active)
    return 1, ""


def test_p12_flex_moves_out_and_back():
    """RED (+5/-5), YELLOW (-5/+5), GREEN (+45/-45), BLUE (-45/+45);
    CYAN and MAGENTA do not move."""
    events = [(2000 + i * 1000, 7, name) for i, (name, _) in enumerate(ALL_COLORS)]
    env = Environment(stimulus=ChooseAndCancel(5, cancel_ms=9000),
                      peer=BroadcastAir(dut_bot=3, events=events),
                      watchdog_ms=15000)
    res = env.run(SOL12)
    if not res.ok or not res.finished:
        return 0, "expected clean exit, got %r" % (res,)

    motion = [(kind, args[0]) for _, kind, args in env.monitor.transactions
              if kind in ("move", "rotate")]
    want = [
        ("move", 5), ("move", -5),          # RED
        ("rotate", 45), ("rotate", -45),    # GREEN
        ("rotate", -45), ("rotate", 45),    # BLUE
        ("move", -5), ("move", 5),          # YELLOW
    ]
    if motion != want:
        return 0, "expected FLEX moves %s, got %s" % (want, motion)
    return 1, ""


def _read(path):
    with open(path) as handle:
        return handle.read()


def _code_lines(text):
    return [line.strip() for line in text.split("\n")
            if line.strip() and not line.strip().startswith("#")]


def test_p12_scaffold_runs_and_marks_work():
    """Bare scaffold chooses leader, survives incoming broadcasts, exits on
    Cancel, marks WORK 1/2/3 in one block, and matches sol12 minus that block."""
    events = [(2000, 7, "RED"), (2500, 2, "CYAN")]
    env = Environment(stimulus=ChooseAndCancel(5, cancel_ms=3500),
                      peer=BroadcastAir(dut_bot=3, events=events),
                      watchdog_ms=10000)
    res = env.run(SCAFF12)
    if not res.ok or not res.finished:
        return 0, "scaffold failed to run cleanly: %r" % (res,)
    if ("Stopped.", "", "") not in _screens(env):
        return 0, "missing Stopped. screen: %s" % (_screens(env),)

    lines = _read(SCAFF12).split("\n")
    start = [i for i, line in enumerate(lines) if "===== YOUR CODE =====" in line]
    if len(start) != 1:
        return 0, "expected one YOUR CODE block, found %d" % len(start)
    end = start[0]
    while lines[end].strip().startswith("#"):
        end += 1
    for i, line in enumerate(lines):
        if "WORK" in line and not start[0] <= i < end:
            return 0, "line %d names WORK outside block: %r" % (i + 1, line.strip())
    block = "\n".join(lines[start[0]:end])
    for label in ("WORK 1", "WORK 2", "WORK 3"):
        if block.count(label) != 1:
            return 0, "%s appears %d times in block" % (label, block.count(label))

    sol = _read(SOL12)
    sol = sol[sol.index('"""', 3) + 3:]
    s0 = sol.index("# WORK 1: hear broadcasts")
    s1 = sol.index("# GIVEN: a moment for the robot")
    want = _code_lines(sol[:s0] + sol[s1:])
    got = [line for line in _code_lines(_read(SCAFF12)) if line != "pass"]
    if got != want:
        for i, (a, b) in enumerate(zip(got, want)):
            if a != b:
                return 0, "line %d differs: scaffold %r, solution %r" % (i, a, b)
        return 0, "scaffold %d code lines, solution %d" % (len(got), len(want))
    return 1, ""


def test_p12_leader_broadcasts_all_colors_no_repeats():
    """Leader broadcasts every 4 s, never repeats twice in a row, lights its
    own LEDs to match, shows LEADER: Bot 3, and stops on Cancel."""
    air = BroadcastAir(dut_bot=3)

    class CancelAt:
        def touch(self, name, env):
            return name == "cancel" and env.clock.now_ms >= 21000

    env = Environment(stimulus=CancelAt(), peer=air, watchdog_ms=25000)
    res = env.run(LEADER12)
    if not res.ok or not res.finished:
        return 0, "leader failed: %r" % (res,)

    if len(air.sent) < 5:
        return 0, "expected >= 5 broadcasts in 21 s, got %d" % len(air.sent)

    prev_color = None
    prev_ms = None
    for now_ms, mac, packet in air.sent:
        if mac != BROADCAST:
            return 0, "leader sent non-broadcast mac: %r" % (mac,)
        sender, color = packet.split("|", 1)
        if sender != "3" or color not in COLOR_MAP:
            return 0, "bad packet %r" % (packet,)
        if color == prev_color:
            return 0, "leader repeated color %s back-to-back" % (color,)
        if prev_ms is not None and now_ms - prev_ms < 4000:
            return 0, "broadcast interval too short: %d ms" % (now_ms - prev_ms)
        prev_color = color
        prev_ms = now_ms

    screens = _screens(env)
    if not any(s[0] == "LEADER: Bot 3" for s in screens):
        return 0, "missing LEADER: Bot 3 screen: %s" % (screens,)

    got_active = [c for _, c in _led_colors(env) if c != (0, 0, 0)]
    want_active = [COLOR_MAP[p.split("|", 1)[1]] for _, _, p in air.sent]
    if got_active != want_active:
        return 0, "leader LEDs %s != broadcasts %s" % (got_active, want_active)
    return 1, ""


TESTS = [
    ("P12: follower displays and holds all six colors",
     test_p12_follows_all_six_colors),
    ("P12: follower ignores second leader",
     test_p12_ignores_second_leader),
    ("P12: FLEX moves out and back on 4 colors",
     test_p12_flex_moves_out_and_back),
    ("P12: scaffold runs and matches solution",
     test_p12_scaffold_runs_and_marks_work),
    ("P12: leader broadcasts without repeats every 4 s",
     test_p12_leader_broadcasts_all_colors_no_repeats),
]
