# tests/tb/peer.py -- the other robot, for projects that use the radio. V02
#
# A scripted robot on the far end of the DUT's radio. The DUT's SuperBot
# uses the REAL radio and pairing code, from nhs_lib, so packets,
# retries, timeouts, pairing and duplicate numbers are the library's own.
# Only the ESP-NOW link underneath it is fake, and this file is that link
# plus the robot on the other end.
#
# The opponent pairs the way the library says a robot should: it
# announces "<bot>#BOT" once a second, and once it has heard the DUT and
# chosen it, sends "<bot>#HELLO" once a second until the DUT's HELLO
# comes back. Then it plays Rock Paper Scissors the way the project's
# protocol says: it sends "<round> <pick>", keeps the DUT's picks by round
# number so a duplicate is harmless, starts the next round once it has
# both picks and has shown the result, and sends "QUIT" when told to.

from tb import wiring

BROADCAST = b"\xff" * 6
REPEAT_MS = 1000


def mac_of(bot):
    """A made-up MAC for a bot number."""
    return "e4:b0:63:00:00:%02x" % bot


def _raw(mac):
    return bytes(int(part, 16) for part in mac.split(':'))


def _split(text):
    """Return (sender, mark, body) for a packet the DUT sent."""
    digits = 0
    while text[digits].isdigit():
        digits += 1
    return int(text[:digits]), text[digits], text[digits + 1:]


class Opponent:
    """The robot the DUT plays.

    dut_bot        the number kept on the DUT, or None: it has none, and
                   asks "Which bot am I?"
    bot            this robot's number
    chooses        the number this robot pairs with. Leave it out to pair
                   with the DUT; any other number never chooses it back
    starts_at_ms   when its program starts, and it begins to announce
    chooses_at_ms  when it finishes its own choose screen
    picks          its pick for round 1, 2, 3, ...; when they run out it
                   stops picking
    delay_ms       how long after its round starts it picks. Its first
                   round starts when it has paired; the next ones show_ms
                   after it has both picks of the round before. Negative
                   picks early, while the DUT is still showing the last
                   result, or still pairing
    quit_after     after this many rounds have finished, it sends QUIT
    gone           its radio never answers and it never sends
    gone_at_ms     it is switched off then, after pairing
    lose_acks      the first this-many DUT picks reach it, but the DUT is
                   told they failed, so the DUT sends them again
    send_twice     every pick it sends arrives twice
    stranger       a third robot's number; it sends the DUT picks too,
                   which the DUT must ignore
    duplicate_at_ms  when a third robot with the DUT's own number
                   announces itself
    """

    def __init__(self, dut_bot=3, bot=7, chooses=None, starts_at_ms=0,
                 chooses_at_ms=0, picks=(), delay_ms=1500, show_ms=3000,
                 quit_after=None, gone=False, gone_at_ms=None,
                 lose_acks=0, send_twice=False,
                 stranger=None, duplicate_at_ms=None):
        self.dut_bot = dut_bot
        self.bot = bot
        self.chooses = dut_bot if chooses is None else chooses
        self.starts_at_ms = starts_at_ms
        self.chooses_at_ms = chooses_at_ms
        self.picks = list(picks)
        self.delay_ms = delay_ms
        self.show_ms = show_ms
        self.quit_after = quit_after
        self.gone = gone
        self.gone_at_ms = gone_at_ms
        self.lose_acks = lose_acks
        self.send_twice = send_twice
        self.stranger = stranger
        self.duplicate_at_ms = duplicate_at_ms

        # What the DUT keeps in NVS. A test can read it afterwards.
        self.dut_nvs = {} if dut_bot is None else {'bot': dut_bot}

        self.inbox = []             # (deliver_at_ms, raw_mac, raw_text)
        self.next_announce_ms = starts_at_ms
        self.heard_dut = False
        self.next_hello_ms = None
        self.hellos_posted = 0
        self.got_dut_hello = False
        self.paired = False
        self.paired_ms = None
        self.duplicate_posted = False
        self.dut_announces = []     # when the DUT said "I am here"

        self.dut_picks = {}         # round -> the DUT's pick
        self.got_quit = False
        self.sent_quit = False
        self.picks_seen = 0
        self.round = 1
        self.round_started_ms = 0
        self.my_pick_sent = False
        self.finished_rounds = 0

    # --- the link the DUT's RobotRadio talks to: ESPNow's calls ---

    def add_peer(self, mac):
        pass

    def config(self, **settings):
        pass

    def active(self, on):
        pass

    def send(self, mac, message, sync):
        self._update()
        _, mark, body = _split(message.decode())
        now = wiring.active().clock.now_ms
        if mac == BROADCAST:
            if mark == "#" and body == "BOT":
                self.dut_announces.append(now)
            if (not self._off(now) and mark == "#" and body == "BOT"
                    and now >= self.starts_at_ms):
                self._hear_dut(now)
            self._update()
            return None
        if mac != _raw(mac_of(self.bot)) or self._off(now):
            return False
        if now < self.starts_at_ms:
            return False
        if mark == "#":
            self._hear_dut(now)
            if body == "HELLO":
                self.got_dut_hello = True
            self._update()
            return True
        wiring.active().monitor.record("radio_to_opponent", body)
        self.picks_seen += 1
        if body == "QUIT":
            self.got_quit = True
        else:
            parts = body.split()
            self.dut_picks.setdefault(int(parts[0]), parts[1])
        self._update()
        return self.picks_seen > self.lose_acks

    def recv(self, timeout_ms):
        self._update()
        now = wiring.active().clock.now_ms
        for index, (due, raw_mac, raw_text) in enumerate(self.inbox):
            if due <= now:
                del self.inbox[index]
                return raw_mac, raw_text
        return None, None

    # --- the opponent's own program ---

    def _off(self, now):
        return self.gone or (self.gone_at_ms is not None
                             and now >= self.gone_at_ms)

    def _hear_dut(self, now):
        if not self.heard_dut:
            self.heard_dut = True
            self.next_hello_ms = max(now, self.chooses_at_ms)

    def _post(self, bot, text, at_ms, copies=1):
        for _ in range(copies):
            self.inbox.append((at_ms, _raw(mac_of(bot)),
                               ("%d%s" % (bot, text)).encode()))

    def _update(self):
        """Play forward to the current sim time."""
        now = wiring.active().clock.now_ms
        if self._off(now):
            return
        if (self.duplicate_at_ms is not None and not self.duplicate_posted
                and now >= self.duplicate_at_ms):
            self.inbox.append((self.duplicate_at_ms, _raw(mac_of(99)),
                               ("%d#BOT" % self.dut_bot).encode()))
            self.duplicate_posted = True
        if not self.paired:
            self._pair(now)
        if self.paired:
            self._play(now)

    def _pair(self, now):
        while now >= self.next_announce_ms:
            self._post(self.bot, "#BOT", self.next_announce_ms)
            self.next_announce_ms += REPEAT_MS
        if self.chooses != self.dut_bot or not self.heard_dut:
            return
        while now >= self.next_hello_ms:
            self._post(self.bot, "#HELLO", self.next_hello_ms)
            self.hellos_posted += 1
            self.next_hello_ms += REPEAT_MS
        if self.got_dut_hello and self.hellos_posted:
            self.paired = True
            self.paired_ms = now
            self.round_started_ms = now

    def _play(self, now):
        if self.got_quit or self.sent_quit:
            return
        copies = 2 if self.send_twice else 1
        while True:
            if (self.quit_after is not None
                    and self.finished_rounds >= self.quit_after):
                self._post(self.bot, "|QUIT", now)
                self.sent_quit = True
                return
            if self.round > len(self.picks):
                return
            pick_at = self.round_started_ms + self.delay_ms
            if not self.my_pick_sent:
                if now < pick_at:
                    return
                self._post(self.bot, "|%d %s" % (
                    self.round, self.picks[self.round - 1]), pick_at, copies)
                if self.stranger is not None:
                    self._post(self.stranger, "|%d PAPER" % self.round,
                               pick_at)
                self.my_pick_sent = True
            if self.round not in self.dut_picks:
                return
            # Both picks known: it shows the result, then starts again.
            both_at = max(now, pick_at)
            self.finished_rounds += 1
            self.round += 1
            self.round_started_ms = both_at + self.show_ms
            self.my_pick_sent = False


class PickPlayer:
    """The student at the DUT's touch pads.

    Chooses the opponent with Up and OK on the pairing screen. Then,
    whenever the screen says PICKING, presses the pad for that round's
    pick after think_ms. After its picks run out it waits quit_after_ms
    and holds Cancel, or never presses Cancel if quit_after_ms is None.
    """

    PAD = {"ROCK": "left", "PAPER": "center", "SCISSORS": "right"}

    # The DUT is Bot 3 and its choose screen starts on Bot 1, so five
    # presses of Up -- 2, 4, 5, 6, 7 -- reach Bot 7.
    def __init__(self, picks, ups=5, think_ms=800, quit_after_ms=1000):
        self.picks = list(picks)
        self.think_ms = think_ms
        self.quit_after_ms = quit_after_ms
        # Choosing: press Up `ups` times, then OK.
        self.script = []
        at = 300
        for _ in range(ups):
            self.script.append((at, at + 100, "up"))
            at += 300
        self.script.append((at, at + 100, "ok"))
        self.pressed_rounds = set()
        self.done_at = None

    def _screen(self, env):
        lines = env.monitor.display_lines()
        return lines[-1] if lines else ("", "", "")

    def touch(self, name, env):
        now = env.clock.now_ms
        for start, end, pad in self.script:
            if start <= now < end:
                return name == pad
        _, line2, line3 = self._screen(env)
        if line2 == "PICKING" and line3.startswith("Round "):
            round_number = int(line3.split()[1])
            if round_number <= len(self.picks):
                if round_number not in self.pressed_rounds:
                    self.pressed_rounds.add(round_number)
                    start = now + self.think_ms
                    pad = self.PAD[self.picks[round_number - 1]]
                    self.script.append((start, start + 100, pad))
                return False
            if self.done_at is None:
                self.done_at = now
        if (name == "cancel" and self.done_at is not None
                and self.quit_after_ms is not None
                and now >= self.done_at + self.quit_after_ms):
            return True
        return False
