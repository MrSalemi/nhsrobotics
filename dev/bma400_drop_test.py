# bma400_drop_test.py -- V05
# Standalone BMA400 FIFO drop-calibration script for Physics Lab 05.06.
# Uses the BMA400's 1 KB on-chip FIFO at 800 Hz (immune to MicroPython pauses).
# Never reads the built-in IMU.
from arduino_alvik import ArduinoAlvik
from nhs_robotics import OLED, BMA400
from time import sleep_ms, ticks_ms, ticks_diff
import math

# --- CONFIGURATION ---
ROBOT_MASS = 0.20
GRAVITY_EARTH = 10.0
TRIGGER_G = 3.5
POST_TRIGGER_WAIT_MS = 60
DRAIN_PASSES = 6
DRAIN_INTERVAL_MS = 40
CLIP_G = 15.8


def set_color(alvik, r, g, b):
    alvik.left_led.set_color(r, g, b)
    alvik.right_led.set_color(r, g, b)


def mag_g(axes):
    ax, ay, az = axes
    return math.sqrt(ax * ax + ay * ay + az * az)


def is_clipped(axes):
    ax, ay, az = axes
    return abs(ax) >= CLIP_G or abs(ay) >= CLIP_G or abs(az) >= CLIP_G


def show_lines(oled, line1, line2="", line3=""):
    if oled.display is not None:
        oled.show_lines(line1, line2, line3)


def print_baseline(bma):
    sx = sy = sz = sm = 0.0
    count = 10
    for _ in range(count):
        ax, ay, az = bma.read_g()
        sx += ax
        sy += ay
        sz += az
        sm += math.sqrt(ax * ax + ay * ay + az * az)
        sleep_ms(10)
    print(
        "Rest: %.2f G (%.2f, %.2f, %.2f)"
        % (sm / count, sx / count, sy / count, sz / count)
    )
    bma.flush_fifo()
    sleep_ms(10)
    raw = bma.read_fifo_bytes(21)
    frames = bma.parse_fifo_g(raw)
    if frames:
        fx, fy, fz = frames[0]
        print("FIFO rest check: %.2f G (%.2f, %.2f, %.2f) [hex: %s]" % (
            mag_g(frames[0]), fx, fy, fz, raw[:7].hex()
        ))


def wait_for_drop(alvik, oled, bma, drop_num):
    show_lines(
        oled,
        f"DROP #{drop_num} ARMED",
        f"Trig: {TRIGGER_G:.1f}G FIFO",
        "Cancel to quit",
    )
    bma.flush_fifo()
    last_blink = 0
    led_on = False

    while True:
        if alvik.get_touch_cancel():
            return False

        now = ticks_ms()
        if ticks_diff(now, last_blink) >= 500:
            if led_on:
                set_color(alvik, 0, 0, 0)
            else:
                set_color(alvik, 0, 0, 1)
            led_on = not led_on
            last_blink = now

        if bma.read_magnitude_g() > TRIGGER_G:
            return True

        sleep_ms(2)


def capture_fifo(alvik, bma):
    # Hardware FIFO buffers ~146 unbroken 800 Hz samples (~182 ms) on-chip.
    # Waiting 60 ms keeps ~120 ms before trigger and ~60 ms after trigger.
    set_color(alvik, 1, 0, 1)
    sleep_ms(POST_TRIGGER_WAIT_MS)
    chunks = [bma.read_fifo_bytes()]
    for _ in range(DRAIN_PASSES):
        sleep_ms(DRAIN_INTERVAL_MS)
        raw = bma.read_fifo_bytes()
        if raw:
            chunks.append(raw)

    samples = []
    first_hdr = None
    for chunk in chunks:
        if first_hdr is None and len(chunk) > 0:
            first_hdr = chunk[0]
        samples.extend(bma.parse_fifo_g(chunk))
    return samples, first_hdr


def analyze_and_show(alvik, oled, drop_num, samples, first_hdr):
    n = len(samples)
    if n == 0:
        hdr_txt = hex(first_hdr) if first_hdr is not None else "none"
        print(
            f"Drop #{drop_num} | 0 FIFO frames parsed (first byte: {hdr_txt})"
        )
        show_lines(
            oled, f"#{drop_num} NO FRAMES", f"hdr:{hdr_txt}", "OK=next X=quit"
        )
        set_color(alvik, 1, 0, 0)
        return _wait_ok_or_cancel(alvik)

    peak_g = -1.0
    peak_idx = 0
    clipped = False
    first_above = None
    last_above = None

    for i in range(n):
        axes = samples[i]
        g = mag_g(axes)
        if g > peak_g:
            peak_g = g
            peak_idx = i
        if is_clipped(axes):
            clipped = True
        if g > 2.0:
            if first_above is None:
                first_above = i
            last_above = i

    ax, ay, az = samples[peak_idx]
    force_n = ROBOT_MASS * peak_g * GRAVITY_EARTH
    if first_above is not None and last_above is not None:
        dt_ms = int((last_above - first_above + 1) * 1.25)
    else:
        dt_ms = 0

    flag = " [CLIPPED]" if clipped else ""
    hdr_txt = hex(first_hdr) if first_hdr is not None else "none"
    print(
        "Drop #%d | Peak: %.2f G (%.2f N) | Axes: (%.2f, %.2f, %.2f)"
        " | dt>2G: %d ms | n: %d (FIFO, hdr=%s)%s"
        % (drop_num, peak_g, force_n, ax, ay, az, dt_ms, n, hdr_txt, flag)
    )

    lo = max(0, peak_idx - 10)
    hi = min(n, peak_idx + 30)
    print("  t_ms     ax     ay     az    mag")
    for i in range(lo, hi):
        x, y, z = samples[i]
        m = math.sqrt(x * x + y * y + z * z)
        mark = " <-PEAK" if i == peak_idx else ""
        print(
            "  %4.1f  %5.2f  %5.2f  %5.2f  %5.2f%s"
            % (i * 1.25, x, y, z, m, mark)
        )

    bang = "!" if clipped else ""
    show_lines(
        oled,
        f"#{drop_num} {force_n:.1f}N {peak_g:.1f}G{bang}",
        f"dt:{dt_ms}ms n:{n}",
        "OK=next X=quit",
    )

    if clipped:
        set_color(alvik, 1, 1, 0)
    else:
        set_color(alvik, 0, 1, 0)

    return _wait_ok_or_cancel(alvik)


def _wait_ok_or_cancel(alvik):
    while True:
        if alvik.get_touch_cancel():
            return False
        if alvik.get_touch_ok():
            while alvik.get_touch_ok():
                sleep_ms(20)
            return True
        sleep_ms(20)


def main():
    alvik = ArduinoAlvik()
    alvik.begin()
    oled = OLED()

    try:
        try:
            bma = BMA400(i2c_driver=oled.i2c)
            bma.enable_fifo()
        except Exception as e:
            print(f"BMA400 Error: {e}")
            show_lines(oled, "NO BMA400", "Check Qwiic cable")
            set_color(alvik, 1, 0, 0)
            sleep_ms(2000)
            return

        print(
            "BMA400 FIFO drop test V05 ready (addr=0x%02x, +/-%dg, %d Hz)."
            % (bma.address, bma.range_g, bma.odr_hz)
        )
        print_baseline(bma)

        drop_num = 1
        while True:
            if not wait_for_drop(alvik, oled, bma, drop_num):
                break
            samples, first_hdr = capture_fifo(alvik, bma)
            if not analyze_and_show(alvik, oled, drop_num, samples, first_hdr):
                break
            drop_num += 1
    except KeyboardInterrupt:
        print("Drop test aborted.")
    finally:
        set_color(alvik, 0, 0, 0)
        alvik.stop()
        print("Drop test closed.")


main()
