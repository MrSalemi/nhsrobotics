# tests/tb/peer.py -- the other robot, for projects that use the radio. V01
#
# A scripted opponent on the far end of the DUT's radio. The DUT's
# SuperBot uses the REAL RobotRadio, from nhs_lib, so retries, timeouts
# and bot-number lookups are the library's own. Only the ESP-NOW link
# underneath it is fake, and this file is that link plus the robot on
# the other end.
#
# The opponent plays Rock Paper Scissors the way the project's protocol
# says a robot should: it sends "<round> <pick>", keeps the DUT's picks by
# round number so a duplicate is harmless, starts the next round once it
# has both picks and has shown the result, and sends "QUIT" when told to.

from tb import wiring


def mac_of(bot):
    """A made-up MAC for a bot number, as the roster writes it."""
    return "e4:b0:63:00:00:%02x" % bot


def _raw(mac):
    return bytes(int(part, 16) for part in mac.split(':'))


class Opponent:
    """The robot the DUT plays.

    dut_bot       the DUT's own number, or None for an unregistered DUT
    bot           this robot's number
    picks         its pick for round 1, 2, 3, ...; when they run out it
                  stops picking
    delay_ms      how long after its round starts it picks. Its round
                  starts show_ms after it has both picks of the round
                  before. Negative picks early, while the DUT is still
                  showing the last result.
    quit_after    after this many rounds have finished, it sends QUIT
    gone          its radio never answers
    lose_acks     the first this-many DUT sends reach it, but the DUT is
                  told they failed, so the DUT sends them again
    send_twice    every pick it sends arrives twice
    stranger      a third robot's number; it sends the DUT picks too,
                  which the DUT must ignore
    """

    def __init__(self, dut_bot=3, bot=7, picks=(), delay_ms=1500,
                 show_ms=3000, quit_after=None, gone=False, lose_acks=0,
                 send_twice=False, stranger=None):
        self.dut_bot = dut_bot
        self.bot = bot
        self.picks = list(picks)
        self.delay_ms = delay_ms
        self.show_ms = show_ms
        self.quit_after = quit_after
        self.gone = gone
        self.lose_acks = lose_acks
        self.send_twice = send_twice
        self.stranger = stranger

        self.roster = {bot: mac_of(bot)}
        if dut_bot is not None:
            self.roster[dut_bot] = mac_of(dut_bot)
        if stranger is not None:
            self.roster[stranger] = mac_of(stranger)

        self.dut_picks = {}         # round -> the DUT's pick
        self.got_quit = False
        self.sent_quit = False
        self.inbox = []             # (deliver_at_ms, raw_mac, raw_text)
        self.sends_seen = 0
        self.round = 1
        self.round_started_ms = 0
        self.my_pick_sent = False
        self.finished_rounds = 0

    # --- the link the DUT's RobotRadio talks to: ESPNow's three calls ---

    def add_peer(self, mac):
        pass

    def send(self, mac, message, sync):
        self._update()
        if mac != _raw(mac_of(self.bot)) or self.gone:
            return False
        self.sends_seen += 1
        text = message.decode()
        wiring.active().monitor.record("radio_to_opponent", text)
        if text == "QUIT":
            self.got_quit = True
        else:
            parts = text.split()
            self.dut_picks.setdefault(int(parts[0]), parts[1])
        self._update()
        return self.sends_seen > self.lose_acks

    def recv(self, timeout_ms):
        self._update()
        now = wiring.active().clock.now_ms
        for index, (due, raw_mac, raw_text) in enumerate(self.inbox):
            if due <= now:
                del self.inbox[index]
                return raw_mac, raw_text
        return None, None

    # --- the opponent's own game ---

    def _post(self, bot, text, at_ms):
        copies = 2 if self.send_twice else 1
        for _ in range(copies):
            self.inbox.append((at_ms, _raw(mac_of(bot)), text.encode()))

    def _update(self):
        """Play forward to the current sim time."""
        if self.gone or self.got_quit or self.sent_quit:
            return
        now = wiring.active().clock.now_ms
        while True:
            if (self.quit_after is not None
                    and self.finished_rounds >= self.quit_after):
                self._post(self.bot, "QUIT", now)
                self.sent_quit = True
                return
            if self.round > len(self.picks):
                return
            pick_at = self.round_started_ms + self.delay_ms
            if not self.my_pick_sent:
                if now < pick_at:
                    return
                self._post(self.bot, "%d %s" % (self.round,
                                                self.picks[self.round - 1]),
                           pick_at)
                if self.stranger is not None:
                    self._post(self.stranger, "%d PAPER" % self.round,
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

    Chooses the opponent with Up and OK, then, whenever the screen says
    PICKING, presses the pad for that round's pick after think_ms. After
    its picks run out it waits quit_after_ms and holds Cancel, or never
    presses Cancel if quit_after_ms is None.
    """

    PAD = {"ROCK": "left", "PAPER": "center", "SCISSORS": "right"}

    def __init__(self, picks, ups=1, think_ms=800, quit_after_ms=1000):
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
        line1, line2, line3 = self._screen(env)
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
