# Project 11: Rock Paper Scissors
# Version: V01
#
# GOAL: Two robots play Rock Paper Scissors over the radio, round after
# round, and keep score on the screen.
#
# YOU DESIGN THE STATES. The file gives you the radio, choosing the
# other robot, and listening for its messages. Every state -- its name,
# its light, its branch and its way in -- is yours.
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

# --- WORK 1, 2 and 3: your state names and words ---
# HINT: one state for each thing the robot does. Waiting for your pick
# is one. Waiting for the other robot's pick is another. Showing who
# won is a third. Name each one here, spelled once, the way P08 and P09
# did. Each name goes on the screen, so keep it to 16 letters or fewer.
# The words your robot shows for a win, a loss and a tie go here too.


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


# --- WORK 3: the rules ---
# HINT: write a function, who_won(my_pick, their_pick). It returns your
# word for a win, a loss or a tie, for THIS robot. Rock beats scissors,
# paper beats rock, and scissors beats paper.


# GIVEN: the game so far.
my_wins = 0
their_wins = 0
round_number = 1
my_pick = None
their_pick = None

# --- WORK 1: your first state ---
# Set this to the state the robot starts each round in.
current_state = ""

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
        # --- WORK 1: the first screen ---
        # The score, your first state's name, and the round number. Put
        # it where the "pass" is, then delete the "pass" line.
        pass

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
                    # --- WORK 2: keep the other robot's pick ---
                    # Replace the "pass" with one line.
                    pass

        # --- WORK 1: wait for your pick, and send it ---
        # Your first state. Left is rock, Center is paper, Right is
        # scissors. Put it where the "pass" is, then delete the "pass"
        # line.
        pass

        # --- WORK 2: wait for the other robot's pick ---
        # An "elif" under WORK 1.

        # --- WORK 3: show who won, then play again ---
        # Another "elif" under WORK 2. Then P08's catch-all "else" as
        # the very last thing in the chain.

        # GIVEN: a moment for the robot to get on with its own work.
        time.sleep_ms(20)

finally:
    # GIVEN: a crash must never leave a light on.
    sb.light_both_leds(0, 0, 0)
    # GIVEN: always call this. It stops the robot software and frees the
    # WiFi network. Without it the robot can hang and need a restart.
    alvik.stop()
