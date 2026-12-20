"""Project 12: Follow the Leader -- SOLUTION.

Version: V01

Teacher copy. Students never see it.

The follower picks a leader bot number with sb.choose_bot("Follow"), listens
with sb.receive(), ignores every broadcast whose sender is not that leader,
shows the leader and color on the OLED, and holds both Alvik LEDs on the
matching color.

FLEX moves RED forward/back, YELLOW back/forward, GREEN left/back, and
BLUE right/back using MOVE_CM and TURN_DEG.

The scaffold is this file with WORK 1-3 and FLEX taken out.
"""

import time

from arduino_alvik import ArduinoAlvik

from nhs_robotics import SuperBot

# GIVEN: the robot and the suit.
alvik = ArduinoAlvik()
alvik.begin()
sb = SuperBot(alvik)

# GIVEN: turn the radio on once at the start. From now on, every
# broadcast from any robot is kept until sb.receive() asks for it.
sb.start_radio()

# GIVEN: the six color names the leader broadcasts.
RED = "RED"
GREEN = "GREEN"
BLUE = "BLUE"
YELLOW = "YELLOW"
CYAN = "CYAN"
MAGENTA = "MAGENTA"

# GIVEN: distances and angles for the FLEX out-and-back moves.
MOVE_CM = 5
TURN_DEG = 45

# HOW TO CHECK THE RADIO: sb.receive() never waits. It returns
# (sender, text) when a message is waiting, or None if nothing arrived.
#
# message = sb.receive()
# if message is not None:
#     sender, text = message
#
# HOW TO FILTER TO YOUR LEADER:
#
# if sender == leader:
#     sb.update_display("Bot " + str(sender), text)
#
# HOW TO MOVE AND RETURN (FLEX): blocking moves are fine here because the
# leader waits 4 seconds between colors.
#
# alvik.move(MOVE_CM)
# alvik.move(-MOVE_CM)
# alvik.rotate(TURN_DEG)
# alvik.rotate(-TURN_DEG)

try:
    # GIVEN: pick which leader bot number to follow. Cancel returns None
    # and ends the program. Old broadcasts received while choosing are
    # thrown away automatically.
    leader = sb.choose_bot("Follow")

    # GIVEN: show who this robot is following before the loop starts.
    if leader is not None:
        sb.update_display("Following Bot " + str(leader), "Waiting...")

    while leader is not None:

        # GIVEN: Cancel stops the robot.
        if sb.held('cancel'):
            sb.update_display("Stopped.")
            break

        # WORK 1: hear broadcasts from the radio.
        message = sb.receive()
        if message is not None:
            sender, text = message

            # WORK 2: ignore every robot except your chosen leader.
            if sender == leader:
                sb.update_display("Bot " + str(sender), text)

                # WORK 3: match all six colors and hold until the next one.
                if text == RED:
                    sb.light_both_leds(1, 0, 0)
                    # FLEX: forward and back.
                    alvik.move(MOVE_CM)
                    alvik.move(-MOVE_CM)
                elif text == GREEN:
                    sb.light_both_leds(0, 1, 0)
                    # FLEX: left and back.
                    alvik.rotate(TURN_DEG)
                    alvik.rotate(-TURN_DEG)
                elif text == BLUE:
                    sb.light_both_leds(0, 0, 1)
                    # FLEX: right and back.
                    alvik.rotate(-TURN_DEG)
                    alvik.rotate(TURN_DEG)
                elif text == YELLOW:
                    sb.light_both_leds(1, 1, 0)
                    # FLEX: back and forward.
                    alvik.move(-MOVE_CM)
                    alvik.move(MOVE_CM)
                elif text == CYAN:
                    sb.light_both_leds(0, 1, 1)
                elif text == MAGENTA:
                    sb.light_both_leds(1, 0, 1)

        # GIVEN: a moment for the robot to breathe.
        time.sleep_ms(20)

finally:
    sb.light_both_leds(0, 0, 0)
    alvik.stop()
