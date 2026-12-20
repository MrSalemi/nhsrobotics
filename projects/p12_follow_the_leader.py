# Project 12: Follow the Leader
# Version: V01
#
# GOAL: Listen to radio broadcasts, lock onto one leader robot by its bot
# number, and hold your LEDs on the color your leader calls out.
#
# Everything is given except the code inside the loop that reads the radio,
# filters to your leader, and sets the lights. Write all three steps in
# one place, where it says YOUR CODE.
#
# SAVE YOUR COPY FIRST: In Thonny, use File > Save As, pick the Alvik
# (MicroPython device), and save this file as /workspace/p12.py. From
# now on, open and edit THAT copy -- files outside /workspace get
# overwritten whenever the projects are updated.
#
# FLEX (the A+): make RED, YELLOW, GREEN and BLUE do a short out-and-back
# move (5 cm forward/back, 45 deg left/right). The guide says what it does.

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

        # ===== YOUR CODE =====
        # Replace pass with your code for all three WORKs:
        #   WORK 1: check sb.receive() and show sender and text on the OLED.
        #   WORK 2: only react when sender == leader.
        #   WORK 3: set sb.light_both_leds() for all six colors and hold it.
        pass

        # GIVEN: a moment for the robot to breathe.
        time.sleep_ms(20)

finally:
    sb.light_both_leds(0, 0, 0)
    alvik.stop()
