# tests/regression_doctor.py -- dev/alvik_doctor.py with no robot. V04
#
# Every test returns (status, message): 1 pass, 0 fail, 2 skip.
#
# The claim worth testing: the doctor can never hang the way begin() does,
# and each kind of broken robot gets the right verdict. A fake clock moves
# only when the doctor sleeps, and raises if a wait runs away, so a wait
# with no time limit fails here instead of hanging the suite.

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DEV = os.path.join(REPO, "dev")
if DEV not in sys.path:
    sys.path.insert(0, DEV)

import alvik_doctor as doc  # noqa: E402

RUNAWAY_MS = 10 * 60 * 1000


class RunAway(Exception):
    pass


class FakeClock:
    def __init__(self):
        self.t = 0

    def now(self):
        return self.t

    def since(self, start):
        return self.t - start

    def sleep(self, ms):
        self.t += ms
        if self.t > RUNAWAY_MS:
            raise RunAway("a wait never gave up")


class FakeHardware:
    """A robot whose every answer is set by the test."""

    def __init__(self, clock, on=True, flicker=False, sda=1, scl=1,
                 frees=True, found=(0x2B, 0x3C), battery=80.0,
                 heard=500, ack=True, fw=(1, 1, 1), loader=None):
        self.clock = clock
        self.on = on
        self.flicker = flicker
        self.sda, self.scl = sda, scl
        self.frees = frees
        self.found = found
        self.battery = battery
        self.heard = heard
        self.ack = ack
        self.fw = fw
        self.loader_reply = loader
        self.calls = []
        self._reads = 0

    def robot_on(self):
        self._reads += 1
        if self.flicker:
            return self._reads % 3 != 0
        return self.on

    def bus_levels(self):
        return self.sda, self.scl

    def unstick_bus(self):
        self.calls.append("unstick")
        if self.frees:
            self.sda = 1

    def scan(self):
        self.calls.append("scan")
        if self.found is None:
            raise OSError("ETIMEDOUT")
        return list(self.found)

    def battery_percent(self):
        self.calls.append("battery")
        if self.battery is None:
            raise OSError("ENODEV")
        return self.battery

    def listen_after_reset(self, ms):
        self.calls.append("listen")
        self.clock.sleep(ms)
        return self.heard, bytes(range(min(self.heard, 4)))

    def handshake(self, ack_ms, fw_ms):
        self.calls.append("handshake")
        got = doc.wait_for(lambda: self.ack, ack_ms, self.clock)
        fw = list(self.fw) if got and self.fw else None
        return got, fw, [1, 1, 1], self.battery if got else None

    def loader(self, ms):
        self.calls.append("loader")
        reply = self.loader_reply
        return doc.read_reply(lambda: bytes([reply]) if reply else None,
                              ms, self.clock)


def _doctor(**kw):
    clock = FakeClock()
    hw = FakeHardware(clock, **kw)
    lines = []
    r = doc.run(hw, clock, say=lines.append)
    answer, extras = doc.report(r, say=lines.append)
    return answer, extras, hw, lines


def _expect(answer, want, extras=None, want_extras=None):
    if answer != want:
        return 0, "verdict %s, wanted %s" % (answer, want)
    if want_extras is not None and extras != want_extras:
        return 0, "extras %s, wanted %s" % (extras, want_extras)
    return 1, ""


# --- the waits ---

def test_wait_for_gives_up():
    clock = FakeClock()
    try:
        got = doc.wait_for(lambda: False, 5000, clock)
    except RunAway as e:
        return 0, str(e)
    if got:
        return 0, "said True for a check that never passed"
    if not 5000 <= clock.t < 5100:
        return 0, "gave up at %d ms, wanted about 5000" % clock.t
    return 1, ""


def test_wait_for_stops_early():
    clock = FakeClock()
    if not doc.wait_for(lambda: clock.t >= 300, 5000, clock):
        return 0, "missed a check that passed"
    if clock.t > 400:
        return 0, "kept waiting to %d ms after the check passed" % clock.t
    return 1, ""


def test_read_reply_gives_up_on_silence():
    clock = FakeClock()
    try:
        got = doc.read_reply(lambda: None, 1000, clock)
    except RunAway as e:
        return 0, str(e)
    if got is not None:
        return 0, "heard 0x%02X in silence" % got
    return 1, ""


def test_read_reply_gives_up_on_a_stream_of_junk():
    clock = FakeClock()

    def junk():
        clock.t += 1            # a real byte takes time to arrive
        return b'\x55'
    try:
        got = doc.read_reply(junk, 1000, clock)
    except RunAway as e:
        return 0, str(e)
    if got is not None:
        return 0, "took junk 0x%02X for a reply" % got
    return 1, ""


def test_read_reply_finds_the_ack_after_junk():
    stream = [b'\x00', b'\xff', bytes([doc.LOADER_ACK])]
    got = doc.read_reply(lambda: stream.pop(0) if stream else None,
                         1000, FakeClock())
    if got != doc.LOADER_ACK:
        return 0, "got %s, wanted the ACK" % got
    return 1, ""


# --- the verdicts ---

def test_healthy_robot():
    answer, extras, hw, _ = _doctor()
    if "loader" in hw.calls:
        return 0, "ran the loader on a robot that answered"
    return _expect(answer, "OK", extras, [])


def test_switched_off_with_a_flat_battery():
    answer, _, hw, _ = _doctor(on=False, battery=2.0)
    if "listen" in hw.calls or "handshake" in hw.calls:
        return 0, "talked to a body that is off"
    return _expect(answer, "OFF_FLAT")


def test_switched_off_with_a_charged_battery():
    answer, _, _, _ = _doctor(on=False, battery=70.0)
    return _expect(answer, "OFF")


def test_loose_nano_flickers():
    answer, _, _, _ = _doctor(flicker=True)
    return _expect(answer, "FLICKER")


def test_dead_firmware_live_chip():
    answer, _, hw, _ = _doctor(heard=0, ack=False, loader=doc.LOADER_ACK)
    if "loader" not in hw.calls:
        return 0, "never tried the loader"
    return _expect(answer, "BODY_SILENT")


def test_loader_nack_still_means_alive():
    answer, _, _, _ = _doctor(heard=0, ack=False, loader=doc.LOADER_NACK)
    return _expect(answer, "BODY_SILENT")


def test_nothing_answers():
    try:
        answer, _, _, _ = _doctor(heard=0, ack=False, loader=None)
    except RunAway as e:
        return 0, str(e)
    return _expect(answer, "NO_BODY")


def test_old_firmware():
    answer, _, _, _ = _doctor(fw=(1, 0, 4))
    return _expect(answer, "OLD_FW")


def test_no_firmware_version():
    answer, _, _, _ = _doctor(fw=None)
    return _expect(answer, "NO_FW_VERSION")


def test_missing_gauge_with_body_off_is_reported():
    answer, extras, _, _ = _doctor(on=False, found=(0x3C,))
    return _expect(answer, "OFF", extras, ["NO_GAUGE"])


def test_missing_gauge_with_body_on_is_normal():
    """Ray's good robot, 12/1: body on, scan shows 0x2B and 0x3C only."""
    answer, extras, _, _ = _doctor(found=(0x2B, 0x3C))
    return _expect(answer, "OK", extras, [])


def test_body_on_battery_comes_from_the_body():
    """With the body on the gauge gives ENODEV; never read it over I2C."""
    answer, extras, hw, lines = _doctor(battery=64.0)
    if "battery" in hw.calls:
        return 0, "read the battery over I2C with the body on"
    if not any("64%" in line for line in lines):
        return 0, "the body's battery level was not printed"
    return _expect(answer, "OK", extras, [])


def test_body_off_battery_comes_from_the_gauge():
    _, _, hw, lines = _doctor(on=False, found=(0x36,), battery=55.0)
    if "battery" not in hw.calls:
        return 0, "never read the gauge with the body off"
    if not any("55%" in line for line in lines):
        return 0, "the gauge reading was not printed"
    return 1, ""


def test_failed_scan_is_reported():
    answer, extras, _, _ = _doctor(found=None)
    return _expect(answer, "OK", extras, ["SCAN_FAILED"])


def test_stuck_sda_is_freed():
    answer, extras, hw, _ = _doctor(sda=0, frees=True)
    if "unstick" not in hw.calls:
        return 0, "never tried to free SDA"
    return _expect(answer, "OK", extras, [])


def test_stuck_sda_that_stays_stuck():
    answer, extras, _, _ = _doctor(sda=0, frees=False)
    return _expect(answer, "OK", extras, ["SDA_LOW"])


def test_scl_held_low():
    answer, extras, hw, _ = _doctor(sda=0, scl=0)
    if "unstick" in hw.calls:
        return 0, "clocked a bus whose clock line is held low"
    return _expect(answer, "OK", extras, ["SCL_LOW"])


def test_held_bus_is_never_read():
    """Ray's robot, 12/1: body off and both lines low. The V01 scan hung."""
    answer, extras, hw, _ = _doctor(on=False, sda=0, scl=0)
    if "scan" in hw.calls or "battery" in hw.calls:
        return 0, "used I2C with a line held low"
    return _expect(answer, "OFF", extras, ["SCL_LOW"])


def test_low_battery_is_reported():
    answer, extras, _, _ = _doctor(battery=3.0)
    return _expect(answer, "OK", extras, ["LOW_BATTERY"])


def test_every_verdict_has_words():
    for answer in ("OK", "OFF", "OFF_FLAT", "FLICKER", "BODY_SILENT",
                   "NO_BODY", "NO_FW_VERSION", "OLD_FW"):
        if not doc.ANSWERS.get(answer):
            return 0, "%s has no answer text" % answer
    for extra in ("SCL_LOW", "SDA_LOW", "SCAN_FAILED", "NO_GAUGE",
                  "LOW_BATTERY"):
        if not doc.EXTRAS.get(extra):
            return 0, "%s has no text" % extra
    return 1, ""


TESTS = [
    ("Doctor: wait gives up", test_wait_for_gives_up),
    ("Doctor: wait stops early", test_wait_for_stops_early),
    ("Doctor: loader read gives up on silence",
     test_read_reply_gives_up_on_silence),
    ("Doctor: loader read gives up on junk",
     test_read_reply_gives_up_on_a_stream_of_junk),
    ("Doctor: loader read finds the ACK after junk",
     test_read_reply_finds_the_ack_after_junk),
    ("Doctor: healthy robot", test_healthy_robot),
    ("Doctor: off, flat battery", test_switched_off_with_a_flat_battery),
    ("Doctor: off, charged battery",
     test_switched_off_with_a_charged_battery),
    ("Doctor: loose Nano flickers", test_loose_nano_flickers),
    ("Doctor: dead firmware, live chip", test_dead_firmware_live_chip),
    ("Doctor: loader NACK still means alive",
     test_loader_nack_still_means_alive),
    ("Doctor: nothing answers", test_nothing_answers),
    ("Doctor: old firmware", test_old_firmware),
    ("Doctor: no firmware version", test_no_firmware_version),
    ("Doctor: missing gauge, body off",
     test_missing_gauge_with_body_off_is_reported),
    ("Doctor: missing gauge, body on, is normal",
     test_missing_gauge_with_body_on_is_normal),
    ("Doctor: body on, battery from the body",
     test_body_on_battery_comes_from_the_body),
    ("Doctor: body off, battery from the gauge",
     test_body_off_battery_comes_from_the_gauge),
    ("Doctor: failed scan", test_failed_scan_is_reported),
    ("Doctor: stuck SDA is freed", test_stuck_sda_is_freed),
    ("Doctor: SDA stays stuck", test_stuck_sda_that_stays_stuck),
    ("Doctor: SCL held low", test_scl_held_low),
    ("Doctor: held bus is never read", test_held_bus_is_never_read),
    ("Doctor: low battery", test_low_battery_is_reported),
    ("Doctor: every verdict has words", test_every_verdict_has_words),
]


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    from regression_utils import RegressionRunner
    runner = RegressionRunner()
    for name, func in TESTS:
        runner.run_test(name, func)
    runner.print_summary()
    sys.exit(1 if runner.fails else 0)
