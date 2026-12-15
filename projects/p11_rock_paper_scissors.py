# Project 11: Rock Paper Scissors
# Version: V03
#
# GOAL: Two robots play Rock Paper Scissors over the radio, round after
# round, and keep score on the screen.
#
# Everything is given except the state machine: the three branches
# that decide what the robot does on each pass of the loop. You write
# them in one place, inside the loop, where it says YOUR STATE MACHINE.
#
# SAVE YOUR COPY FIRST: In Thonny, use File > Save As, pick the Alvik
# (MicroPython device), and save this file as /workspace/p11.py. From
# now on, open and edit THAT copy -- files outside /workspace get
# overwritten whenever the projects are updated.
#
# FLEX (the A+): first to three wins the match. The guide says what it
# does.

import time

from arduino_alvik import ArduinoAlvik

from nhs_robotics import SuperBot

# GIVEN: the robot and the suit.
alvik = ArduinoAlvik()
alvik.begin()
sb = SuperBot(alvik)

# GIVEN: the radio, turned on first thing. From now on, anything the
# other robot sends is kept until sb.receive() asks for it, even if
# this robot is still choosing its opponent.
sb.start_radio()

# GIVEN: how long the result stays on the screen, in milliseconds.
# Change it if you like.
SHOW_MS = 3000

# GIVEN: the three picks, and the message that ends the game.
ROCK = "ROCK"
PAPER = "PAPER"
SCISSORS = "SCISSORS"
QUIT = "QUIT"

# GIVEN: the three states, spelled once each.
PICKING = "PICKING"
WAITING = "WAITING"
SHOWING = "SHOWING"

# GIVEN: the three results, as the screen shows them.
WIN = "YOU WIN"
LOSE = "YOU LOSE"
TIE = "TIE"


# HOW TO READ A PAD ONCE: sb.held('left') is True the whole time the
# pad is touched. sb.pressed('left') is True only once per touch, which
# is what you want for a pick: one touch, one pick.
#
# if sb.pressed('left'):
#     my_pick = ROCK
#
# HOW TO SEND: sb.send() sends a string to one robot, by its bot
# number. It returns True once that robot's radio has it. It keeps
# trying for 2 seconds, then returns False: the other robot is switched
# off or out of range.
#
# message = make_pick_message(round_number, my_pick)
# if not sb.send(opponent, message):
#     # The other robot is gone. Say so on the screen, then break.


# GIVEN: pick the robot to play against.
def choose_opponent(me, others):
    """Return the bot number chosen with Up, Down and OK, or None.

    Up and Down step through the other robots' numbers. OK picks the one
    on the screen. Cancel gives None.
    """
    index = 0
    shown = -1
    while True:
        # Write the screen only when the number on it changes.
        if index != shown:
            sb.update_display("I am Bot " + str(me),
                              "Play Bot " + str(others[index]) + "?",
                              "Up/Down, then OK")
            shown = index

        if sb.pressed('ok'):
            return others[index]
        if sb.pressed('cancel'):
            return None
        if sb.pressed('up'):
            index = index + 1
            if index == len(others):
                index = 0
        if sb.pressed('down'):
            index = index - 1
            if index < 0:
                index = len(others) - 1
        time.sleep_ms(20)


# GIVEN: build a pick message.
def make_pick_message(round_number, pick):
    """Return a pick message, like 3 and ROCK making '3 ROCK'."""
    return str(round_number) + " " + pick


# GIVEN: take a pick message apart.
def read_pick_message(text):
    """Return the round and the pick: '3 ROCK' gives 3 and ROCK."""
    round_text, pick = text.split()
    return int(round_text), pick


# GIVEN: the score, for the top line of the screen.
def score_line(my_wins, their_wins, opponent):
    """Return the score as one line, like 'Me 2 Bot 7: 1'."""
    return ("Me " + str(my_wins) + " Bot " + str(opponent) + ": "
            + str(their_wins))


# GIVEN: the rules.
def who_won(my_pick, their_pick):
    """Return WIN, LOSE or TIE, for this robot."""
    if my_pick == their_pick:
        return TIE
    if my_pick == ROCK and their_pick == SCISSORS:
        return WIN
    if my_pick == PAPER and their_pick == ROCK:
        return WIN
    if my_pick == SCISSORS and their_pick == PAPER:
        return WIN
    return LOSE


# GIVEN: the game so far.
my_wins = 0
their_wins = 0
round_number = 1
my_pick = None
their_pick = None

# GIVEN: this round's result, and when it went up on the screen.
result = TIE
shown_at = 0

try:
    # GIVEN: a robot that is not registered cannot play.
    me = sb.get_bot_number()
    if me is None:
        sb.update_display("Not registered.", "Bring me to", "Mr. Salemi.")
        opponent = None
    else:
        # GIVEN: pick the opponent. Cancel here just ends the program.
        opponent = choose_opponent(me, sb.get_other_bots())

    # GIVEN: only a robot with an opponent starts the game, so the
    # "Not registered." screen stays up.
    if opponent is not None:
        # GIVEN: the first state, and its screen.
        current_state = PICKING
        sb.update_display(score_line(my_wins, their_wins, opponent),
                          current_state, "Round " + str(round_number))

    while opponent is not None:

        # GIVEN: Cancel ends the game, and tells the other robot.
        if sb.held('cancel'):
            sb.send(opponent, QUIT)
            sb.update_display(score_line(my_wins, their_wins, opponent),
                              "You quit.")
            break

        # GIVEN: listen for the other robot, every pass, whatever the
        # state, so nothing it sends is missed. Messages from any other
        # robot are skipped.
        #
        # Stuck waiting? Look at line 3 on both screens. If the round
        # numbers are different, or you chose the wrong bots, restart
        # both robots.
        message = sb.receive()
        if message is not None:
            sender, text = message
            if sender == opponent and text == QUIT:
                sb.update_display(score_line(my_wins, their_wins, opponent),
                                  "Bot " + str(opponent) + " quit.")
                break
            if sender == opponent:
                message_round, pick = read_pick_message(text)
                # An old copy has an old round number: skip it.
                if message_round == round_number:
                    # Keep the other robot's pick.
                    their_pick = pick

        # ===== YOUR STATE MACHINE =====
        # One if/elif chain on current_state, the way P08 built it.
        # Write it here, in place of the "pass" line. This is its
        # shape. The guide says how to fill in each comment.
        #
        # WORK 1: the PICKING branch.
        # if current_state == PICKING:
        #     # The light: blue, or magenta if their_pick is set.
        #     # The pads: set my_pick.
        #     # Next state: once my_pick is set, send it.
        #     #     Send failed: the "gone" screen, then break.
        #     #     Send worked: next state WAITING, and its screen.
        #
        # WORK 2: the WAITING branch.
        # elif current_state == WAITING:
        #     # The light: yellow.
        #     # Next state: once their_pick is set, score the round,
        #     # put up the SHOWING screen, get the next round ready,
        #     # and set the next state, SHOWING.
        #
        # WORK 3: the SHOWING branch, then the catch-all.
        # elif current_state == SHOWING:
        #     # The light: green, red or white, from result.
        #     # Next state: once SHOW_MS is up, set it to PICKING, and
        #     # put up its screen.
        # else:
        #     # P08's catch-all.
        pass

        # GIVEN: a moment for the robot to get on with its own work.
        time.sleep_ms(20)

finally:
    # GIVEN: a crash must never leave a light on.
    sb.light_both_leds(0, 0, 0)
    # GIVEN: always call this. It stops the robot software and frees the
    # WiFi network. Without it the robot can hang and need a restart.
    alvik.stop()
