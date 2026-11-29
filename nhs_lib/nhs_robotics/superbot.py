from machine import Pin, I2C
from qwiic_i2c.micropython_i2c import MicroPythonI2C
import time

from .peripherals import Button, NanoLED
from .ui import RobotUI
from .vision import RobotVision
from .navigation import RobotNavigation
from .line_follower import LineFollower

# What get_closest_distance() reports when no sensor gives a usable
# reading. Deliberately larger than any real measurement, so code that
# asks "is something close?" says no.
NO_READING_CM = 999


class SuperBot:

    # The robot's own touch pads. Same names, same two methods, as
    # RobotGamepad.held() and RobotGamepad.pressed().
    TOUCH_NAMES = ('up', 'down', 'left', 'right', 'ok', 'cancel', 'center')

    # The line sensors read LOW over white and HIGH over black. Measured
    # on marker over white paper (DECISIONS #21): white reads about 50,
    # a sensor on the line reads 300-650. A reading above this number
    # means that sensor sees black.
    LINE_THRESHOLD = 200

    # The bot number, once get_bot_number() has looked it up. The flag
    # is separate because None is a real answer: not in the roster.
    _bot_number = None
    _bot_number_known = False

    def __init__(self, alvik):
        self.alvik = alvik

        # --- NANO LED SETUP ---
        self.nano_led = NanoLED()

        # --- BUTTON INITIALIZATION ---
        self._wire_touch()

        # 1. Setup Shared I2C Bus (Raw MicroPython object)
        try:
            self.shared_i2c = I2C(1, scl=Pin(12), sda=Pin(11), freq=400000)
        except Exception as e:
            self.shared_i2c = None
            print(f"I2C Init Error: {e}")

        # 2. Setup Qwiic Driver
        self.qwiic_driver = None
        if self.shared_i2c:
            try:
                self.qwiic_driver = MicroPythonI2C(esp32_i2c=self.shared_i2c)
            except Exception as e:
                print(f"Qwiic Driver Init Error: {e}")

        # --- INITIALIZE SUBMODULES ---
        self.ui = RobotUI(self.shared_i2c, self.qwiic_driver)
        self.nav = RobotNavigation(self.alvik, self.ui)
        self.vision = RobotVision(self.qwiic_driver, self.ui, self.nav)
        self.line = LineFollower(self.alvik)

        print("SuperBot Init Complete.")

    def _wire_touch(self):
        """Every pad in TOUCH_NAMES, reachable by name, so students write
        sb.pressed('ok'). Also kept as btn_up, btn_ok and so on.

        Built from TOUCH_NAMES and nothing else, so a pad added to the
        list is wired everywhere at once. A method of its own so the
        host tests can run it without the I2C half of the constructor.
        """
        self._touch = {}
        self._touch_state = {}
        for name in self.TOUCH_NAMES:
            getter = getattr(self.alvik, "get_touch_" + name)
            self._touch[name] = Button(getter)
            self._touch_state[name] = getter
            setattr(self, "btn_" + name, self._touch[name])

    @staticmethod
    def closest_valid(readings):
        """The smallest usable number out of however many you hand in.

        A sensor reads None before its first packet arrives, and 0 or a
        negative number when nothing echoed back. Both mean "no answer,"
        not "something is touching me," so both get dropped. If nothing
        usable is left, the answer is NO_READING_CM -- far away, which is
        the safe thing to believe.

        Separate from get_closest_distance() so it can be tested with no
        robot attached.
        """
        valid = [reading for reading in readings
                 if reading is not None and reading > 0]
        if not valid:
            return NO_READING_CM
        return min(valid)

    def get_closest_distance(self):
        """Distance in cm to the nearest thing in front of the robot."""
        return self.closest_valid(self.alvik.get_distance())

    def get_bot_number(self):
        """The number printed on this robot, or None if it is not known.

        Found by looking up this robot's MAC address in ROSTER, from the
        nhs_robotics/roster.py, which ships with the library. Looked up
        the first time it is asked for, then remembered.

        A robot missing from the roster gets a warning every time it
        asks, so the student brings it to be registered.
        """
        if not self._bot_number_known:
            self._mac = self._read_mac()
            self._bot_number = self.lookup_bot_number(
                self._mac, self._load_roster())
            self._bot_number_known = True
        if self._bot_number is None:
            self._warn(
                "This robot (%s) is not registered. Bring it to Mr. Salemi "
                "to register it." % self._mac)
        return self._bot_number

    @staticmethod
    def _warn(message):
        """Print a warning. A method of its own so the tests can catch it."""
        print("WARNING: " + message)

    @staticmethod
    def lookup_bot_number(mac, roster):
        """The number roster gives for mac, or None if it has none."""
        mac = mac.lower()
        for number, entry in roster.items():
            if entry.lower() == mac:
                return number
        return None

    @staticmethod
    def _read_mac():
        """This robot's MAC as aa:bb:cc:dd:ee:ff, the way the roster has it.

        The same address init_bot/register_bot.sh recorded.
        """
        import network
        wlan = network.WLAN(network.STA_IF)
        try:
            raw = wlan.config('mac')
        except OSError:
            wlan.active(True)
            raw = wlan.config('mac')
        return ':'.join('%02x' % b for b in raw)

    @staticmethod
    def _load_roster():
        """ROSTER from roster.py, or an empty one if the file is missing."""
        try:
            from .roster import ROSTER
        except ImportError:
            return {}
        return ROSTER

    def get_yaw(self):
        try:
            return self.alvik.get_orientation()[2]
        except Exception:
            return 0.0

    def turn_to_heading(self, target_angle, tolerance=2.0, timeout=5):
        self.nav.turn_to_heading(target_angle, self.get_yaw, tolerance, timeout)

    def follow_line(self, base_speed):
        return self.line.follow(base_speed)

    @property
    def line_lost(self):
        return self.line.line_lost

    def reset_line(self):
        self.line.reset()

    def _check(self, name):
        if name not in self._touch:
            raise ValueError(
                "No touch button named '%s'. Valid names: %s"
                % (name, ", ".join(self.TOUCH_NAMES)))

    def held(self, name):
        """True the whole time the touch pad is being touched."""
        self._check(name)
        return bool(self._touch_state[name]())

    def pressed(self, name):
        """True only at the instant the touch pad is first touched.

        One touch gives one True, however long you hold it.
        """
        self._check(name)
        return self._touch[name].is_pressed()

    def light_both_leds(self, red, green, blue):
        """Set the left and right lights to the same color.

        One call instead of two. Each of red, green, blue is 0 or 1.
        """
        self.alvik.left_led.set_color(red, green, blue)
        self.alvik.right_led.set_color(red, green, blue)

    def log_info(self, *args, sep=' '):
        """Print a message and show it on the OLED.

        Passthrough to self.ui.log_info(). PROVISIONAL: added for P03 so
        students write sb.log_info(...) instead of sb.ui.log_info(...).
        Revisit when SuperBot gets reworked.
        """
        self.ui.log_info(*args, sep=sep)

    def update_display(self, line1, line2="", line3=""):
        """Write up to three lines to the OLED.

        Passthrough to self.ui.update_display(). The screen is 128x32,
        three lines of about 16 characters each.
        """
        self.ui.update_display(line1, line2, line3)

print("Loaded superbot.py V06")
