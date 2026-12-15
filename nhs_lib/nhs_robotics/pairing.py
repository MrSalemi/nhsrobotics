"""Bot numbers, pairing, and the screens that go with them. V02.

SuperBot calls these. They are kept apart from superbot.py so the tests
can run them on a laptop against a pretend robot: anything with
pressed(), update_display(), nano_led, memory, radio, MAX_BOTS and
get_bot_number().

    bot_number(sb)          the number kept on the robot, or ask for it
    choose_bot(sb, word)    "Play Bot 3?" or "Follow Bot 3?"; no radio
    pair(sb, word)          choose, then find each other, then return
    receive(sb)             the next message, or the duplicate screen
    show_duplicate(sb, n)   two robots with one number; never returns

receive() and show_duplicate() serve every radio program, paired or
broadcast, not only pairing.

Pairing, step by step. Both robots do the same thing:

    Choose  the student picks the partner's number; announce
    Look    announce, until the partner is heard
    Wait    announce, and send it HELLO, until its HELLO comes back
    done    both robots have chosen each other

Both messages go once a second. Announcing happens only while pairing,
so a paired room is quiet.

Two rules keep a pair from ending up with one robot playing and the
other still waiting:

    The Choose screen empties the mailbox on every pass. Old HELLOs from
    a robot that has since chosen someone else are thrown away, and the
    mailbox never fills up while a student is choosing.

    Only a HELLO sent after the partner's own HELLO arrived counts. By
    then both robots are in Look or Wait, reading their mailboxes, so
    that HELLO is read, not dropped.
"""

import time

from .radio import DuplicateBot, DATA_KIND, HELLO

print("Loaded pairing.py V02")

# How often pairing says "I am here" and "I chose you".
REPEAT_MS = 1000

# How long each pass of a screen's loop waits.
PAUSE_MS = 20

# How long each color shows when two robots share a number.
FLASH_MS = 300

# Red, yellow, green, for set_color().
FLASH_COLORS = ((1, 0, 0), (1, 1, 0), (0, 1, 0))


def bot_number(sb):
    """Return this robot's number. With none kept, ask, and keep it."""
    number = sb.memory.get('bot')
    if number is None or not 1 <= number <= sb.MAX_BOTS:
        number = ask_bot_number(sb)
        sb.memory.put('bot', number)
    return number


def ask_bot_number(sb):
    """Ask "Which bot am I?" until OK, and return the number chosen."""
    number = 1
    shown = None
    while True:
        if number != shown:
            sb.update_display("Which bot am I?", "Bot " + str(number),
                              "Up/Down, then OK")
            shown = number
        if sb.pressed('ok'):
            return number
        if sb.pressed('up'):
            number = next_bot(number, 1, sb.MAX_BOTS)
        if sb.pressed('down'):
            number = next_bot(number, -1, sb.MAX_BOTS)
        time.sleep_ms(PAUSE_MS)


def next_bot(number, step, top, skip=None):
    """Return the number after number, going by step, from 1 to top.

    Wraps round at each end, and passes over skip.
    """
    while True:
        number = (number - 1 + step) % top + 1
        if number != skip:
            return number


def choose_bot(sb, word):
    """Show "<word> Bot 3?" and return the number chosen, or None.

    Up and Down step through 1 to MAX_BOTS, passing over this robot's
    own number. It starts on the last number chosen. OK picks the one on
    the screen, and is remembered for next time. Cancel gives None.
    Nothing is sent. If the radio is on, anything that arrived while the
    student was choosing is thrown away, so a follower does not replay a
    leader's old moves.
    """
    number = _choose(sb, word, None)
    if sb.radio is not None:
        _empty_mailbox(sb)
    return number


def pair(sb, word):
    """Choose a partner, and return its number once it chose this robot.

    Cancel on the choose screen gives None. Cancel while finding the
    partner goes back to choosing.
    """
    repeater = _Repeater()

    def every_pass():
        repeater.announce(sb)
        _empty_mailbox(sb)

    while True:
        partner = _choose(sb, word, every_pass)
        if partner is None:
            return None
        if _meet(sb, partner, repeater):
            return partner


class _Repeater:
    """Says "I am here" at most once every REPEAT_MS."""

    def __init__(self):
        self.last = None

    def announce(self, sb):
        """Announce if REPEAT_MS is up. Return True if it was."""
        now = time.ticks_ms()
        if self.last is None or time.ticks_diff(now, self.last) >= REPEAT_MS:
            self.last = now
            sb.radio.announce()
            return True
        return False


def _empty_mailbox(sb):
    """Throw away every waiting packet. A duplicate still shows."""
    while _next_packet(sb) is not None:
        pass


def _choose(sb, word, every_pass):
    """Run the choose screen, calling every_pass on each pass."""
    me = sb.get_bot_number()
    number = sb.memory.get('last')
    if number is None or not 1 <= number <= sb.MAX_BOTS or number == me:
        number = next_bot(0, 1, sb.MAX_BOTS, skip=me)
    shown = None
    while True:
        if number != shown:
            sb.update_display("I am Bot " + str(me),
                              word + " Bot " + str(number) + "?",
                              "Up/Down, then OK")
            shown = number
        if every_pass is not None:
            every_pass()
        if sb.pressed('ok'):
            sb.memory.put('last', number)
            return number
        if sb.pressed('cancel'):
            return None
        if sb.pressed('up'):
            number = next_bot(number, 1, sb.MAX_BOTS, skip=me)
        if sb.pressed('down'):
            number = next_bot(number, -1, sb.MAX_BOTS, skip=me)
        time.sleep_ms(PAUSE_MS)


def _meet(sb, partner, repeater):
    """Look for partner, then wait for it to choose this robot back.

    Return True when both robots have chosen each other, and False on
    Cancel. A message partner sends before this robot has finished is
    held for the first receive() after pairing.
    """
    radio = sb.radio
    heard = False           # partner's MAC is known
    chosen_back = False     # partner's HELLO has arrived
    told = False            # a HELLO sent since then has landed
    tried = False           # a HELLO has been tried since then
    shown = None
    while True:
        if sb.pressed('cancel'):
            return False

        packet = _next_packet(sb)
        while packet is not None:
            sender, kind, body = packet
            if sender == partner:
                heard = True
                if kind == HELLO and not chosen_back:
                    # Start again: only a HELLO sent from now on counts.
                    chosen_back = True
                    told = False
                    tried = False
                elif kind == DATA_KIND:
                    # The partner has finished pairing and started its
                    # program, so it already read a HELLO from us. This
                    # assumes a program does not broadcast() while its
                    # partner is still pairing; P11 only uses send().
                    radio.hold(sender, body)
                    return True
            packet = _next_packet(sb)

        due = repeater.announce(sb)
        if heard and (due or not tried):
            told = radio.hello(partner) or told
            tried = True

        if chosen_back and told:
            return True

        screen = "wait" if heard else "look"
        if screen != shown:
            if heard:
                sb.update_display("Found Bot " + str(partner) + ".",
                                  "Waiting for it", "to choose you.")
            else:
                sb.update_display("Looking for",
                                  "Bot " + str(partner) + "...",
                                  "Cancel: go back")
            shown = screen
        time.sleep_ms(PAUSE_MS)


def _next_packet(sb):
    """Return the radio's next packet, or show the duplicate screen."""
    try:
        return sb.radio.next_packet()
    except DuplicateBot as exc:
        show_duplicate(sb, exc.number)
    return None     # not reached: show_duplicate() never returns


def receive(sb):
    """Return the radio's next message, or show the duplicate screen."""
    try:
        return sb.radio.receive()
    except DuplicateBot as exc:
        show_duplicate(sb, exc.number)
    return None     # not reached: show_duplicate() never returns


def show_duplicate(sb, number):
    """Show that two robots have this number, until the program stops.

    Says so on the screen, and flashes the Nano LED red, yellow, green.
    Never returns.
    """
    sb.update_display("Another robot", "is also Bot " + str(number) + ".",
                      "See Mr. Salemi.")
    while True:
        for red, green, blue in FLASH_COLORS:
            sb.nano_led.set_color(red, green, blue)
            time.sleep_ms(FLASH_MS)
