"""Tests for nhs_lib that need no hardware. V08

Same (status, message) contract as the other regression_*.py modules, so
RegressionRunner reports them the same way:

    1 = pass, 0 = fail, 2 = skip

These run in two places. On the robot they are picked up by run_regression.py
along with everything else. On a laptop they are run by run_host_regression.py,
which is the point: a change to nhs_lib gets checked before anything is flashed.

Off the robot, the MicroPython-only modules do not exist, so they are stubbed
below. On the robot the real ones are already imported and nothing is faked.
"""

import sys


def _stub_micropython_modules():
    """Only does anything on a desktop. Returns True if stubs were installed."""
    try:
        import machine          # noqa: F401
        return False            # we are on the robot
    except ImportError:
        pass

    # Imported HERE and not at the top of the file. MicroPython has no
    # `types` module, so a top-level import kills this file on the robot --
    # where the line below is never reached anyway, because the robot took
    # the early return above.
    import types

    class _Stub(types.ModuleType):
        def __getattr__(self, name):
            return type(name, (), {"__init__": lambda self, *a, **k: None})

    for name in ("machine", "ubinascii", "ssd1306", "qwiic_buzzer",
                 "qwiic_huskylens", "qwiic_i2c", "qwiic_i2c.micropython_i2c",
                 "controller"):
        sys.modules.setdefault(name, _Stub(name))
    return True


ON_HOST = _stub_micropython_modules()

from nhs_robotics.superbot import SuperBot          # noqa: E402
from nhs_robotics.gamepad import RobotGamepad       # noqa: E402
from nhs_robotics.peripherals import Button         # noqa: E402


# --- fakes -----------------------------------------------------------------

class FakeLed:
    def __init__(self):
        self.calls = []

    def set_color(self, r, g, b):
        self.calls.append((r, g, b))


class FakeAlvik:
    """Just enough Alvik for the parts of SuperBot that touch no I2C."""

    def __init__(self):
        self.left_led = FakeLed()
        self.right_led = FakeLed()
        self.touch = dict.fromkeys(
            ("up", "down", "left", "right", "ok", "cancel", "center"), False)

    def __getattr__(self, name):
        if name.startswith("get_touch_"):
            pad = name[len("get_touch_"):]
            return lambda: self.touch[pad]
        raise AttributeError(name)


class FakeController:
    def __init__(self):
        self.left_x = self.left_y = self.right_x = self.right_y = 0.0
        self.buttons = dict.fromkeys(RobotGamepad.BUTTON_NAMES, False)


# CPython can skip a constructor with cls.__new__(cls). MicroPython cannot
# -- user classes have no __new__ there -- so the portable way to get an
# object without running its hardware constructor is a subclass whose
# __init__ does nothing. These tests run on the laptop AND on the robot,
# so they have to use the one that works in both.
class _BareSuperBot(SuperBot):
    def __init__(self):
        pass


class _BareGamepad(RobotGamepad):
    def __init__(self):
        pass


def _bare_superbot(alvik):
    """A SuperBot without its hardware constructor. The touch pads are
    wired by the real SuperBot._wire_touch(), so these tests exercise
    the library's own wiring rather than a copy of it."""
    sb = _BareSuperBot()
    sb.alvik = alvik
    sb._wire_touch()
    return sb


def _bare_gamepad():
    """A RobotGamepad without its WiFi constructor."""
    gp = _BareGamepad()
    gp.controller = FakeController()
    gp._edges = {n: Button(gp._make_getter(n))
                 for n in RobotGamepad.BUTTON_NAMES}
    return gp


def test_missing_huskylens_is_not_an_error():
    """A robot with no HuskyLens is the normal case in this class.

    RobotVision used to end its search with log_error("No HuskyLens"), so
    every boot of every robot printed ERROR. A suite -- or a robot -- that
    reports a fault when nothing is wrong teaches everybody to skim past
    the word, and then a real one goes unread.

    The class under test is patched rather than the hardware poked, so
    this runs the same on a laptop and on a robot, and touches no I2C.
    """
    from nhs_robotics import vision

    class _NeverFinds:
        def __init__(self, **kwargs):
            pass

        def begin(self):
            return False

    class _RecordingUI:
        def __init__(self):
            self.infos = []
            self.errors = []

        def log_info(self, *args, sep=' '):
            self.infos.append(sep.join(str(a) for a in args))

        def log_error(self, *args, sep=' '):
            self.errors.append(sep.join(str(a) for a in args))

    real = vision.QwiicHuskylens
    ui = _RecordingUI()
    try:
        vision.QwiicHuskylens = _NeverFinds
        eyes = vision.RobotVision(qwiic_driver=object(), ui=ui, nav=None)
    finally:
        vision.QwiicHuskylens = real

    if ui.errors:
        return 0, "logged an error for absent hardware: %s" % ui.errors
    if eyes.husky is not None:
        return 0, "kept a HuskyLens handle that never answered"
    if not any("HuskyLens" in line for line in ui.infos):
        return 0, "said nothing at all about the missing HuskyLens"
    return 1, ""


# --- tests -----------------------------------------------------------------

def test_light_both_leds():
    """One call sets both lights to the same color."""
    alvik = FakeAlvik()
    sb = _bare_superbot(alvik)

    sb.light_both_leds(0, 1, 0)
    if alvik.left_led.calls != [(0, 1, 0)]:
        return 0, "left LED got %s" % alvik.left_led.calls
    if alvik.right_led.calls != [(0, 1, 0)]:
        return 0, "right LED got %s" % alvik.right_led.calls

    sb.light_both_leds(0, 0, 0)
    if alvik.left_led.calls[-1] != (0, 0, 0):
        return 0, "left LED did not turn off"
    if alvik.right_led.calls[-1] != (0, 0, 0):
        return 0, "right LED did not turn off"
    return 1, ""


def test_stick_deadzone():
    """A resting stick reads exactly 0.0; a real push passes through."""
    gp = _bare_gamepad()
    c = gp.controller

    for noise in (0.0, 0.01, -0.01, 0.049, -0.049):
        c.left_x = c.left_y = c.right_x = c.right_y = noise
        for axis, value in (("left_y", gp.left_y), ("right_y", gp.right_y),
                            ("left_x", gp.left_x), ("right_x", gp.right_x)):
            if value != 0.0:
                return 0, "%s reported %s for noise %s" % (axis, value, noise)

    for real in (0.06, -0.06, 0.5, -0.5, 1.0, -1.0):
        c.left_y = real
        if gp.left_y != real:
            return 0, "left_y changed %s into %s" % (real, gp.left_y)
    return 1, ""


def test_gamepad_held_and_pressed():
    """held() is true while down; pressed() fires once per press."""
    gp = _bare_gamepad()
    c = gp.controller

    if gp.held('cross') or gp.pressed('cross'):
        return 0, "a button nobody touched reported down"

    c.buttons['cross'] = True
    edges = [gp.pressed('cross') for _ in range(3)]
    if edges != [True, False, False]:
        return 0, "holding cross gave pressed() %s" % edges
    if not all(gp.held('cross') for _ in range(3)):
        return 0, "held() went false while cross was still down"

    c.buttons['cross'] = False
    gp.pressed('cross')
    c.buttons['cross'] = True
    if not gp.pressed('cross'):
        return 0, "a second press did not fire"
    return 1, ""


def test_touch_held_and_pressed():
    """Same two methods behave the same on the robot's own pads."""
    alvik = FakeAlvik()
    sb = _bare_superbot(alvik)

    if sb.held('cancel'):
        return 0, "cancel reported held before it was touched"

    alvik.touch['cancel'] = True
    if not sb.held('cancel'):
        return 0, "cancel did not report held"
    edges = [sb.pressed('cancel') for _ in range(3)]
    if edges != [True, False, False]:
        return 0, "holding cancel gave pressed() %s" % edges
    return 1, ""


def test_unknown_button_name_raises():
    """A typo fails loudly instead of quietly reporting False."""
    gp = _bare_gamepad()
    sb = _bare_superbot(FakeAlvik())

    for call, bad in ((gp.held, 'crss'), (gp.pressed, 'crss'),
                      (sb.held, 'okk'), (sb.pressed, 'okk')):
        try:
            call(bad)
        except ValueError as e:
            if bad not in str(e):
                return 0, "error did not name the bad button: %s" % e
        else:
            return 0, "%s accepted '%s'" % (call.__name__, bad)
    return 1, ""


def test_closest_valid():
    """Junk readings, silent sensors and empty tuples all behave."""
    from nhs_robotics.superbot import SuperBot, NO_READING_CM

    cases = (
        ((10, 20, -1, 5, 0), 5, "picks the smallest usable reading"),
        ((-1, 0, -5, 0, 0), NO_READING_CM, "no usable reading"),
        ((None, None, 30, None, None), 30, "ignores sensors that never reported"),
        ((None, None, None, None, None), NO_READING_CM, "every sensor silent"),
        ((None, 0, -2, 12, None), 12, "None and junk mixed together"),
        ((7,), 7, "a shorter tuple"),
        ((), NO_READING_CM, "an empty tuple"),
    )

    for readings, expected, why in cases:
        result = SuperBot.closest_valid(readings)
        if result != expected:
            return 0, "%s: expected %s from %s, got %s" % (
                why, expected, readings, result)
    return 1, ""


def test_center_pad():
    """The pad between the four arrows answers to 'center'.

    P10 starts its ping-pong run on it, so it has to behave like the
    other six: held while touched, pressed once per touch, and no other
    pad wakes it.
    """
    alvik = FakeAlvik()
    sb = _bare_superbot(alvik)

    alvik.touch['ok'] = True
    if sb.held('center'):
        return 0, "touching ok made center report held"
    alvik.touch['ok'] = False

    alvik.touch['center'] = True
    if not sb.held('center'):
        return 0, "center did not report held"
    edges = [sb.pressed('center') for _ in range(3)]
    if edges != [True, False, False]:
        return 0, "holding center gave pressed() %s" % edges
    if sb.held('ok'):
        return 0, "touching center made ok report held"
    return 1, ""


def test_line_threshold():
    """sb.LINE_THRESHOLD splits white from black on the measured numbers.

    DECISIONS #21: white reads about 50, a sensor on the line 300-650.
    The threshold has to sit clear of both, or a project comparing
    against it sees black on white paper or misses the line.
    """
    white_max = 50 * 2      # twice the white reading: scuffs and glare
    black_min = 300
    t = SuperBot.LINE_THRESHOLD
    if not white_max < t < black_min:
        return 0, "LINE_THRESHOLD %s is not between %s and %s" % (
            t, white_max, black_min)
    sb = _bare_superbot(FakeAlvik())
    if sb.LINE_THRESHOLD != t:
        return 0, "sb.LINE_THRESHOLD is not the class value"
    return 1, ""


def test_follow_line_no_kick_after_reset():
    """The first steering step after reset_line() is proportional only.

    reset() zeroes the last error. Compared against zero, a robot that
    starts beside the line reads its whole offset as a jump in one 20 ms
    tick, and the derivative term slams one wheel backwards. In the P10
    sim that spun the robot in place on the line instead of following.
    """
    from nhs_robotics import line_follower

    class _Clock:
        def __init__(self):
            self.now = 0

        def ticks_ms(self):
            return self.now

        def ticks_diff(self, later, earlier):
            return later - earlier

    class _Sensors:
        reading = (500, 200, 50)        # line under the left sensor

        def get_line_sensors(self):
            return self.reading

    real_time = line_follower.time
    clock = _Clock()
    line_follower.time = clock
    try:
        lf = line_follower.LineFollower(_Sensors())
        l, c, r = _Sensors.reading
        error = (r - l) / (l + c + r)
        for label in ("first call", "after reset"):
            clock.now += 20
            if label == "after reset":
                lf.reset()
            clock.now += 20
            left, right = lf.follow(30)
            proportional = abs(lf.KP * error)
            if abs(left - 30) > proportional + 1e-6:
                return 0, "%s: steered %.1f, P alone is %.1f" % (
                    label, abs(left - 30), proportional)
            # Moving the robot is still allowed to use the derivative.
            clock.now += 20
            lf.follow(30)
    finally:
        line_follower.time = real_time
    return 1, ""


# Where SuperBot finds the roster. A test swaps a fake in under this name.
ROSTER_MODULE = "nhs_robotics.roster"

MAC_A = "e4:b0:63:ae:5c:bc"
MAC_B = "dc:da:0c:21:7f:d8"


def test_lookup_bot_number():
    """The roster's number for a MAC, None for a MAC it does not have."""
    roster = {7: MAC_A, 12: MAC_B}
    if SuperBot.lookup_bot_number(MAC_B, roster) != 12:
        return 0, "did not find bot 12"
    if SuperBot.lookup_bot_number(MAC_A.upper(), roster) != 7:
        return 0, "upper-case MAC did not match"
    if SuperBot.lookup_bot_number("00:00:00:00:00:00", roster) is not None:
        return 0, "an unknown MAC got a number"
    if SuperBot.lookup_bot_number(MAC_A, {}) is not None:
        return 0, "an empty roster gave a number"
    return 1, ""


class _FakeRosterModule:
    ROSTER = {7: MAC_A, 12: MAC_B}


def test_get_bot_number_reads_once():
    """get_bot_number() looks the robot up once, then remembers.

    Uses the real _load_roster(), with a fake roster module in place of
    the file, and a fake MAC in place of the radio.
    """
    reads = []

    def fake_mac():
        reads.append(1)
        return MAC_B

    saved = sys.modules.get(ROSTER_MODULE)
    sys.modules[ROSTER_MODULE] = _FakeRosterModule
    try:
        sb = _bare_superbot(FakeAlvik())
        sb._read_mac = fake_mac
        answers = [sb.get_bot_number() for _ in range(3)]
    finally:
        if saved is None:
            del sys.modules[ROSTER_MODULE]
        else:
            sys.modules[ROSTER_MODULE] = saved
    if answers != [12, 12, 12]:
        return 0, "get_bot_number() gave %s" % answers
    if len(reads) != 1:
        return 0, "read the MAC %d times, not once" % len(reads)
    return 1, ""


def test_get_bot_number_unknown_robot():
    """A robot missing from the roster gets None, and a warning every time.

    The warning sends the student to Mr. Salemi, so it must not go quiet
    after the first call.
    """
    warnings = []
    sb = _bare_superbot(FakeAlvik())
    sb._read_mac = lambda: "00:00:00:00:00:00"
    sb._load_roster = lambda: {7: MAC_A}
    sb._warn = warnings.append
    if any(sb.get_bot_number() is not None for _ in range(3)):
        return 0, "an unknown robot got a number"
    if len(warnings) != 3:
        return 0, "%d warnings for three calls, not three" % len(warnings)
    if "00:00:00:00:00:00" not in warnings[0]:
        return 0, "the warning does not name the MAC: %s" % warnings[0]
    if "Mr. Salemi" not in warnings[0]:
        return 0, "the warning does not say who registers it: %s" % warnings[0]
    return 1, ""


def test_known_robot_gets_no_warning():
    """A robot in the roster is not warned about."""
    warnings = []
    sb = _bare_superbot(FakeAlvik())
    sb._read_mac = lambda: MAC_A
    sb._load_roster = lambda: {7: MAC_A}
    sb._warn = warnings.append
    if sb.get_bot_number() != 7:
        return 0, "bot 7 was not found"
    if warnings:
        return 0, "a robot in the roster got a warning: %s" % warnings[0]
    return 1, ""


def test_missing_roster_is_empty():
    """No roster.py on the robot means an empty roster, not a crash."""
    if not ON_HOST:
        return 2, "needs the laptop: the robot has a real roster.py"
    saved = sys.modules.get(ROSTER_MODULE)
    sys.modules[ROSTER_MODULE] = None        # makes the import fail
    try:
        roster = SuperBot._load_roster()
    except ImportError:
        return 0, "a missing roster.py raised ImportError"
    finally:
        if saved is None:
            del sys.modules[ROSTER_MODULE]
        else:
            sys.modules[ROSTER_MODULE] = saved
    if roster != {}:
        return 0, "a missing roster.py gave %r" % roster
    return 1, ""


def test_read_mac_matches_register_bot():
    """The MAC is written the way register_bot.sh writes it."""
    if not ON_HOST:
        return 2, "needs the laptop: fakes the radio"

    class _WLAN:
        def __init__(self, interface):
            pass

        def config(self, key):
            # 0x0c has a leading zero, which "%x" would drop.
            return bytes([0xdc, 0xda, 0x0c, 0x21, 0x7f, 0xd8])

    class _Network:
        STA_IF = 0
        WLAN = _WLAN

    saved = sys.modules.get("network")
    sys.modules["network"] = _Network
    try:
        mac = SuperBot._read_mac()
    finally:
        if saved is None:
            del sys.modules["network"]
        else:
            sys.modules["network"] = saved
    if mac != MAC_B:
        return 0, "_read_mac() gave %r, not %r" % (mac, MAC_B)
    return 1, ""


def test_the_real_roster_is_well_formed():
    """nhs_robotics/roster.py: whole-number keys, one MAC each, no repeats."""
    try:
        from nhs_robotics.roster import ROSTER
    except ImportError:
        return 0, "nhs_robotics/roster.py is missing"
    hexdigits = "0123456789abcdef"
    for number, mac in ROSTER.items():
        if not isinstance(number, int) or number < 0:
            return 0, "bot number %r is not a whole number" % (number,)
        parts = mac.split(":")
        if len(parts) != 6 or any(
                len(p) != 2 or any(c not in hexdigits for c in p)
                for p in parts):
            return 0, "bot %s has a bad MAC: %r" % (number, mac)
    macs = list(ROSTER.values())
    if len(set(macs)) != len(macs):
        return 0, "the same MAC is recorded under two numbers"
    return 1, ""


# --- the radio --------------------------------------------------------------

from nhs_robotics import radio as radio_module      # noqa: E402

RADIO_ROSTER = {3: "E4:B0:63:AE:5C:BC", 7: "dc:da:0c:21:7f:d8"}
BOT_3_RAW = bytes([0xe4, 0xb0, 0x63, 0xae, 0x5c, 0xbc])
BOT_7_RAW = bytes([0xdc, 0xda, 0x0c, 0x21, 0x7f, 0xd8])


class _RadioClock:
    """Stands in for `time` inside radio.py. sleep_ms moves it on."""

    def __init__(self):
        self.now = 0

    def ticks_ms(self):
        return self.now

    def ticks_diff(self, later, earlier):
        return later - earlier

    def sleep_ms(self, ms):
        self.now += ms


class _FakeLink:
    """ESPNow's add_peer, send and recv, recorded.

    fails_first: how many sends fail before one succeeds. None means
    every send fails. raise_first: how many sends raise OSError, the way
    a full send buffer does.
    """

    def __init__(self, fails_first=0, raise_first=0, inbox=()):
        self.fails_first = fails_first
        self.raise_first = raise_first
        self.inbox = list(inbox)
        self.peers = []
        self.sent = []

    def add_peer(self, mac):
        if mac in self.peers:
            raise OSError("ESP_ERR_ESPNOW_EXIST")
        self.peers.append(mac)

    def send(self, mac, message, sync):
        self.sent.append((mac, message, sync))
        if len(self.sent) > 10000:
            # A send() with no timeout would loop here for ever.
            raise AssertionError("send() never gave up")
        if len(self.sent) <= self.raise_first:
            raise OSError("ESP_ERR_ESPNOW_NO_MEM")
        if self.fails_first is None:
            return False
        return len(self.sent) > self.fails_first + self.raise_first

    def recv(self, timeout_ms):
        if timeout_ms != 0:
            raise AssertionError("receive() must never wait")
        if not self.inbox:
            return None, None
        return self.inbox.pop(0)


def _with_radio_clock(check):
    """Run check(clock) with radio.py on a fake clock."""
    real_time = radio_module.time
    clock = _RadioClock()
    radio_module.time = clock
    try:
        return check(clock)
    finally:
        radio_module.time = real_time


def test_radio_send_first_try():
    """A send to bot 7 goes to bot 7's MAC, as bytes, and waits for it."""
    def check(clock):
        link = _FakeLink()
        radio = radio_module.RobotRadio(RADIO_ROSTER, link)
        if radio.send(7, "1 ROCK") is not True:
            return 0, "send() did not return True"
        if link.sent != [(BOT_7_RAW, b"1 ROCK", True)]:
            return 0, "sent %r" % link.sent
        if link.peers != [BOT_7_RAW]:
            return 0, "peers added: %r" % link.peers
        return 1, ""
    return _with_radio_clock(check)


def test_radio_send_retries_until_it_lands():
    """Failed tries are repeated, and the peer is added only once."""
    def check(clock):
        link = _FakeLink(fails_first=3, raise_first=1)
        radio = radio_module.RobotRadio(RADIO_ROSTER, link)
        if radio.send(3, "QUIT") is not True:
            return 0, "gave up although the fifth try worked"
        if len(link.sent) != 5:
            return 0, "%d tries, not 5" % len(link.sent)
        radio.send(3, "QUIT")
        if link.peers != [BOT_3_RAW]:
            return 0, "peers added: %r" % link.peers
        return 1, ""
    return _with_radio_clock(check)


def test_radio_send_gives_up_after_the_timeout():
    """A robot that never answers: False, after about SEND_TIMEOUT_MS."""
    def check(clock):
        link = _FakeLink(fails_first=None)
        radio = radio_module.RobotRadio(RADIO_ROSTER, link)
        limit = radio_module.RobotRadio.SEND_TIMEOUT_MS
        try:
            answer = radio.send(7, "1 ROCK")
        except AssertionError as exc:
            return 0, str(exc)
        if answer is not False:
            return 0, "send() to a silent robot did not return False"
        if not limit <= clock.now <= limit + 2 * radio.RETRY_MS:
            return 0, "gave up after %d ms, not about %d" % (clock.now, limit)
        return 1, ""
    return _with_radio_clock(check)


def test_radio_send_refuses_bad_messages():
    """Unknown bot, a number instead of a string, or too long: an error."""
    def check(clock):
        radio = radio_module.RobotRadio(RADIO_ROSTER, _FakeLink())
        cases = [(9, "1 ROCK", ValueError), (7, 3, TypeError),
                 (7, "x" * 251, ValueError)]
        for bot, text, error in cases:
            try:
                radio.send(bot, text)
            except error:
                continue
            return 0, "send(%r, %r) did not raise %s" % (
                bot, text if len(str(text)) < 20 else "...", error.__name__)
        if radio.send(7, "x" * 250) is not True:
            return 0, "a 250-character message was refused"
        return 1, ""
    return _with_radio_clock(check)


def test_radio_receive():
    """Messages come back as (bot number, text); nothing waiting is None."""
    stranger = bytes([1, 2, 3, 4, 5, 6])
    link = _FakeLink(inbox=[(BOT_3_RAW, b"2 PAPER"), (stranger, b"HI")])
    radio = radio_module.RobotRadio(RADIO_ROSTER, link)
    got = [radio.receive(), radio.receive(), radio.receive()]
    if got != [(3, "2 PAPER"), (None, "HI"), None]:
        return 0, "receive() gave %r" % got
    return 1, ""


def test_radio_skips_a_packet_that_is_not_text():
    """A stray packet that is not text is skipped, not a crash."""
    link = _FakeLink(inbox=[(BOT_7_RAW, b"\xff\xfe"), (BOT_7_RAW, b"1 ROCK")])
    radio = radio_module.RobotRadio(RADIO_ROSTER, link)
    try:
        got = [radio.receive(), radio.receive()]
    except UnicodeError:
        return 0, "a packet that is not text crashed receive()"
    if got != [None, (7, "1 ROCK")]:
        return 0, "receive() gave %r" % got
    return 1, ""


class _BrokenLink(_FakeLink):
    """A link whose send raises a radio error that is not a full buffer."""

    def send(self, mac, message, sync):
        raise OSError("ESP_ERR_ESPNOW_IF")


def test_radio_raises_real_radio_errors():
    """Only a full buffer is retried. Any other radio error is raised."""
    def check(clock):
        radio = radio_module.RobotRadio(RADIO_ROSTER, _BrokenLink())
        try:
            radio.send(7, "1 ROCK")
        except OSError:
            return 1, ""
        return 0, "a broken radio looked like a missing robot"
    return _with_radio_clock(check)


def test_superbot_radio_needs_starting():
    """send() or receive() before start_radio(): say what to do."""
    sb = _bare_superbot(FakeAlvik())
    for call in (lambda: sb.send(7, "HI"), sb.receive):
        try:
            call()
        except RuntimeError as exc:
            if "start_radio" not in str(exc):
                return 0, "the error does not mention start_radio: %s" % exc
            continue
        return 0, "no error before start_radio()"
    return 1, ""


def test_superbot_other_bots():
    """Every registered robot but this one, smallest number first."""
    sb = _bare_superbot(FakeAlvik())
    sb._read_mac = lambda: MAC_B
    sb._load_roster = lambda: {12: MAC_B, 7: MAC_A, 3: "e4:b0:63:00:00:01"}
    if sb.get_other_bots() != [3, 7]:
        return 0, "get_other_bots() gave %r" % sb.get_other_bots()
    return 1, ""


print("Loaded regression_host.py V08")
