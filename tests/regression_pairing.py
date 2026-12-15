"""Pairing between several robots, on one shared pretend radio. V01

Every robot runs the real pairing.py and radio.py. See tb/air.py.
Host only: it uses threads, which MicroPython does not have.

Every test returns (status, message): 1 pass, 0 fail, 2 skip.
"""

# regression_host stubs out the MicroPython-only modules that importing
# nhs_robotics reaches for, so it has to come first.
import regression_host  # noqa: F401,I100

from nhs_robotics import memory as memory_module
from nhs_robotics import pairing
from nhs_robotics import radio as radio_module

from tb.air import Air, choose_presses


def _air():
    return Air(radio_module, pairing, memory_module)


def _pair(robot):
    return pairing.pair(robot, "Play")


def _announces(air, number, after_ms):
    """BOT packets robot number sent after after_ms."""
    mark = ("%d#BOT" % number).encode()
    return [ms for ms, sender, packet in air.sent
            if sender == number and packet == mark and ms > after_ms]


def _returned_at(robot):
    """When the robot left pair(): its last screen before returning."""
    return robot.now


def test_two_robots_pair():
    """Bot 3 chooses at 1 s, Bot 7 at 5 s: both get each other, and
    neither announces once it has paired."""
    air = _air()
    bot3 = air.add(3, _pair, choose_presses(3, 7, 1000))
    bot7 = air.add(7, _pair, choose_presses(7, 3, 5000))
    air.run(20000)
    for robot, want in ((bot3, 7), (bot7, 3)):
        if robot.error is not None:
            return 0, "Bot %d raised %r" % (robot.number, robot.error)
        if not robot.returned or robot.result != want:
            return 0, "Bot %d: returned %s, result %r" % (
                robot.number, robot.returned, robot.result)
    for robot in (bot3, bot7):
        late = _announces(air, robot.number, robot.now + 20)
        if late:
            return 0, "Bot %d announced after pairing" % robot.number
    return 1, ""


def test_a_partner_that_left_does_not_pair():
    """Bot 3 chooses Bot 7, gives up, and pairs with Bot 5. Later Bot 7
    chooses Bot 3. Bot 3's old HELLOs must not pair Bot 7 with a robot
    that is already playing someone else."""
    air = _air()
    bot3 = air.add(3, _pair,
                   choose_presses(3, 7, 1000)
                   + [(4000, 4100, "cancel")]
                   + [(4500, 4600, "down"), (4800, 4900, "down"),
                      (5100, 5200, "ok")])
    bot5 = air.add(5, _pair, choose_presses(5, 3, 2000))
    bot7 = air.add(7, _pair, choose_presses(7, 3, 12000))
    air.run(25000)
    for robot in (bot3, bot5, bot7):
        if robot.error is not None:
            return 0, "Bot %d raised %r" % (robot.number, robot.error)
    if bot3.result != 5 or bot5.result != 3:
        return 0, "Bot 3 got %r, Bot 5 got %r" % (bot3.result, bot5.result)
    if bot7.returned:
        return 0, "Bot 7 paired with Bot %r, which is playing Bot 5" % (
            bot7.result,)
    return 1, ""


def test_a_full_mailbox_still_pairs():
    """Ten other robots announce while Bot 3 sits on its choose screen
    for 30 s with a small mailbox. Bot 7 chose Bot 3 long ago. When Bot
    3 chooses Bot 7, both must end up paired -- neither left waiting."""
    air = _air()
    for number in range(10, 20):
        air.add(number, _pair, mailbox_bytes=300)
    bot7 = air.add(7, _pair, choose_presses(7, 3, 20000),
                   mailbox_bytes=300)
    bot3 = air.add(3, _pair, choose_presses(3, 7, 30000), mailbox_bytes=300)
    air.run(45000)
    if bot3.dropped == 0 and bot7.dropped == 0:
        return 0, "no packet was ever dropped: the test proves nothing"
    for robot, want in ((bot3, 7), (bot7, 3)):
        if robot.error is not None:
            return 0, "Bot %d raised %r" % (robot.number, robot.error)
        if robot.result != want:
            return 0, "Bot %d: returned %s, result %r; last screen %s" % (
                robot.number, robot.returned, robot.result,
                robot.screens[-1][1:] if robot.screens else None)
    return 1, ""


def test_only_a_hello_after_theirs_counts():
    """Bot 7 chose Bot 3 long ago, and its HELLOs then were thrown away
    on Bot 3's choose screen. When Bot 3 chooses back, Bot 7's next
    HELLO is lost in the air. Bot 7 must not leave on its old HELLOs: it
    has to land a new one, or Bot 3 waits forever."""
    air = _air()
    bot7 = air.add(7, _pair, choose_presses(7, 3, 1000))
    bot3 = air.add(3, _pair, choose_presses(3, 7, 10000))
    air.lose(7, 11000, 12500, acked=False)
    air.run(25000)
    for robot, want in ((bot3, 7), (bot7, 3)):
        if robot.error is not None:
            return 0, "Bot %d raised %r" % (robot.number, robot.error)
        if robot.result != want:
            return 0, "Bot %d: returned %s, result %r; last screen %s" % (
                robot.number, robot.returned, robot.result,
                robot.screens[-1][1:] if robot.screens else None)
    return 1, ""


def test_a_message_from_the_partner_ends_pairing():
    """Bot 7's HELLO to Bot 3 is dropped after its "got it", so Bot 7
    finishes pairing and sends its first pick, but Bot 3 never sees a
    HELLO. The pick itself tells Bot 3 that Bot 7 chose it: Bot 3
    finishes, and the pick comes out of its first receive()."""
    air = _air()

    def pair_then_pick(robot):
        partner = pairing.pair(robot, "Play")
        robot.radio.send(partner, "1 ROCK")
        robot.sleep(5000)
        return partner

    def pair_then_read(robot):
        partner = pairing.pair(robot, "Play")
        return partner, pairing.receive(robot)

    bot7 = air.add(7, pair_then_pick, choose_presses(7, 3, 1000))
    bot3 = air.add(3, pair_then_read, choose_presses(3, 7, 5000))
    air.lose(7, 6000, 9000, acked=True)
    air.run(20000)
    for robot in (bot3, bot7):
        if robot.error is not None:
            return 0, "Bot %d raised %r" % (robot.number, robot.error)
    if bot7.result != 3:
        return 0, "Bot 7 got %r" % (bot7.result,)
    if bot3.result != (7, (7, "1 ROCK")):
        return 0, "Bot 3: returned %s, result %r; last screen %s" % (
            bot3.returned, bot3.result,
            bot3.screens[-1][1:] if bot3.screens else None)
    return 1, ""


def test_choose_bot_is_only_a_screen():
    """choose_bot() starts on the first number that is not this robot,
    passes over its own number, returns what OK picks, None on Cancel,
    and sends nothing."""
    air = _air()

    def choose_twice(robot):
        return (pairing.choose_bot(robot, "Follow"),
                pairing.choose_bot(robot, "Follow"))

    bot2 = air.add(2, choose_twice,
                   [(300, 400, "up"), (600, 700, "up"), (900, 1000, "ok"),
                    (1500, 1600, "cancel")])
    air.run(5000)
    if bot2.error is not None:
        return 0, "raised %r" % bot2.error
    if bot2.result != (4, None):
        return 0, "returned %r, not (4, None)" % (bot2.result,)
    if bot2.screens[0][1:] != ("I am Bot 2", "Follow Bot 1?",
                               "Up/Down, then OK"):
        return 0, "first screen %s" % (bot2.screens[0][1:],)
    if air.sent:
        return 0, "sent %r" % air.sent[0][2]
    return 1, ""


def test_choose_bot_empties_the_mailbox():
    """Moves a leader broadcast while the follower was choosing are
    thrown away, not replayed afterwards."""
    air = _air()

    def follow(robot):
        leader = pairing.choose_bot(robot, "Follow")
        robot.sleep(1000)
        return leader, robot.radio.receive()

    def lead(robot):
        for _ in range(20):
            robot.radio.broadcast("LEFT")
            robot.sleep(100)
        robot.sleep(5000)

    air.add(1, lead)
    follower = air.add(2, follow, [(2500, 2600, "ok")])
    air.run(8000)
    if follower.error is not None:
        return 0, "raised %r" % follower.error
    if follower.result != (1, None):
        return 0, "returned %r, not (1, None)" % (follower.result,)
    return 1, ""


def test_duplicate_number_while_choosing():
    """Two robots that are both Bot 3, both on the choose screen: both
    show the duplicate screen and flash, and neither returns."""
    air = _air()
    first = air.add(3, _pair)
    second = air.add(3, _pair)
    second.mac = bytes([0xe4, 0xb0, 0x63, 0, 2, 3])
    air.run(5000)
    for robot in (first, second):
        if robot.returned or robot.error is not None:
            return 0, "a Bot 3 returned %r or raised %r" % (robot.result,
                                                            robot.error)
        if robot.screens[-1][1:] != ("Another robot", "is also Bot 3.",
                                     "See Mr. Salemi."):
            return 0, "last screen %s" % (robot.screens[-1][1:],)
        for colour in ((1, 0, 0), (1, 1, 0), (0, 1, 0)):
            if colour not in robot.nano_colors:
                return 0, "the Nano LED never showed %s" % (colour,)
    return 1, ""


def test_a_blocked_follower_gets_every_move():
    """Twenty moves arrive while a follower is stuck in a one-second
    rotate(). The mailbox holds them all, and they come out in order."""
    air = _air()

    def follow(robot):
        robot.sleep(2500)               # the rotate()
        got = []
        while True:
            message = robot.radio.receive()
            if message is None:
                return got
            got.append(message)

    def lead(robot):
        robot.sleep(1000)
        for move in range(20):
            robot.radio.broadcast("MOVE %d" % move)
            robot.sleep(50)

    air.add(1, lead)
    follower = air.add(2, follow)
    air.run(5000)
    want = [(1, "MOVE %d" % move) for move in range(20)]
    if follower.result != want:
        return 0, "got %r" % (follower.result,)
    return 1, ""


TESTS = [
    ("Pairing: two robots pair, then go quiet", test_two_robots_pair),
    ("Pairing: a partner that left does not pair",
     test_a_partner_that_left_does_not_pair),
    ("Pairing: a full mailbox still pairs",
     test_a_full_mailbox_still_pairs),
    ("Pairing: only a HELLO after theirs counts",
     test_only_a_hello_after_theirs_counts),
    ("Pairing: a message from the partner ends pairing",
     test_a_message_from_the_partner_ends_pairing),
    ("Pairing: choose_bot() is only a screen",
     test_choose_bot_is_only_a_screen),
    ("Pairing: choose_bot() empties the mailbox",
     test_choose_bot_empties_the_mailbox),
    ("Pairing: a duplicate number while choosing",
     test_duplicate_number_while_choosing),
    ("Pairing: a blocked follower gets every move",
     test_a_blocked_follower_gets_every_move),
]
