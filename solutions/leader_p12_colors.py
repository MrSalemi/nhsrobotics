"""Project 12: Follow the Leader -- LEADER (teacher desk robot).

Version: V01

Run this on one or two desk robots. Each robot broadcasts a random color
name every INTERVAL_MS milliseconds and lights its own Alvik LEDs to match.
It never sends the same color twice in a row so students can see every
update clearly.

Cancel stops the robot.
"""

import random
import time

from arduino_alvik import ArduinoAlvik

from nhs_robotics import SuperBot

# GIVEN: how long between color changes, in milliseconds.
# Long enough for the FLEX move-and-back sequence to finish before the
# next command arrives.
INTERVAL_MS = 4000

# GIVEN: the six colors the Alvik RGB LEDs can mix.
COLORS = (
    ("RED", (1, 0, 0)),
    ("GREEN", (0, 1, 0)),
    ("BLUE", (0, 0, 1)),
    ("YELLOW", (1, 1, 0)),
    ("CYAN", (0, 1, 1)),
    ("MAGENTA", (1, 0, 1)),
)

alvik = ArduinoAlvik()
alvik.begin()
sb = SuperBot(alvik)
sb.start_radio()

me = sb.get_bot_number()
last_index = -1
last_sent_at = None

try:
    while True:
        if sb.held('cancel'):
            sb.update_display("LEADER: Bot " + str(me), "Stopped.")
            break

        now = time.ticks_ms()
        if last_sent_at is None or time.ticks_diff(now, last_sent_at) >= INTERVAL_MS:
            index = random.randint(0, len(COLORS) - 1)
            while index == last_index:
                index = random.randint(0, len(COLORS) - 1)
            last_index = index
            name, rgb = COLORS[index]
            sb.light_both_leds(rgb[0], rgb[1], rgb[2])
            sb.update_display("LEADER: Bot " + str(me), name, "Cancel to stop")
            sb.broadcast(name)
            last_sent_at = now

        time.sleep_ms(20)

finally:
    sb.light_both_leds(0, 0, 0)
    alvik.stop()
