# tests/regression_mars_rover.py -- Physics Lab 05.06 rover program. V02
#
# Runs physics/marsRoverDrop.py, unmodified, inside the testbench.
# No robot: a scripted BMA400 plant stands in for the Qwiic accelerometer and
# the program's own sleep_ms() drives the simulated clock.
#
# Every test returns (status, message): 1 pass, 0 fail, 2 skip.
#
# Expectations are computed from the lab spec (m = 0.20 kg, g = 10.0 m/s^2,
# limit = 30.0 N / 15.0 G), never imported from the program under test (DECISIONS #22).

import ast
import os

from tb.env import Environment, REPO
from tb.plant import Plant, DEFAULT_DEFECTS

PHY_DIR = os.path.join(REPO, "physics")
DUT = os.path.join(PHY_DIR, "marsRoverDrop.py")
NHS_INIT_PY = os.path.join(REPO, "nhs_lib", "nhs_robotics", "__init__.py")

ROVER_MASS_KG = 0.20
G_EARTH = 10.0
LIMIT_N = 30.0


def _expected_force_n(peak_g):
    return ROVER_MASS_KG * peak_g * G_EARTH


class DropPlant(Plant):
    """Plant returning scripted (ax, ay, az) G-force tuples over time.

    segments is a list of (start_ms, end_ms, (ax, ay, az)). Outside all
    segments it returns resting 1 G along z. Tracks elapsed timestamps so
    fifo_frames_since() replays every segment overlapped since the last read.
    """

    def __init__(self, segments=(), defects=None):
        super().__init__(defects=defects)
        self.segments = list(segments)
        self._last_fifo_ms = 0

    def _at(self, t_ms):
        for start_ms, end_ms, vec in self.segments:
            if start_ms <= t_ms < end_ms:
                return vec
        return (0.0, 0.0, 1.0)

    def get_accelerations(self):
        return self._at(self.elapsed_ms)

    def fifo_frames_since(self):
        start = self._last_fifo_ms
        end = self.elapsed_ms
        self._last_fifo_ms = end
        frames = []
        for s_ms, e_ms, vec in self.segments:
            if e_ms > start and s_ms <= end:
                frames.append(vec)
        if not frames:
            frames.append(self._at(end))
        return frames


class TouchScript:
    """Timed touch-pad presses, each a (start_ms, end_ms) window."""

    def __init__(self, presses=None):
        self.presses = presses or {}

    def touch(self, name, env):
        now = env.clock.now_ms
        for start_ms, end_ms in self.presses.get(name, ()):
            if start_ms <= now < end_ms:
                return True
        return False


def _run(segments=(), presses=None, defects=None, watchdog_ms=10000):
    plant = DropPlant(segments=segments, defects=defects)
    env = Environment(plant=plant, stimulus=TouchScript(presses),
                      watchdog_ms=watchdog_ms, tick_ms=1)
    result = env.run(DUT)
    return env, result


def _led_colors(env, after_ms=0, before_ms=float("inf")):
    return [(t, args[1]) for t, kind, args in env.monitor.of("led")
            if after_ms <= t < before_ms]


def _exported_nhs_symbols():
    tree = ast.parse(open(NHS_INIT_PY).read(), NHS_INIT_PY)
    names = set()
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                names.add(alias.asname or alias.name)
    return names


def test_physics_folder_linked_and_exports_valid():
    old_tree = os.path.join(REPO, "init_bot", "phy_robot")
    if os.path.exists(old_tree):
        return 0, f"init_bot/phy_robot still exists: {old_tree}"

    link = os.path.join(REPO, "init_bot", "nhs_robot", "physics")
    if not os.path.islink(link):
        return 0, f"expected symlink at {link}"
    if os.path.realpath(link) != os.path.realpath(PHY_DIR):
        return 0, f"{link} resolves to {os.path.realpath(link)}, expected {os.path.realpath(PHY_DIR)}"

    exported = _exported_nhs_symbols()
    tree = ast.parse(open(DUT).read(), DUT)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "nhs_robotics":
            for alias in node.names:
                if alias.name not in exported:
                    return 0, f"{os.path.basename(DUT)} imports missing nhs_robotics.{alias.name}"
        elif isinstance(node, ast.Attribute) and node.attr == "get_accelerations":
            return 0, f"{os.path.basename(DUT)} must not call built-in get_accelerations"
    return 1, ""


def test_armed_waits_for_touchdown():
    # Hang still (1 G), free fall (0 G), slight release bump (3.0 G < 3.5 G), Cancel.
    segments = [
        (1000, 1400, (0.0, 0.0, 1.0)),
        (1400, 1900, (0.0, 0.0, 0.0)),
        (1900, 1950, (0.0, 0.0, 3.0)),
    ]
    env, res = _run(segments=segments, presses={"cancel": [(2100, 2200)]})
    if not res.ok or not res.finished:
        return 0, f"expected clean cancel exit, got {res}"

    lines = env.monitor.display_lines()
    if not lines or lines[0][0] != "SYSTEM READY":
        return 0, f"missing SYSTEM READY screen: {lines}"
    if not any(l[0] == "STATUS: ARMED" for l in lines):
        return 0, f"missing STATUS: ARMED screen: {lines}"
    if any(l[2].startswith("STATUS:") for l in lines):
        return 0, f"false-triggered during hang/free fall/bump: {lines}"

    colors = {c for _, c in _led_colors(env, after_ms=1000, before_ms=2100)}
    if (0, 0, 1) not in colors:
        return 0, f"expected blue armed LED, saw {sorted(colors)}"
    return 1, ""


def test_safe_landing():
    peak_g = 11.15
    expected_f = _expected_force_n(peak_g)
    segments = [(1200, 1250, (0.0, 0.0, peak_g))]
    env, res = _run(segments=segments, presses={"cancel": [(2200, 2300)]})
    if not res.ok or not res.finished:
        return 0, f"expected clean exit, got {res}"

    expected = (f"Peak: {expected_f:.1f} N", f"Limit: {LIMIT_N:.1f} N", "STATUS: SAFE")
    lines = env.monitor.display_lines()
    if expected not in lines:
        return 0, f"expected {expected} on OLED, got {lines}"
    if env.monitor.saw("display_gfx"):
        return 0, "skull graphics should not be drawn on SAFE"

    colors = {c for _, c in _led_colors(env, after_ms=1500, before_ms=2200)}
    if (0, 1, 0) not in colors:
        return 0, f"expected green LED on SAFE, saw {sorted(colors)}"
    if (1, 0, 0) in colors:
        return 0, f"unexpected red LED on SAFE: {sorted(colors)}"
    return 1, ""


def test_fail_landing_draws_skull():
    peak_g = 17.10
    expected_f = _expected_force_n(peak_g)
    segments = [(1200, 1250, (0.0, 0.0, peak_g))]
    env, res = _run(segments=segments, presses={"cancel": [(2200, 2300)]})
    if not res.ok or not res.finished:
        return 0, f"expected clean exit, got {res}"

    expected = (f"Peak: {expected_f:.1f} N", f"Limit: {LIMIT_N:.1f} N", "STATUS: FAIL")
    lines = env.monitor.display_lines()
    if expected not in lines:
        return 0, f"expected {expected} on OLED, got {lines}"
    if not env.monitor.saw("display_gfx"):
        return 0, "expected skull graphics on FAIL"

    colors = {c for _, c in _led_colors(env, after_ms=1500, before_ms=2200)}
    if (1, 0, 0) not in colors:
        return 0, f"expected red LED on FAIL, saw {sorted(colors)}"
    if (0, 1, 0) in colors:
        return 0, f"unexpected green LED on FAIL: {sorted(colors)}"
    return 1, ""


def test_trigger_peak_is_not_dropped():
    peak_g = 14.0
    expected_f = _expected_force_n(peak_g)

    class OneReadSpikePlant(Plant):
        def __init__(self):
            super().__init__()
            self._spiked = False

        def get_accelerations(self):
            if self.elapsed_ms >= 1200 and not self._spiked:
                self._spiked = True
                return (0.0, 0.0, peak_g)
            return (0.0, 0.0, 1.0)

    env = Environment(plant=OneReadSpikePlant(),
                      stimulus=TouchScript({"cancel": [(2200, 2300)]}),
                      watchdog_ms=10000, tick_ms=1)
    res = env.run(DUT)
    if not res.ok or not res.finished:
        return 0, f"expected clean exit, got {res}"

    expected = (f"Peak: {expected_f:.1f} N", f"Limit: {LIMIT_N:.1f} N", "STATUS: SAFE")
    lines = env.monitor.display_lines()
    if expected not in lines:
        return 0, f"trigger peak was lost; expected {expected}, got {lines}"
    return 1, ""


def test_later_peak_in_window_is_captured():
    segments = [
        (1200, 1210, (0.0, 0.0, 4.2)),
        (1260, 1270, (0.0, 0.0, 13.5)),
    ]
    env, res = _run(segments=segments, presses={"cancel": [(2200, 2300)]})
    if not res.ok or not res.finished:
        return 0, f"expected clean exit, got {res}"

    expected = (f"Peak: {_expected_force_n(13.5):.1f} N", f"Limit: {LIMIT_N:.1f} N", "STATUS: SAFE")
    lines = env.monitor.display_lines()
    if expected not in lines:
        return 0, f"later peak not captured; expected {expected}, got {lines}"
    return 1, ""


def test_no_oled_write_during_capture():
    segments = [(1200, 1210, (0.0, 0.0, 10.0))]
    env, res = _run(segments=segments, presses={"cancel": [(2200, 2300)]})
    if not res.ok or not res.finished:
        return 0, f"expected clean exit, got {res}"

    purples = [t for t, c in _led_colors(env) if c == (1, 0, 1)]
    if not purples:
        return 0, "expected purple LED during impact capture"
    start_t = purples[0]
    during = [(t, args) for t, kind, args in env.monitor.of("display")
              if start_t <= t < start_t + 300]
    if during:
        return 0, f"OLED written during FIFO capture window: {during}"
    return 1, ""


def test_boundary_matches_displayed_numbers():
    # 14.98 G -> 29.96 N -> displays "Peak: 30.0 N" against "Limit: 30.0 N" -> FAIL.
    peak_g = 14.98
    segments = [(1200, 1220, (0.0, 0.0, peak_g))]
    env, res = _run(segments=segments, presses={"cancel": [(2200, 2300)]})
    if not res.ok or not res.finished:
        return 0, f"expected clean exit, got {res}"

    expected = ("Peak: 30.0 N", "Limit: 30.0 N", "STATUS: FAIL")
    lines = env.monitor.display_lines()
    if expected not in lines:
        return 0, f"expected rounded boundary FAIL {expected}, got {lines}"
    return 1, ""


def test_ok_resets_for_second_drop():
    segments = [
        (1200, 1220, (0.0, 0.0, 17.1)),   # Drop 1: FAIL (34.2 N)
        (2600, 2620, (0.0, 0.0, 11.2)),   # Drop 2: SAFE (22.4 N)
    ]
    presses = {
        "ok": [(2100, 2160)],
        "cancel": [(3600, 3700)],
    }
    env, res = _run(segments=segments, presses=presses)
    if not res.ok or not res.finished:
        return 0, f"expected clean exit, got {res}"

    lines = env.monitor.display_lines()
    fail_line = ("Peak: 34.2 N", "Limit: 30.0 N", "STATUS: FAIL")
    safe_line = ("Peak: 22.4 N", "Limit: 30.0 N", "STATUS: SAFE")
    if fail_line not in lines or safe_line not in lines:
        return 0, f"expected both drop results, got {lines}"
    if not any(l[0] == "REBOOTING..." for l in lines):
        return 0, f"missing REBOOTING... screen on OK reset: {lines}"
    if lines.index(fail_line) >= lines.index(safe_line):
        return 0, f"drop order wrong: {lines}"

    second_colors = {c for _, c in _led_colors(env, after_ms=2900, before_ms=3600)}
    if (0, 1, 0) not in second_colors:
        return 0, f"expected green LED after second drop, saw {sorted(second_colors)}"
    return 1, ""


def test_works_without_oled():
    defects = dict(DEFAULT_DEFECTS)
    defects["oled_present"] = False
    segments = [(1200, 1220, (0.0, 0.0, 11.2))]
    presses = {
        "ok": [(2100, 2160)],
        "cancel": [(2600, 2700)],
    }
    env, res = _run(segments=segments, presses=presses, defects=defects)
    if not res.ok or not res.finished:
        return 0, f"expected clean exit without OLED, got {res}"

    colors = {c for _, c in _led_colors(env, after_ms=1500, before_ms=2100)}
    if (0, 1, 0) not in colors:
        return 0, f"expected green LED without OLED, saw {sorted(colors)}"
    return 1, ""


def test_free_fall_height_estimated():
    # 80 samples at 800 Hz = 100 ms free fall -> h = 0.5 * 10 * 0.1^2 = 5.0 cm.
    class FreeFallPlant(Plant):
        def __init__(self):
            super().__init__()
            self._sent = False

        def get_accelerations(self):
            if self.elapsed_ms >= 1200:
                return (0.0, 0.0, 12.0)
            return (0.0, 0.0, 1.0)

        def fifo_frames_since(self):
            if self._sent:
                return [(0.0, 0.0, 1.0)]
            self._sent = True
            return (
                [(0.0, 0.0, 1.0)] * 10
                + [(0.0, 0.0, 0.0)] * 80
                + [(0.0, 0.0, 6.0), (0.0, 0.0, 12.0), (0.0, 0.0, 6.0)]
                + [(0.0, 0.0, 1.0)] * 10
            )

    env = Environment(
        plant=FreeFallPlant(),
        stimulus=TouchScript({"cancel": [(2200, 2300)]}),
        watchdog_ms=10000,
        tick_ms=1,
    )
    res = env.run(DUT)
    if not res.ok or not res.finished:
        return 0, f"expected clean exit, got {res}"

    expected = ("Peak: 24.0 N", "0.050m <30N", "STATUS: SAFE")
    lines = env.monitor.display_lines()
    if expected not in lines:
        return 0, f"expected free-fall OLED {expected}, got {lines}"
    return 1, ""


def test_missing_bma400_shows_error_and_exits():
    defects = dict(DEFAULT_DEFECTS)
    defects["bma400_present"] = False
    env, res = _run(segments=[(1200, 1220, (0.0, 0.0, 12.0))], defects=defects)
    if not res.ok or not res.finished:
        return 0, f"expected clean error exit without BMA400, got {res}"

    lines = env.monitor.display_lines()
    if not any(l[0] == "NO BMA400" for l in lines):
        return 0, f"expected NO BMA400 screen, got {lines}"

    colors = {c for _, c in _led_colors(env)}
    if (1, 0, 0) not in colors:
        return 0, f"expected red error LED without BMA400, saw {sorted(colors)}"
    return 1, ""


TESTS = [
    ("MarsRover: physics/ linked into nhs_robot with valid exports",
     test_physics_folder_linked_and_exports_valid),
    ("MarsRover: armed waits for touchdown",
     test_armed_waits_for_touchdown),
    ("MarsRover: safe landing shows peak, limit, green LED",
     test_safe_landing),
    ("MarsRover: fail landing draws skull and red LED",
     test_fail_landing_draws_skull),
    ("MarsRover: trigger peak is not dropped",
     test_trigger_peak_is_not_dropped),
    ("MarsRover: later peak in FIFO window is captured",
     test_later_peak_in_window_is_captured),
    ("MarsRover: no OLED write during capture window",
     test_no_oled_write_during_capture),
    ("MarsRover: boundary matches displayed numbers",
     test_boundary_matches_displayed_numbers),
    ("MarsRover: OK resets for a second drop",
     test_ok_resets_for_second_drop),
    ("MarsRover: works without OLED",
     test_works_without_oled),
    ("MarsRover: estimates drop height from free-fall frames",
     test_free_fall_height_estimated),
    ("MarsRover: missing BMA400 shows error and exits",
     test_missing_bma400_shows_error_and_exits),
]
