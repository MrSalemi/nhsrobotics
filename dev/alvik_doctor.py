# dev/alvik_doctor.py -- why won't alvik.begin() return? V04
#
# Run it in Thonny on the robot that hangs: robot switched ON, USB in,
# "Run current script". It never calls begin(), and every wait has a time
# limit, so it cannot hang the way begin() does.
#
# begin() can wait forever in only two places:
#   1. The body never says it is on (ROBOT_CHK, Nano pin A6). begin()
#      sits at "Please turn on your Arduino Alvik!".
#   2. The body never answers after begin() resets it. begin() sits in
#      _wait_for_ack(), which has no time limit.
# The checks below find out which, and why.
#
# Run it on a good robot first and keep the output. The I2C list is
# easiest to judge side by side.

import struct
import time

# Nano ESP32 pins, from the library's pinout_definitions.py and uart.py.
PIN_BOOT0 = 5        # D2 -> body BOOT0
PIN_RESET = 6        # D3 -> body NRST
PIN_SDA = 11         # A4
PIN_SCL = 12         # A5
PIN_ROBOT_CHK = 13   # A6 <- body ROBOT_CHK, high when the body is on
UART_ID = 1
UART_TX = 43
UART_RX = 44

FUEL_GAUGE = 0x36
KNOWN_I2C = {
    0x2B: "body (a good robot shows it too)",
    0x32: "HuskyLens",
    0x34: "Qwiic buzzer",
    0x36: "battery gauge (answers only with the body off)",
    0x3C: "OLED",
    0x3D: "OLED",
}

# STM32 built-in loader replies (ST application note AN3155).
LOADER_ACK = 0x79
LOADER_NACK = 0x1F

ON_SAMPLES = 20
ON_SAMPLE_MS = 50
LISTEN_MS = 2000
ACK_MS = 5000
FW_MS = 5000
BATTERY_MS = 2000
LOADER_MS = 1000
I2C_TIMEOUT_US = 50000
FLAT_BATTERY = 5
KEEP_BYTES = 16

SWAP = ("Swap test: put this Nano on a good body, and a good Nano on "
        "this body. The fault follows the broken part.")

ANSWERS = {
    "OFF_FLAT": "The body is off and the battery is flat. Charge it.",
    "OFF": ("The body is off. Turn the switch on and run this again. If the "
            "switch is on, the body has no power or the A6 pin between the "
            "Nano and the body is open. " + SWAP),
    "FLICKER": ("The body's 'I am on' line flickers. That is a loose "
                "connection between the Nano and the body. Reseat the Nano. "
                "If that fails: " + SWAP),
    "BODY_SILENT": ("The body is not responding. Its chip is alive (the "
                    "built-in loader answers), but after a reset the body "
                    "sends nothing. Reflash it once with "
                    "init_bot/update_firmware.sh and run this again. The "
                    "same result after a finished flash means the body "
                    "board is broken."),
    "NO_BODY": ("The body does not respond at all, not even its chip's "
                "built-in loader. The pins between the Nano and the body "
                "are open, or the body chip is dead. " + SWAP),
    "NO_FW_VERSION": ("The body responds but never sends its firmware "
                      "version, so begin() will stop with 'Could not get FW "
                      "version'. Reflash it with "
                      "init_bot/update_firmware.sh."),
    "OLD_FW": ("The body responds, but its firmware is the wrong version, "
               "so begin() will stop with 'PLEASE UPDATE ALVIK FIRMWARE'. "
               "Flash it with init_bot/update_firmware.sh."),
    "OK": ("This robot is healthy. The body sent everything begin() waits "
           "for, so begin() will return."),
}

EXTRAS = {
    "SCL_LOW": ("I2C clock line (A5) is held low. Unplug every Qwiic cable "
                "and run again. Still low: the body board or the Nano."),
    "SDA_LOW": ("I2C data line (A4) is held low, even after trying to free "
                "it. Unplug every Qwiic cable and run again. Still low: the "
                "body board or the Nano."),
    "SCAN_FAILED": "The I2C scan failed outright. See the error above.",
    "NO_GAUGE": ("The battery gauge (0x36) did not answer with the body "
                 "off, so the I2C pins between the Nano and the body are "
                 "not connecting."),
    "LOW_BATTERY": "The battery is low. Charge it before trusting a result.",
}


class Clock:
    """Real time on the robot. The tests swap in a fake."""

    def now(self):
        return time.ticks_ms()

    def since(self, start):
        return time.ticks_diff(time.ticks_ms(), start)

    def sleep(self, ms):
        time.sleep_ms(ms)


def wait_for(check, timeout_ms, clock, step_ms=20):
    """True as soon as check() is true. False once timeout_ms has passed."""
    start = clock.now()
    while clock.since(start) < timeout_ms:
        if check():
            return True
        clock.sleep(step_ms)
    return check()


def read_reply(read_byte, timeout_ms, clock):
    """First loader ACK or NACK byte, or None if none came in time."""
    start = clock.now()
    while clock.since(start) < timeout_ms:
        got = read_byte()
        if got:
            if got[0] in (LOADER_ACK, LOADER_NACK):
                return got[0]
        else:
            clock.sleep(10)
    return None


class RealHardware:
    """The robot. Everything here has a time limit."""

    def __init__(self, clock):
        from machine import Pin
        self.Pin = Pin
        self.clock = clock
        self.robot_chk = Pin(PIN_ROBOT_CHK, Pin.IN, Pin.PULL_DOWN)
        self.boot0 = Pin(PIN_BOOT0, Pin.OUT)
        self.reset = Pin(PIN_RESET, Pin.OUT)
        self._quiet_old_threads()

    def _quiet_old_threads(self):
        # If main.py called begin() and was stopped with Ctrl-C, begin()'s
        # background thread is still reading the serial line. Stop it.
        from arduino_alvik import ArduinoAlvik
        ArduinoAlvik._update_thread_running = False
        ArduinoAlvik._events_thread_running = False
        self.clock.sleep(300)

    def robot_on(self):
        return self.robot_chk.value() == 1

    def bus_levels(self):
        Pin = self.Pin
        sda = Pin(PIN_SDA, Pin.IN, Pin.PULL_UP).value()
        scl = Pin(PIN_SCL, Pin.IN, Pin.PULL_UP).value()
        return sda, scl

    def unstick_bus(self):
        """Nine clocks and a stop frees a device stuck halfway through."""
        Pin = self.Pin
        sda = Pin(PIN_SDA, Pin.OPEN_DRAIN, value=1)
        scl = Pin(PIN_SCL, Pin.OPEN_DRAIN, value=1)
        for _ in range(9):
            scl.value(0)
            time.sleep_us(10)
            scl.value(1)
            time.sleep_us(10)
        sda.value(0)
        time.sleep_us(10)
        sda.value(1)

    def _i2c(self):
        from machine import I2C
        Pin = self.Pin
        return I2C(0, scl=Pin(PIN_SCL, Pin.OUT), sda=Pin(PIN_SDA, Pin.OUT),
                   timeout=I2C_TIMEOUT_US)

    def scan(self):
        return self._i2c().scan()

    def battery_percent(self):
        """The read begin() makes while it waits for the switch.

        Body off only. With the body on, the gauge does not answer here and
        the battery comes over the serial line instead.
        """
        i2c = self._i2c()
        i2c.writeto(FUEL_GAUGE, bytes([0x06]))
        raw = struct.unpack('h', i2c.readfrom(FUEL_GAUGE, 2))[0]
        return abs(raw * 0.00390625)

    def _pulse_reset(self):
        self.reset.value(0)
        self.clock.sleep(100)
        self.reset.value(1)
        self.clock.sleep(100)

    def listen_after_reset(self, ms):
        """Reset the body and count the bytes it sends on its own."""
        from arduino_alvik.uart import uart
        uart.read(uart.any())
        self.boot0.value(0)
        self._pulse_reset()
        count = 0
        first = bytearray()
        start = self.clock.now()
        while self.clock.since(start) < ms:
            waiting = uart.any()
            if waiting:
                got = uart.read(waiting)
                count += len(got)
                if len(first) < KEEP_BYTES:
                    first.extend(got[:KEEP_BYTES - len(first)])
            else:
                self.clock.sleep(10)
        return count, bytes(first)

    def handshake(self, ack_ms, fw_ms):
        """begin()'s own steps, in begin()'s order, with time limits."""
        from arduino_alvik import ArduinoAlvik
        alvik = ArduinoAlvik()
        alvik._begin_update_thread()
        self.clock.sleep(100)
        alvik._reset_hw()
        alvik._flush_uart()
        self.clock.sleep(1000)          # begin() shows its snake here
        alvik._waiting_ack = 0x00
        got_ack = wait_for(lambda: alvik._last_ack == 0x00, ack_ms,
                           self.clock)
        alvik._waiting_ack = None
        fw = None
        if got_ack and wait_for(
                lambda: alvik._fw_version != [None, None, None], fw_ms,
                self.clock):
            fw = list(alvik._fw_version)
        battery = None
        if got_ack and wait_for(lambda: alvik._battery_perc is not None,
                                BATTERY_MS, self.clock):
            battery = alvik.get_battery_charge()
        required = list(alvik._required_fw_version)
        alvik.stop()
        self.clock.sleep(300)
        return got_ack, fw, required, battery

    def loader(self, ms):
        """Start the body chip's built-in loader and send it 0x7F."""
        from machine import UART
        uart = UART(UART_ID, baudrate=115200, bits=8, parity=0, stop=1,
                    tx=UART_TX, rx=UART_RX)
        try:
            self.boot0.value(1)
            self._pulse_reset()
            self.clock.sleep(400)
            uart.read(uart.any())
            uart.write(b'\x7f')
            return read_reply(lambda: uart.read(1), ms, self.clock)
        finally:
            self.boot0.value(0)
            self._pulse_reset()


def run(hw, clock, say=print):
    """Every check, in order. Returns what was found."""
    r = {}

    say("1. Does the body say it is on? (A6)")
    highs = 0
    for _ in range(ON_SAMPLES):
        if hw.robot_on():
            highs += 1
        clock.sleep(ON_SAMPLE_MS)
    r["on_highs"] = highs
    say("   high %d of %d times" % (highs, ON_SAMPLES))

    say("2. I2C lines at rest (both should be 1)")
    sda, scl = hw.bus_levels()
    say("   SDA %d  SCL %d" % (sda, scl))
    if scl and not sda:
        say("   SDA is low. Sending nine clocks to free it.")
        hw.unstick_bus()
        sda, scl = hw.bus_levels()
        say("   SDA %d  SCL %d" % (sda, scl))
    r["sda"], r["scl"] = sda, scl

    # Any I2C transfer waits on the clock line. Held low, it waits forever.
    r["bus_stuck"] = not (sda and scl)
    r["found"] = None
    r["battery"] = None
    if r["bus_stuck"]:
        say("3. I2C scan skipped: a line is held low.")
        say("4. Battery skipped: with the body off it is read over I2C.")
    else:
        say("3. I2C scan")
        try:
            r["found"] = hw.scan()
        except OSError as e:
            say("   failed: %s" % e)
        for addr in r["found"] or []:
            say("   0x%02X  %s" % (addr, KNOWN_I2C.get(addr, "unknown")))
        if r["found"] == []:
            say("   nothing answered")

        if highs:
            say("4. Battery: read in step 6, from the body.")
        else:
            say("4. Battery")
            try:
                r["battery"] = hw.battery_percent()
                say("   %d%%" % r["battery"])
            except OSError as e:
                say("   could not read: %s" % e)

    r["heard"] = None
    r["ack"] = None
    r["loader"] = None
    if highs == 0:
        say("5. Skipped: the body is not on.")
        return r

    say("5. Reset the body and listen for %d s" % (LISTEN_MS // 1000))
    count, first = hw.listen_after_reset(LISTEN_MS)
    r["heard"] = count
    say("   %d bytes" % count)
    if first:
        say("   first: " + " ".join("%02X" % b for b in first))

    say("6. begin()'s handshake, with a time limit")
    got_ack, fw, required, battery = hw.handshake(ACK_MS, FW_MS)
    r["ack"], r["fw"], r["required"] = got_ack, fw, required
    say("   ack: %s" % ("yes" if got_ack else "NO"))
    if got_ack:
        say("   firmware: %s  needed: %s" % (fw, required))
        r["battery"] = battery
        if battery is None:
            say("   battery: not reported")
        else:
            say("   battery: %d%%" % battery)
        return r

    say("7. The body chip's built-in loader")
    reply = hw.loader(LOADER_MS)
    r["loader"] = reply
    if reply is None:
        say("   no answer")
    else:
        say("   answered 0x%02X" % reply)
    say("   Press Stop/Restart in Thonny before running anything else.")
    return r


def verdict(r):
    """(answer, extras): one key from ANSWERS and a list from EXTRAS."""
    extras = []
    if not r["scl"]:
        extras.append("SCL_LOW")
    elif not r["sda"]:
        extras.append("SDA_LOW")
    if r["bus_stuck"]:
        pass
    elif r["found"] is None:
        extras.append("SCAN_FAILED")
    elif FUEL_GAUGE not in r["found"] and r["on_highs"] == 0:
        extras.append("NO_GAUGE")
    battery = r["battery"]
    low = battery is not None and battery < FLAT_BATTERY

    if r["on_highs"] == 0:
        return ("OFF_FLAT" if low else "OFF"), extras
    if low:
        extras.append("LOW_BATTERY")
    if r["on_highs"] < ON_SAMPLES:
        return "FLICKER", extras
    if not r["ack"]:
        if r["loader"] is not None or r["heard"]:
            return "BODY_SILENT", extras
        return "NO_BODY", extras
    if r["fw"] is None:
        return "NO_FW_VERSION", extras
    if r["fw"] != r["required"]:
        return "OLD_FW", extras
    return "OK", extras


def report(r, say=print):
    answer, extras = verdict(r)
    say("")
    say("VERDICT: " + ANSWERS[answer])
    for key in extras:
        say("ALSO: " + EXTRAS[key])
    return answer, extras


def main():
    clock = Clock()
    print("Alvik doctor V04")
    report(run(RealHardware(clock), clock))


if __name__ == "__main__":
    main()
