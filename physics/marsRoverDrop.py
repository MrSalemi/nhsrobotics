# V15
# Physics Lab 05.06 Mars Rover Drop -- uses the external Qwiic BMA400
# accelerometer (+/-16 G, 800 Hz, 1 KB FIFO). Never uses the built-in IMU.
from arduino_alvik import ArduinoAlvik
from nhs_robotics import OLED, BMA400
from time import sleep_ms, ticks_ms, ticks_diff
import math

# --- CONFIGURATION ---
# Mass of the Alvik Robot (kg)
ROBOT_MASS = 0.20

# Earth Gravity (m/s^2) - Matches g = 10 m/s^2 on the Lab 05.06 sheet
GRAVITY_EARTH = 10.0

# Mars Gravity (m/s^2) - Used for Mars Eq Calc
GRAVITY_MARS = 3.71

# Structural Limit in Gs (Earth Gs)
# 15.0 G sits just below the +/-16 G clip ceiling so clipped drops are FAIL.
STRUCTURAL_INTEGRITY_LIMIT = 15.0

# Calculate the Safety Limit in Newtons (The Target)
# F = m * a -> 0.20 * (15.0 * 10.0) = 30.0 N
SAFE_FORCE_NEWTONS = ROBOT_MASS * (STRUCTURAL_INTEGRITY_LIMIT * GRAVITY_EARTH)

# Threshold to detect touchdown (in Gs); high enough to ignore hand release
TOUCHDOWN_TRIGGER = 3.5

# Hardware FIFO capture timing (unbroken 800 Hz samples inside the BMA400)
POST_TRIGGER_WAIT_MS = 60
DRAIN_PASSES = 6
DRAIN_INTERVAL_MS = 40
CLIP_G = 15.8
FREE_FALL_G = 0.35
SAMPLE_S = 1.0 / 800.0


class MarsRover:
    def __init__(self):
        self.alvik = ArduinoAlvik()
        self.alvik.begin()

        # OLED.__init__ swallows I2C errors and leaves display=None
        try:
            self.oled = OLED()
            self.oled_active = self.oled.display is not None
            i2c_bus = self.oled.i2c
        except Exception as e:
            print(f"OLED Error: {e}")
            self.oled = None
            self.oled_active = False
            i2c_bus = None

        # External Qwiic BMA400 (required; no fallback to built-in IMU)
        try:
            self.bma = BMA400(i2c_driver=i2c_bus)
            self.bma.enable_fifo()
            self.bma_active = True
        except Exception as e:
            print(f"BMA400 Error: {e}")
            self.bma = None
            self.bma_active = False
            self.update_display("NO BMA400", "Check Qwiic cable")
            self.set_color(1, 0, 0)
            return

        sleep_ms(1000)
        print("Mars Rover Landing System Ready (BMA400 FIFO, +/-16g, 800 Hz).")
        self.update_display("SYSTEM READY", "Awaiting Launch")

    def update_display(self, line1, line2, line3=""):
        """Helper to write 3 lines of text to the OLED."""
        if not self.oled_active:
            return

        self.oled.display.fill(0)
        self.oled.display.text(line1, 0, 0)
        self.oled.display.text(line2, 0, 10)
        self.oled.display.text(line3, 0, 20)
        self.oled.display.show()

    def draw_skull(self):
        """Draws a pixel-art skull on the right side of the screen."""
        if not self.oled_active:
            return

        start_x = 110
        start_y = 5

        d = self.oled.display
        d.fill_rect(start_x + 2, start_y, 10, 8, 1)     # Cranium
        d.fill_rect(start_x, start_y + 3, 14, 5, 1)     # Wide part
        d.fill_rect(start_x + 3, start_y + 8, 8, 5, 1)  # Jaw

        # Eyes
        d.fill_rect(start_x + 2, start_y + 3, 3, 3, 0)
        d.fill_rect(start_x + 9, start_y + 3, 3, 3, 0)

        # Nose
        d.line(start_x + 7, start_y + 7, start_x + 6, start_y + 9, 0)
        d.line(start_x + 7, start_y + 7, start_x + 8, start_y + 9, 0)

        # Teeth
        d.line(start_x + 5, start_y + 10, start_x + 5, start_y + 12, 0)
        d.line(start_x + 7, start_y + 10, start_x + 7, start_y + 12, 0)
        d.line(start_x + 9, start_y + 10, start_x + 9, start_y + 12, 0)

        d.show()

    def get_g_force(self):
        """Reads BMA400 and calculates total G-force magnitude."""
        return self.bma.read_magnitude_g()

    def set_color(self, r, g, b):
        """Helper to set both LEDs using 0 or 1."""
        self.alvik.left_led.set_color(r, g, b)
        self.alvik.right_led.set_color(r, g, b)

    def wait_for_descent(self):
        """State 1: Blinking Blue, waiting for touchdown."""
        print("Awaiting descent...")
        self.update_display("STATUS: ARMED", "Drop when ready")
        self.bma.flush_fifo()

        last_blink = 0
        led_on = False
        fall_start_ms = None

        while True:
            if self.alvik.get_touch_cancel():
                return None

            now = ticks_ms()
            if ticks_diff(now, last_blink) > 500:
                if led_on:
                    self.set_color(0, 0, 0)
                else:
                    self.set_color(0, 0, 1)  # Blue (Armed)
                led_on = not led_on
                last_blink = now

            current_g = self.get_g_force()
            if current_g < FREE_FALL_G:
                if fall_start_ms is None:
                    fall_start_ms = now
            elif current_g > 0.7 and current_g <= TOUCHDOWN_TRIGGER:
                fall_start_ms = None

            if current_g > TOUCHDOWN_TRIGGER:
                timer_fall_ms = (
                    ticks_diff(now, fall_start_ms)
                    if fall_start_ms is not None
                    else 0.0
                )
                return self.measure_impact(current_g, timer_fall_ms)

            sleep_ms(2)

    def measure_impact(self, initial_g, timer_fall_ms=0.0):
        """State 2: Touchdown detected. Drain BMA400 FIFO for peak force."""
        print("Touchdown detected! Reading BMA400 FIFO...")
        self.set_color(1, 0, 1)  # Purple during capture
        # No OLED write here: full-screen I2C blocks during impact.

        sleep_ms(POST_TRIGGER_WAIT_MS)
        chunks = [self.bma.read_fifo_bytes()]
        for _ in range(DRAIN_PASSES):
            sleep_ms(DRAIN_INTERVAL_MS)
            raw = self.bma.read_fifo_bytes()
            if raw:
                chunks.append(raw)

        max_g_seen = initial_g
        clipped = False
        frames = []

        for chunk in chunks:
            for axes in self.bma.parse_fifo_g(chunk):
                frames.append(axes)

        fifo_max_g = -1.0
        peak_idx = 0
        for i, (ax, ay, az) in enumerate(frames):
            g = math.sqrt(ax * ax + ay * ay + az * az)
            if g > fifo_max_g:
                fifo_max_g = g
                peak_idx = i
            if g > max_g_seen:
                max_g_seen = g
            if abs(ax) >= CLIP_G or abs(ay) >= CLIP_G or abs(az) >= CLIP_G:
                clipped = True

        drop_m, fall_ms = self._estimate_drop_height(
            frames, peak_idx, timer_fall_ms
        )
        self._print_waveform(frames, peak_idx)
        return max_g_seen, clipped, len(frames), drop_m, fall_ms

    def _estimate_drop_height(self, frames, peak_idx, timer_fall_ms=0.0):
        """Estimate drop height from contiguous ~0 G frames before impact."""
        fall_ms = 0.0
        if frames:
            end_idx = None
            for i in range(peak_idx, -1, -1):
                x, y, z = frames[i]
                if math.sqrt(x * x + y * y + z * z) < FREE_FALL_G:
                    end_idx = i
                    break
            if end_idx is not None:
                # Walk backward across the continuous free-fall run only;
                # allow a 1-sample wobble, never bridge a real 1 G pause.
                start_idx = end_idx
                blips = 0
                i = end_idx - 1
                while i >= 0:
                    x, y, z = frames[i]
                    if math.sqrt(x * x + y * y + z * z) < FREE_FALL_G:
                        start_idx = i
                        blips = 0
                    else:
                        blips += 1
                        if blips > 1:
                            break
                    i -= 1

                if start_idx > 0:
                    fall_ms = (end_idx - start_idx + 1) * SAMPLE_S * 1000.0
                elif timer_fall_ms > 0:
                    fall_ms = timer_fall_ms
                else:
                    fall_ms = (end_idx - start_idx + 1) * SAMPLE_S * 1000.0

        if fall_ms <= 0 and timer_fall_ms > 0:
            fall_ms = timer_fall_ms
        if fall_ms <= 0:
            return 0.0, 0.0

        fall_s = fall_ms / 1000.0
        drop_m = 0.5 * GRAVITY_EARTH * fall_s * fall_s
        return drop_m, fall_ms

    def _print_waveform(self, frames, peak_idx):
        """Print ~50 ms around the peak to the console for debugging."""
        if not frames:
            return
        lo = max(0, peak_idx - 10)
        hi = min(len(frames), peak_idx + 30)
        print("  t_ms     ax     ay     az    mag")
        for i in range(lo, hi):
            x, y, z = frames[i]
            m = math.sqrt(x * x + y * y + z * z)
            mark = " <-PEAK" if i == peak_idx else ""
            print(
                "  %4.1f  %5.2f  %5.2f  %5.2f  %5.2f%s"
                % (i * 1.25, x, y, z, m, mark)
            )

    def show_mission_status(
        self, peak_g, clipped=False, samples=0, drop_m=0.0, fall_ms=0.0
    ):
        """State 3 & 4: Display Mission Status and wait for reset."""
        acceleration_ms2 = peak_g * GRAVITY_EARTH
        force_newtons = ROBOT_MASS * acceleration_ms2

        weight_on_mars = ROBOT_MASS * GRAVITY_MARS
        mars_gs = force_newtons / weight_on_mars

        drop_cm = drop_m * 100.0
        flag = " [CLIPPED]" if clipped else ""
        if fall_ms > 0:
            print(
                "Fall:   %.1f ms -> h = %.3f m (%.1f cm)"
                % (fall_ms, drop_m, drop_cm)
            )
        else:
            print("Fall:   no free fall detected")
        print(f"Impact: {peak_g:.2f} G (Earth), n={samples}{flag}")
        print(f"Force:  {force_newtons:.2f} N")
        print(f"Mars Eq:{mars_gs:.2f} G")

        # Compare rounded 1-decimal values so OLED matches SAFE/FAIL.
        # Any clipped sample is also guaranteed FAIL.
        survived = (not clipped) and (
            round(force_newtons, 1) < round(SAFE_FORCE_NEWTONS, 1)
        )
        status_text = "STATUS: SAFE" if survived else "STATUS: FAIL"

        # Line 1: Peak: 22.3 N   (fits left of skull at x=110)
        # Line 2: 5.0cm <30N     (or Limit: 30.0 N if no free fall)
        # Line 3: STATUS: SAFE (or FAIL)
        if fall_ms > 0:
            line2 = f"{drop_cm:.1f}cm <{SAFE_FORCE_NEWTONS:.0f}N"
        else:
            line2 = f"Limit: {SAFE_FORCE_NEWTONS:.1f} N"
        self.update_display(
            f"Peak: {force_newtons:.1f} N",
            line2,
            status_text,
        )

        if not survived:
            self.draw_skull()

        if survived:
            print("Mission Status: SUCCESS. Rover operational.")
        else:
            print("Mission Status: FAILURE. Critical structural damage.")

        last_blink = ticks_ms()
        led_on = True
        if survived:
            self.set_color(0, 1, 0)  # Green
        else:
            self.set_color(1, 0, 0)  # Red

        while True:
            now = ticks_ms()
            if ticks_diff(now, last_blink) >= 300:
                led_on = not led_on
                if not led_on:
                    self.set_color(0, 0, 0)
                elif survived:
                    self.set_color(0, 1, 0)
                else:
                    self.set_color(1, 0, 0)
                last_blink = now

            if self.alvik.get_touch_cancel():
                return False

            if self.alvik.get_touch_ok():
                print("Rebooting Landing Systems...")
                self.update_display("REBOOTING...", "Please wait")
                while self.alvik.get_touch_ok():
                    sleep_ms(20)
                return True

            sleep_ms(20)

    def run(self):
        if not self.bma_active:
            sleep_ms(2000)
            return

        while True:
            result = self.wait_for_descent()
            if result is None:
                break
            peak_g, clipped, samples, drop_m, fall_ms = result
            if not self.show_mission_status(
                peak_g, clipped, samples, drop_m, fall_ms
            ):
                break


# Main Execution
rover = None
try:
    rover = MarsRover()
    rover.run()
except KeyboardInterrupt:
    print("Mission Control aborted sequence.")
except Exception as e:
    print(f"System Error: {e}")
    if rover:
        rover.update_display("SYSTEM ERROR", "Check Console")
finally:
    if rover is not None:
        rover.alvik.left_led.set_color(0, 0, 0)
        rover.alvik.right_led.set_color(0, 0, 0)
        rover.alvik.stop()
    print("Telemetry closed.")
