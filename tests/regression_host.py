"""Tests for nhs_lib that need no hardware. V09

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
from nhs_robotics import radio as radio_module      # noqa: E402
from nhs_robotics import pairing                    # noqa: E402
from nhs_robotics.memory import RobotMemory         # noqa: E402
from nhs_robotics import superbot as superbot_module  # noqa: E402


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


# --- the radio --------------------------------------------------------------

BOT_3_RAW = bytes([0xe4, 0xb0, 0x63, 0xae, 0x5c, 0xbc])
BOT_7_RAW = bytes([0xdc, 0xda, 0x0c, 0x21, 0x7f, 0xd8])
BROADCAST_RAW = b"\xff" * 6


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
    """ESPNow's add_peer, send, recv and config, recorded.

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
        self.calls = []

    def config(self, **settings):
        self.calls.append(("config", settings))

    def active(self, on):
        self.calls.append(("active", on))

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


def _radio_that_heard_7(link):
    """Bot 3's radio, after it has heard one packet from Bot 7."""
    link.inbox.insert(0, (BOT_7_RAW, b"7#BOT"))
    radio = radio_module.RobotRadio(3, link)
    radio.next_packet()
    return radio


def test_radio_parse_packet():
    """The sender's number, the kind, and the text, from a packet."""
    cases = [("7|3 ROCK", (7, "data", "3 ROCK")),
             ("12|a|b", (12, "data", "a|b")),
             ("7|", (7, "data", "")),
             ("7#BOT", (7, "BOT", "")),
             ("7#HELLO", (7, "HELLO", "")),
             ("7#HI", None), ("|3 ROCK", None), ("7", None),
             ("ROCK", None)]
    for text, want in cases:
        got = radio_module.parse_packet(text)
        if got != want:
            return 0, "parse_packet(%r) gave %r, not %r" % (text, got, want)
    return 1, ""


def test_radio_send_first_try():
    """A send to bot 7 goes to bot 7's MAC, numbered, and waits for it."""
    def check(clock):
        link = _FakeLink()
        radio = _radio_that_heard_7(link)
        if radio.send(7, "1 ROCK") is not True:
            return 0, "send() did not return True"
        if link.sent != [(BOT_7_RAW, b"3|1 ROCK", True)]:
            return 0, "sent %r" % link.sent
        if link.peers != [BOT_7_RAW]:
            return 0, "peers added: %r" % link.peers
        return 1, ""
    return _with_radio_clock(check)


def test_radio_send_retries_until_it_lands():
    """Failed tries are repeated, and the peer is added only once."""
    def check(clock):
        link = _FakeLink(fails_first=3, raise_first=1)
        radio = _radio_that_heard_7(link)
        if radio.send(7, "QUIT") is not True:
            return 0, "gave up although the fifth try worked"
        if len(link.sent) != 5:
            return 0, "%d tries, not 5" % len(link.sent)
        radio.send(7, "QUIT")
        if link.peers != [BOT_7_RAW]:
            return 0, "peers added: %r" % link.peers
        return 1, ""
    return _with_radio_clock(check)


def test_radio_send_gives_up_after_the_timeout():
    """A robot that never answers: False, after about SEND_TIMEOUT_MS."""
    def check(clock):
        link = _FakeLink(fails_first=None)
        radio = _radio_that_heard_7(link)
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
    """A robot never heard, a number instead of a string, or too long."""
    def check(clock):
        radio = _radio_that_heard_7(_FakeLink())
        room = radio_module.RobotRadio.MAX_BYTES - len("3|")
        cases = [(9, "1 ROCK", ValueError), (7, 3, TypeError),
                 (7, "x" * (room + 1), ValueError)]
        for bot, text, error in cases:
            try:
                radio.send(bot, text)
            except error as exc:
                if bot == 9 and "pair" not in str(exc):
                    return 0, "the error does not say to pair: %s" % exc
                continue
            return 0, "send(%r, %r) did not raise %s" % (
                bot, text if len(str(text)) < 20 else "...", error.__name__)
        if radio.send(7, "x" * room) is not True:
            return 0, "a %d-character message was refused" % room
        return 1, ""
    return _with_radio_clock(check)


def test_radio_broadcast():
    """A broadcast goes once to every robot, numbered, without waiting."""
    def check(clock):
        link = _FakeLink(fails_first=None)
        radio = radio_module.RobotRadio(3, link)
        radio.broadcast("LEFT")
        if link.sent != [(BROADCAST_RAW, b"3|LEFT", False)]:
            return 0, "sent %r" % link.sent
        radio.broadcast("RIGHT")
        if link.peers != [BROADCAST_RAW]:
            return 0, "peers added: %r" % link.peers
        if clock.now != 0:
            return 0, "broadcast() waited %d ms" % clock.now
        return 1, ""
    return _with_radio_clock(check)


def test_radio_broadcast_retries_a_full_buffer():
    """A full send buffer is tried again; it does not crash."""
    def check(clock):
        link = _FakeLink(raise_first=2)
        radio = radio_module.RobotRadio(3, link)
        try:
            radio.broadcast("LEFT")
        except OSError:
            return 0, "a full buffer crashed broadcast()"
        if len(link.sent) != 3:
            return 0, "%d tries, not 3" % len(link.sent)
        return 1, ""
    return _with_radio_clock(check)


def test_radio_receive():
    """Messages come back as (bot number, text); pairing messages, junk
    and packets that are not text are dropped; nothing left is None."""
    stranger = bytes([1, 2, 3, 4, 5, 6])
    link = _FakeLink(inbox=[(BOT_7_RAW, b"7#BOT"), (BOT_7_RAW, b"7|2 PAPER"),
                            (stranger, b"HI"), (BOT_7_RAW, b"\xff\xfe"),
                            (stranger, b"12#HELLO"), (stranger, b"12|LEFT")])
    radio = radio_module.RobotRadio(3, link)
    try:
        got = [radio.receive(), radio.receive(), radio.receive()]
    except UnicodeError:
        return 0, "a packet that is not text crashed receive()"
    if got != [(7, "2 PAPER"), (12, "LEFT"), None]:
        return 0, "receive() gave %r" % got
    return 1, ""


def test_radio_learns_who_it_hears():
    """Any packet teaches the radio the sender's MAC; nothing else does."""
    link = _FakeLink(inbox=[(BOT_7_RAW, b"7|LEFT")])
    radio = radio_module.RobotRadio(3, link)
    if radio.knows(7):
        return 0, "knew bot 7 before hearing it"
    radio.receive()
    if not radio.knows(7) or radio.knows(12):
        return 0, "knows 7: %s, knows 12: %s" % (radio.knows(7),
                                                 radio.knows(12))
    return 1, ""


def test_radio_duplicate_number():
    """A packet carrying this robot's own number means another robot has
    it: DuplicateBot, from receive() and next_packet() alike."""
    for call in ("receive", "next_packet"):
        link = _FakeLink(inbox=[(BOT_7_RAW, b"3#BOT")])
        radio = radio_module.RobotRadio(3, link)
        try:
            getattr(radio, call)()
        except radio_module.DuplicateBot as exc:
            if exc.number != 3:
                return 0, "DuplicateBot names bot %d" % exc.number
            continue
        return 0, "%s() did not raise DuplicateBot" % call
    return 1, ""


def test_radio_hold_comes_out_first():
    """A held message comes out of receive() before the mailbox."""
    link = _FakeLink(inbox=[(BOT_7_RAW, b"7|2 PAPER")])
    radio = radio_module.RobotRadio(3, link)
    radio.hold(7, "1 ROCK")
    got = [radio.receive(), radio.receive(), radio.receive()]
    if got != [(7, "1 ROCK"), (7, "2 PAPER"), None]:
        return 0, "receive() gave %r" % got
    return 1, ""


def test_radio_announce_and_hello():
    """Pairing's two messages: BOT to everyone, HELLO once to one robot."""
    def check(clock):
        link = _FakeLink(fails_first=None)
        radio = _radio_that_heard_7(link)
        radio.announce()
        landed = radio.hello(7)
        want = [(BROADCAST_RAW, b"3#BOT", False),
                (BOT_7_RAW, b"3#HELLO", True)]
        if link.sent != want:
            return 0, "sent %r" % link.sent
        if landed is not False:
            return 0, "a HELLO nobody got returned %r" % landed
        if clock.now != 0:
            return 0, "hello() waited %d ms; it must try once" % clock.now
        return 1, ""
    return _with_radio_clock(check)


class _BrokenLink(_FakeLink):
    """A link whose send raises a radio error that is not a full buffer."""

    def send(self, mac, message, sync):
        raise OSError("ESP_ERR_ESPNOW_IF")


def test_radio_raises_real_radio_errors():
    """Only a full buffer is retried. Any other radio error is raised."""
    def check(clock):
        link = _BrokenLink(inbox=[(BOT_7_RAW, b"7#BOT")])
        radio = radio_module.RobotRadio(3, link)
        radio.next_packet()
        for call in (lambda: radio.send(7, "1 ROCK"),
                     lambda: radio.broadcast("LEFT")):
            try:
                call()
            except OSError:
                continue
            return 0, "a broken radio looked like a missing robot"
        return 1, ""
    return _with_radio_clock(check)


def test_superbot_radio_needs_starting():
    """send(), broadcast(), receive() or pair() before start_radio():
    say what to do."""
    sb = _bare_superbot(FakeAlvik())
    for call in (lambda: sb.send(7, "HI"), lambda: sb.broadcast("HI"),
                 sb.receive, sb.pair):
        try:
            call()
        except RuntimeError as exc:
            if "start_radio" not in str(exc):
                return 0, "the error does not mention start_radio: %s" % exc
            continue
        return 0, "no error before start_radio()"
    return 1, ""


def test_radio_start_sets_the_mailbox():
    """start() turns the radio off, sets the big mailbox, then turns it
    on: the size is read only when it turns on, and a radio left on by
    the last run is emptied."""
    link = _FakeLink()
    radio_module.RobotRadio(3, link).start()
    want = [("active", False),
            ("config", {"rxbuf": radio_module.RobotRadio.RX_BUFFER_BYTES}),
            ("active", True)]
    if link.calls != want:
        return 0, "start() did %r" % link.calls
    if radio_module.RobotRadio.RX_BUFFER_BYTES < 4096:
        return 0, "the mailbox is only %d bytes" % (
            radio_module.RobotRadio.RX_BUFFER_BYTES)
    return 1, ""


def test_radio_start_on_the_robot():
    """With no link given, start() makes the real ESP-NOW object, on
    CHANNEL, joining no network."""
    if not ON_HOST:
        return 2, "needs the laptop: fakes espnow and network"
    made = []

    class _WLAN:
        def __init__(self, interface):
            self.settings = {}
            made.append(self)

        def active(self, on):
            self.on = on

        def disconnect(self):
            self.disconnected = True

        def config(self, **settings):
            self.settings.update(settings)

    class _Network:
        STA_IF = 0
        WLAN = _WLAN

    class _ESPNowModule:
        @staticmethod
        def ESPNow():
            link = _FakeLink()
            made.append(link)
            return link

    saved = {name: sys.modules.get(name) for name in ("network", "espnow")}
    sys.modules["network"] = _Network
    sys.modules["espnow"] = _ESPNowModule
    try:
        radio_module.RobotRadio(3).start()
    finally:
        for name, module in saved.items():
            if module is None:
                del sys.modules[name]
            else:
                sys.modules[name] = module
    wlan, link = made
    if not getattr(wlan, "on", False):
        return 0, "the WiFi was never turned on; ESP-NOW needs it"
    channel = radio_module.RobotRadio.CHANNEL
    if wlan.settings != {"channel": channel} or not wlan.disconnected:
        return 0, "WiFi set up as %r" % wlan.settings
    if ("config", {"rxbuf": radio_module.RobotRadio.RX_BUFFER_BYTES}) \
            not in link.calls:
        return 0, "the mailbox size was never set: %r" % link.calls
    return 1, ""


def test_superbot_start_radio_once():
    """start_radio() makes the radio once, as this robot's number."""
    sb = _bare_superbot(FakeAlvik())
    sb._memory = RobotMemory(_FakeNVS({'bot': 7}))
    made = []
    real = radio_module.RobotRadio

    class _Radio(real):
        def __init__(self, my_bot, link=None):
            super().__init__(my_bot, _FakeLink())
            made.append(my_bot)

    superbot_module.RobotRadio = _Radio
    try:
        sb.start_radio()
        sb.start_radio()
    finally:
        superbot_module.RobotRadio = real
    if made != [7]:
        return 0, "made radios for %r" % made
    return 1, ""


def test_superbot_receive_shows_a_duplicate():
    """sb.receive() hands a duplicate number to the duplicate screen."""
    sb = _bare_superbot(FakeAlvik())
    sb.radio = radio_module.RobotRadio(
        3, _FakeLink(inbox=[(BOT_7_RAW, b"3#BOT")]))
    shown = []

    def show(robot, number):
        shown.append(number)
        raise StopIteration("the duplicate screen")

    real_show = pairing.show_duplicate
    pairing.show_duplicate = show
    try:
        sb.receive()
    except StopIteration:
        pass
    finally:
        pairing.show_duplicate = real_show
    if shown != [3]:
        return 0, "the duplicate screen was shown for %r" % shown
    return 1, ""


# --- the robot's memory -----------------------------------------------------

class _FakeNVS:
    """esp32.NVS: get_i32 raises OSError for a key that is not there."""

    def __init__(self, values=None):
        self.values = dict(values or {})
        self.saved = dict(self.values)
        self.commits = 0

    def get_i32(self, key):
        if key not in self.saved:
            raise OSError("ESP_ERR_NVS_NOT_FOUND")
        return self.saved[key]

    def set_i32(self, key, value):
        self.values[key] = value

    def erase_key(self, key):
        if key not in self.values:
            raise OSError("ESP_ERR_NVS_NOT_FOUND")
        del self.values[key]

    def commit(self):
        self.commits += 1
        self.saved = dict(self.values)


def test_memory_get_put_forget():
    """A number put is got back after a commit; a missing one is None;
    forgetting a missing one is fine."""
    store = _FakeNVS()
    memory = RobotMemory(store)
    if memory.get('bot') is not None:
        return 0, "an empty memory gave %r" % memory.get('bot')
    memory.put('bot', 7)
    if memory.get('bot') != 7:
        return 0, "put 7, got %r: was it committed?" % memory.get('bot')
    memory.forget('bot')
    if memory.get('bot') is not None:
        return 0, "a forgotten number came back: was it committed?"
    try:
        memory.forget('bot')
    except OSError:
        return 0, "forgetting a missing number raised"
    return 1, ""


def test_superbot_keeps_its_number():
    """A robot with a number uses it, and never asks."""
    sb = _bare_superbot(FakeAlvik())
    sb._memory = RobotMemory(_FakeNVS({'bot': 7}))
    asked = []

    def ask(robot):
        asked.append(robot)
        return 5

    real_ask = pairing.ask_bot_number
    pairing.ask_bot_number = ask
    try:
        number = sb.get_bot_number()
    finally:
        pairing.ask_bot_number = real_ask
    if number != 7 or asked:
        return 0, "got %r, asked %d times" % (number, len(asked))
    return 1, ""


def test_superbot_asks_with_no_number():
    """No number, or one out of range: ask, and keep the answer."""
    for start in ({}, {'bot': 0}, {'bot': SuperBot.MAX_BOTS + 1}):
        sb = _bare_superbot(FakeAlvik())
        store = _FakeNVS(start)
        sb._memory = RobotMemory(store)
        real_ask = pairing.ask_bot_number
        pairing.ask_bot_number = lambda robot: 5
        try:
            number = sb.get_bot_number()
        finally:
            pairing.ask_bot_number = real_ask
        if number != 5 or store.saved.get('bot') != 5:
            return 0, "starting from %r: got %r, kept %r" % (
                start, number, store.saved.get('bot'))
    return 1, ""


def test_next_bot_wraps_and_skips():
    """Up and Down on a choose screen: 1 to 20, round the ends, past me."""
    cases = [((1, 1, 20, None), 2), ((20, 1, 20, None), 1),
             ((1, -1, 20, None), 20), ((2, 1, 20, 3), 4),
             ((4, -1, 20, 3), 2), ((0, 1, 20, 1), 2),
             ((19, 1, 20, 20), 1)]
    for (number, step, top, skip), want in cases:
        got = pairing.next_bot(number, step, top, skip)
        if got != want:
            return 0, "next_bot(%d, %d, %d, %r) gave %d, not %d" % (
                number, step, top, skip, got, want)
    return 1, ""


print("Loaded regression_host.py V09")
