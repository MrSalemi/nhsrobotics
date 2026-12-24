# tests/tb/fakes/nhs_robotics/__init__.py -- SuperBot's stand-in. V04
#
# NOT the real SuperBot. The real one needs I2C, a Qwiic bus and an OLED,
# none of which exist on a laptop.
#
# One rule kept deliberately: anything the real SuperBot computes, this
# one computes the same way, by calling the same helper. closest_valid()
# is imported from the real library rather than reimplemented, so a change
# to the real rule shows up here instead of being quietly mirrored. If a
# fake reimplements the thing under test, it stops being a test.

import importlib
import os
import re
import sys
import types

from tb import wiring

_REAL_LIB = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__)))))),
    "nhs_lib", "nhs_robotics")


def _real_line_threshold():
    """LINE_THRESHOLD as the real superbot.py sets it. Read from the
    source, because importing the real SuperBot reaches for I2C."""
    with open(os.path.join(_REAL_LIB, "superbot.py")) as handle:
        found = re.search(r"^\s*LINE_THRESHOLD\s*=\s*(\d+)", handle.read(),
                          re.M)
    return int(found.group(1))


def _real_line_follower(alvik):
    """The real LineFollower, loaded fresh for this run so that its
    `import time` picks up the simulated clock. The steering under test
    is the library's own, not a copy of it."""
    import importlib.util
    path = os.path.join(_REAL_LIB, "line_follower.py")
    spec = importlib.util.spec_from_file_location("_tb_line_follower", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.LineFollower(alvik)


class _RealRadioModules:
    """radio.py, pairing.py and memory.py from the real library.

    Loaded fresh for each run as one package, so that their `import
    time` picks up the simulated clock and pairing's DuplicateBot is
    radio's. Retries, timeouts, pairing and the duplicate screen under
    test are the library's own.
    """

    def __init__(self):
        for name in [n for n in sys.modules
                     if n == "_tb_nhs" or n.startswith("_tb_nhs.")]:
            del sys.modules[name]
        package = types.ModuleType("_tb_nhs")
        package.__path__ = [_REAL_LIB]
        sys.modules["_tb_nhs"] = package
        self.radio = importlib.import_module("_tb_nhs.radio")
        self.pairing = importlib.import_module("_tb_nhs.pairing")
        self.memory = importlib.import_module("_tb_nhs.memory")


def _real_max_bots():
    """MAX_BOTS as the real superbot.py sets it, read from the source."""
    with open(os.path.join(_REAL_LIB, "superbot.py")) as handle:
        found = re.search(r"^\s*MAX_BOTS\s*=\s*(\d+)", handle.read(), re.M)
    return int(found.group(1))


class _PeerNVS:
    """esp32.NVS, kept on the peer so a test can set the DUT's number."""

    def get_i32(self, key):
        store = wiring.active().peer.dut_nvs
        if key not in store:
            raise OSError("ESP_ERR_NVS_NOT_FOUND")
        return store[key]

    def set_i32(self, key, value):
        wiring.active().peer.dut_nvs[key] = value

    def erase_key(self, key):
        store = wiring.active().peer.dut_nvs
        if key not in store:
            raise OSError("ESP_ERR_NVS_NOT_FOUND")
        del store[key]

    def commit(self):
        pass


try:
    from nhs_robotics.superbot import SuperBot as _RealSuperBot
    _closest_valid = _RealSuperBot.closest_valid
except ImportError:                                   # pragma: no cover
    def _closest_valid(readings):
        usable = [r for r in readings if r is not None and r > 0]
        return min(usable) if usable else 999


NO_READING_CM = 999


class NanoLED:
    def __init__(self):
        self.rgb = (0, 0, 0)

    def set_rgb(self, red, green, blue):
        self.rgb = (red, green, blue)
        wiring.active().monitor.record("nano_led", self.rgb)

    def set_color(self, red, green, blue):
        """0 or 1 for each, as the real one takes them."""
        self.set_rgb(255 if red else 0, 255 if green else 0,
                     255 if blue else 0)

    def off(self):
        self.set_rgb(0, 0, 0)


class _FakeDisplay:
    """Minimal ssd1306 stand-in that records text lines and graphics draws."""

    def __init__(self):
        self._lines = {0: "", 10: "", 20: ""}
        self._gfx_count = 0

    def fill(self, color):
        if color == 0:
            self._lines = {0: "", 10: "", 20: ""}
            self._gfx_count = 0

    def text(self, s, x, y):
        if y in self._lines:
            self._lines[y] = str(s)

    def fill_rect(self, x, y, w, h, color):
        self._gfx_count += 1

    def line(self, x0, y0, x1, y1, color):
        self._gfx_count += 1

    def show(self):
        monitor = wiring.active().monitor
        monitor.record("display", self._lines[0], self._lines[10], self._lines[20])
        if self._gfx_count:
            monitor.record("display_gfx", self._gfx_count)


class OLED:
    """Stand-in for peripherals.OLED; sets display=None when OLED is absent."""

    def __init__(self, i2c_driver=None):
        self.i2c = i2c_driver
        if wiring.active().plant.defects["oled_present"]:
            self.display = _FakeDisplay()
        else:
            self.display = None

    def clear(self):
        if self.display:
            self.display.fill(0)
            self.display.show()

    def show_lines(self, line1="", line2="", line3=""):
        if self.display:
            self.display.fill(0)
            self.display.text(str(line1), 0, 0)
            self.display.text(str(line2), 0, 10)
            self.display.text(str(line3), 0, 20)
            self.display.show()


class BMA400:
    """Stand-in for nhs_robotics.BMA400 backed by plant.get_accelerations()."""

    def __init__(self, i2c_driver=None, address=None, range_g=16, odr_hz=800,
                 osr=3, scl_pin=12, sda_pin=11):
        if not wiring.active().plant.defects.get("bma400_present", True):
            raise OSError("BMA400 not found on I2C bus")
        self.address = address if address is not None else 0x14
        self.range_g = range_g
        self.odr_hz = odr_hz
        self.osr = osr
        self._fifo = []

    def _sample(self):
        ax, ay, az = wiring.active().plant.get_accelerations()
        if ax is None or ay is None or az is None:
            return (0.0, 0.0, 0.0)
        return (ax, ay, az)

    def read_g(self):
        return self._sample()

    def read_magnitude_g(self):
        import math
        ax, ay, az = self._sample()
        return math.sqrt(ax * ax + ay * ay + az * az)

    def flush_fifo(self):
        self._fifo = []

    def enable_fifo(self):
        self._fifo = []

    def fifo_length(self):
        return 7

    def read_fifo_bytes(self, max_bytes=None):
        plant = wiring.active().plant
        if hasattr(plant, "fifo_frames_since"):
            frames = plant.fifo_frames_since()
        else:
            frames = [self._sample()]
        return frames

    def parse_fifo_g(self, raw):
        return list(raw) if raw else []


class Button:
    """Rising-edge detector, same contract as the real one."""

    def __init__(self, getter):
        self._getter = getter
        self._was_down = False

    def is_pressed(self):
        now_down = bool(self._getter())
        fired = now_down and not self._was_down
        self._was_down = now_down
        return fired


class SuperBot:
    TOUCH_NAMES = ('up', 'down', 'left', 'right', 'ok', 'cancel', 'center')
    LINE_THRESHOLD = _real_line_threshold()

    def __init__(self, alvik):
        self.alvik = alvik
        self.nano_led = NanoLED()
        self.line = _real_line_follower(alvik)
        self._edges = {name: Button(lambda n=name: wiring.active().touch(n))
                       for name in self.TOUCH_NAMES}

    # --- sensing ---

    def get_closest_distance(self):
        return _closest_valid(self.alvik.get_distance())

    def get_yaw(self):
        return self.alvik.get_orientation()[2]

    # --- line following, by the real library ---

    def follow_line(self, base_speed):
        return self.line.follow(base_speed)

    @property
    def line_lost(self):
        return self.line.line_lost

    def reset_line(self):
        self.line.reset()

    # --- buttons ---

    def _check(self, name):
        if name not in self.TOUCH_NAMES:
            raise ValueError(
                "No touch button named '%s'. Valid names: %s"
                % (name, ", ".join(self.TOUCH_NAMES)))

    def held(self, name):
        self._check(name)
        return wiring.active().touch(name)

    def pressed(self, name):
        self._check(name)
        return self._edges[name].is_pressed()

    # --- the radio: the real library over the peer's fake link ---

    MAX_BOTS = _real_max_bots()
    radio = None

    def _library(self):
        if not hasattr(self, "_modules"):
            self._modules = _RealRadioModules()
            self.memory = self._modules.memory.RobotMemory(_PeerNVS())
        return self._modules

    def get_bot_number(self):
        return self._library().pairing.bot_number(self)

    def start_radio(self):
        radio_module = self._library().radio
        self.radio = radio_module.RobotRadio(self.get_bot_number(),
                                             link=wiring.active().peer)
        self.radio.start()

    def choose_bot(self, word):
        return self._library().pairing.choose_bot(self, word)

    def pair(self, word="Play"):
        if self.radio is None:
            raise RuntimeError("Call sb.start_radio() first.")
        return self._library().pairing.pair(self, word)

    def send(self, bot_number, text):
        delivered = self.radio.send(bot_number, text)
        wiring.active().monitor.record("radio_send", bot_number, text,
                                       delivered)
        return delivered

    def broadcast(self, text):
        self.radio.broadcast(text)
        wiring.active().monitor.record("radio_broadcast", text)

    def receive(self):
        message = self._library().pairing.receive(self)
        if message is not None:
            wiring.active().monitor.record("radio_receive", *message)
        return message

    # --- output ---

    def light_both_leds(self, red, green, blue):
        self.alvik.left_led.set_color(red, green, blue)
        self.alvik.right_led.set_color(red, green, blue)

    def update_display(self, line1, line2="", line3=""):
        env = wiring.active()
        if not env.plant.defects["oled_present"]:
            # A dead OLED shows nothing and raises nothing. Modelled, so a
            # test can prove a project does not depend on the screen.
            return
        env.monitor.record("display", str(line1), str(line2), str(line3))

    def log_info(self, *args, sep=' '):
        wiring.active().monitor.record("log", sep.join(str(a) for a in args))


class RobotGamepad:
    """The controller, driven by the environment's stimulus.

    The real constructor blocks until a controller connects. Here it
    returns at once, and the environment supplies stick and button values.
    """

    BUTTON_NAMES = ('cross', 'circle', 'square', 'triangle', 'L1', 'R1',
                    'L2', 'R2', 'share', 'options', 'L3', 'R3',
                    'up', 'down', 'left', 'right', 'ps')

    def __init__(self, alvik, password="password"):
        self.alvik = alvik
        self._edges = {name: Button(lambda n=name: wiring.active().button(n))
                       for name in self.BUTTON_NAMES}
        wiring.active().monitor.record("gamepad_connected")

    def update(self):
        wiring.active().monitor.record("gamepad_update")

    @property
    def left_y(self):
        return wiring.active().stick("left_y")

    @property
    def right_y(self):
        return wiring.active().stick("right_y")

    @property
    def left_x(self):
        return wiring.active().stick("left_x")

    @property
    def right_x(self):
        return wiring.active().stick("right_x")

    def held(self, name):
        if name not in self.BUTTON_NAMES:
            raise ValueError("No button named '%s'" % name)
        return wiring.active().button(name)

    def pressed(self, name):
        if name not in self.BUTTON_NAMES:
            raise ValueError("No button named '%s'" % name)
        return self._edges[name].is_pressed()
