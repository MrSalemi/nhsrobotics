# tests/tb/air.py -- several robots sharing one radio. V01
#
# Each robot runs the REAL pairing.py and radio.py, in its own thread,
# on its own simulated clock. Only one thread runs at a time: the one
# whose clock is furthest behind. So the run is deterministic, and the
# robots' clocks never drift more than one pass apart.
#
# The radio behaves the way the ESP32's does where it matters for
# pairing: a packet sent to one robot is "got it" as soon as that
# robot's radio is on, even if its mailbox is full and the packet is
# then dropped. A broadcast reaches every robot but the sender.
#
# A packet takes PACKET_OVERHEAD bytes of mailbox on top of its own
# length, as the ESP32 also keeps the sender's MAC and the signal
# strength with it. Turning a radio off empties its mailbox.
#
# Air.lose() makes chosen HELLOs go missing, either in the air (the
# sender is told it failed) or after the "got it" (the sender is told
# it arrived, and it never does).
#
# Host only: MicroPython has no threading.

import threading

BROADCAST = b"\xff" * 6

# Mailbox bytes a packet takes beyond its own length.
PACKET_OVERHEAD = 20


class _Stop(BaseException):
    """Raised inside a robot's thread to end it."""


class _Clock:
    """Stands in for `time` in pairing.py and radio.py. Each robot
    thread sees its own clock."""

    def __init__(self):
        self._local = threading.local()

    def bind(self, robot):
        self._local.robot = robot

    def ticks_ms(self):
        return self._local.robot.now

    def ticks_diff(self, later, earlier):
        return later - earlier

    def sleep_ms(self, ms):
        self._local.robot.sleep(ms)


class _NVS:
    """esp32.NVS, kept in a dict."""

    def __init__(self, values):
        self.values = dict(values)

    def get_i32(self, key):
        if key not in self.values:
            raise OSError("ESP_ERR_NVS_NOT_FOUND")
        return self.values[key]

    def set_i32(self, key, value):
        self.values[key] = value

    def erase_key(self, key):
        self.values.pop(key)

    def commit(self):
        pass


class _Link:
    """One robot's ESP-NOW, on the shared air."""

    def __init__(self, air, robot):
        self.air = air
        self.robot = robot

    def add_peer(self, mac):
        pass

    def config(self, rxbuf=None):
        if rxbuf is not None and self.robot.mailbox_bytes is None:
            self.robot.mailbox_bytes = rxbuf

    def active(self, on):
        self.robot.radio_on = on
        if not on:
            self.robot.mailbox = []
            self.robot.mailbox_used = 0

    def send(self, mac, packet, sync):
        self.air.sent.append((self.robot.now, self.robot.number,
                              bytes(packet)))
        if mac != BROADCAST and b"#HELLO" in bytes(packet):
            for sender, start, end, acked in self.air.losses:
                if (sender == self.robot.number
                        and start <= self.robot.now < end):
                    return True if acked else False
        if mac == BROADCAST:
            for other in self.air.robots:
                if other is not self.robot:
                    other.deliver(self.robot.mac, packet)
            return None
        for other in self.air.robots:
            if other.mac == mac and other.radio_on:
                other.deliver(self.robot.mac, packet)
                return True
        return False

    def recv(self, timeout_ms):
        if not self.robot.mailbox:
            return None, None
        mac, packet = self.robot.mailbox.pop(0)
        self.robot.mailbox_used -= len(packet) + PACKET_OVERHEAD
        return mac, packet


class _LED:
    def __init__(self, robot):
        self.robot = robot

    def set_color(self, red, green, blue):
        self.robot.nano_colors.append((red, green, blue))


class SimRobot:
    """Enough of a SuperBot for pairing.py, on the shared air.

    presses is a list of (start_ms, end_ms, pad). program is called with
    the robot once its thread starts; what it returns is kept in result.
    mailbox_bytes, if given, overrides the size start() asks for.
    """

    MAX_BOTS = 20

    def __init__(self, air, number, program, presses=(), memory=None,
                 mailbox_bytes=None):
        self.air = air
        self.number = number
        self.mac = bytes([0xe4, 0xb0, 0x63, 0, 1, number])
        self.program = program
        self.presses = list(presses)
        self.mailbox_bytes = mailbox_bytes
        self.mailbox = []
        self.mailbox_used = 0
        self.dropped = 0
        self.radio_on = False
        self.now = 0
        self.screens = []
        self.nano_colors = []
        self.nano_led = _LED(self)
        self.memory = air.memory_module.RobotMemory(
            _NVS(memory if memory is not None else {'bot': number}))
        self.radio = air.radio_module.RobotRadio(number, _Link(air, self))
        self.radio.start()
        self._was = {}
        self.result = None
        self.returned = False
        self.error = None
        self.done = False
        self._go = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    # --- what pairing.py asks of a SuperBot ---

    def get_bot_number(self):
        return self.number

    def pressed(self, name):
        held = any(start <= self.now < end and pad == name
                   for start, end, pad in self.presses)
        was = self._was.get(name, False)
        self._was[name] = held
        return held and not was

    def update_display(self, line1, line2="", line3=""):
        self.screens.append((self.now, line1, line2, line3))

    # --- the air ---

    def deliver(self, mac, packet):
        if not self.radio_on:
            return
        size = len(packet) + PACKET_OVERHEAD
        if self.mailbox_used + size > self.mailbox_bytes:
            self.dropped += 1
            return
        self.mailbox.append((mac, bytes(packet)))
        self.mailbox_used += size

    # --- the thread ---

    def sleep(self, ms):
        self.now += ms
        self.air.back.set()
        self._go.wait()
        self._go.clear()
        if self.air.stopping:
            raise _Stop()

    def _run(self):
        self._go.wait()
        self._go.clear()
        self.air.clock.bind(self)
        try:
            self.result = self.program(self)
            self.returned = True
        except _Stop:
            pass
        except BaseException as exc:          # noqa: BLE001
            self.error = exc
        finally:
            self.done = True
            self.air.back.set()


class Air:
    """The shared radio, and the scheduler that takes turns."""

    def __init__(self, radio_module, pairing_module, memory_module):
        self.radio_module = radio_module
        self.pairing = pairing_module
        self.memory_module = memory_module
        self.clock = _Clock()
        self.robots = []
        self.sent = []          # (ms, sender number, packet)
        self.back = threading.Event()
        self.stopping = False
        self.losses = []        # (sender, start_ms, end_ms, acked)

    def lose(self, sender, start_ms, end_ms, acked):
        """Lose every HELLO sender sends from start_ms to end_ms.

        acked False: lost in the air, and the sender is told it failed.
        acked True: the sender is told it arrived, and it never does,
        the way a full mailbox drops a packet.
        """
        self.losses.append((sender, start_ms, end_ms, acked))

    def add(self, *args, **kwargs):
        robot = SimRobot(self, *args, **kwargs)
        self.robots.append(robot)
        return robot

    def run(self, until_ms):
        """Run every robot to until_ms of simulated time, then stop."""
        saved = (self.radio_module.time, self.pairing.time)
        self.radio_module.time = self.clock
        self.pairing.time = self.clock
        try:
            for robot in self.robots:
                robot._thread.start()
            while True:
                alive = [r for r in self.robots if not r.done]
                if not alive:
                    break
                robot = min(alive, key=lambda r: r.now)
                if robot.now >= until_ms:
                    break
                self.back.clear()
                robot._go.set()
                self.back.wait()
        finally:
            self.stopping = True
            for robot in self.robots:
                if not robot.done:
                    robot._go.set()
                    robot._thread.join(5)
            self.radio_module.time, self.pairing.time = saved


def choose_presses(me, target, start_ms, last=None, top=20):
    """Up presses, then OK, to move a choose screen from where it starts
    (last, or the first number that is not me) to target."""
    number = last if last is not None else (2 if me == 1 else 1)
    presses = []
    at = start_ms
    while number != target:
        presses.append((at, at + 100, "up"))
        at += 300
        number = number % top + 1
        if number == me:
            number = number % top + 1
    presses.append((at, at + 100, "ok"))
    return presses
