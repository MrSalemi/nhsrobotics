"""Robot-to-robot messages over ESP-NOW. V04.

A message is one string. send() takes it to one robot, by its bot
number, and waits for that robot's radio to say it arrived. broadcast()
hands it to every robot at once, and nobody answers. The radio does not
know what the string means: that is the program's job.

Every packet carries the sender's bot number in front of the text, so
the robot that receives it knows who sent it, and learns that robot's
MAC address. That is how send() finds a robot: no roster, no list kept
on a laptop. A robot can send() only to a robot it has heard.

    "7|3 ROCK"    a message from Bot 7, text "3 ROCK"
    "7#BOT"       Bot 7 saying it is here (pairing; never reaches a student)
    "7#HELLO"     Bot 7 saying it chose you back (pairing, the same)

ESP-NOW is a direct radio link between ESP32 chips. It needs no router,
carries up to 250 bytes per packet, and, when sending to one robot,
reports whether that robot's radio received it. ESP-NOW never hands a
robot its own packets, so a packet carrying this robot's own number came
from another robot with the same number: DuplicateBot.

The link is anything with ESPNow's add_peer(), send(), recv() and
config(). On the robot it is the real espnow.ESPNow(). The tests hand in
a fake one.

A True from send() means the other robot's radio received the message.
Its program reads it later, with receive(). If the confirmation is lost
on the way back, send() tries again, so a message can arrive twice.
"""

import time

print("Loaded radio.py V04")

# Where a broadcast goes: every robot on the channel.
BROADCAST_MAC = b'\xff' * 6

# What comes between the number and the rest of a packet.
DATA = "|"
CONTROL = "#"

# The kinds of packet next_packet() hands back: a message, or one of the
# two pairing messages, which students never see.
DATA_KIND = "data"
ANNOUNCE = "BOT"
HELLO = "HELLO"


class DuplicateBot(Exception):
    """Another robot is using this robot's bot number."""

    def __init__(self, number):
        super().__init__("Another robot is also Bot %d" % number)
        self.number = number


def _is_error(exc, name):
    """Return True if OSError exc is the ESP-NOW error called name."""
    return name in str(exc)


def parse_packet(text):
    """Return (sender, kind, body) for a packet, or None if not one.

    kind is DATA_KIND for a message, or ANNOUNCE or HELLO for pairing.
    """
    digits = 0
    while digits < len(text) and text[digits].isdigit():
        digits += 1
    if digits == 0 or digits == len(text):
        return None
    sender = int(text[:digits])
    mark = text[digits]
    body = text[digits + 1:]
    if mark == DATA:
        return sender, DATA_KIND, body
    if mark == CONTROL and body in (ANNOUNCE, HELLO):
        return sender, body, ""
    return None


class RobotRadio:
    """Send strings to robots by bot number, and receive theirs."""

    # Every robot must use the same WiFi channel, or none of them hear
    # each other.
    CHANNEL = 1

    # How long send() keeps trying before it gives up and returns False.
    SEND_TIMEOUT_MS = 2000

    # Time between tries, so a missing robot is not flooded.
    RETRY_MS = 20

    # The most ESP-NOW carries in one packet, in bytes.
    MAX_BYTES = 250

    # The mailbox: how many bytes of packets the radio holds until
    # receive() takes them. The ESP-NOW default, 526, is two full
    # packets. This holds hundreds of short messages, so a program
    # that spends a second in rotate() loses nothing.
    RX_BUFFER_BYTES = 8192

    def __init__(self, my_bot, link=None):
        """Be Bot my_bot. link is the ESP-NOW object to use.

        Leave link out on the robot, and start() makes the real one.
        """
        self.my_bot = my_bot
        self._link = link
        self._mac_of = {}
        self._peers = set()
        self._held = []

    def start(self):
        """Turn the radio on, on CHANNEL, joining no network."""
        if self._link is None:
            # Imported here, not at the top, so the tests can load this
            # file on a laptop, where neither module exists.
            import espnow
            import network
            wlan = network.WLAN(network.STA_IF)
            wlan.active(True)
            wlan.disconnect()
            wlan.config(channel=self.CHANNEL)
            self._link = espnow.ESPNow()
        # The buffer size is read when the radio turns on. A program run
        # again without a reset gets the same radio back, already on and
        # holding the last run's packets: turning it off first sets the
        # new size and empties it.
        self._link.active(False)
        self._link.config(rxbuf=self.RX_BUFFER_BYTES)
        self._link.active(True)

    # --- sending ---

    def send(self, bot_number, text):
        """Send text to one robot. Return True once its radio has it.

        Keeps trying for SEND_TIMEOUT_MS. False means the other robot
        never answered: it is switched off, out of range, or not running
        its radio.
        """
        mac = self._mac_for(bot_number)
        packet = self._packet(DATA, text)
        started = time.ticks_ms()
        while True:
            if self._try_send(mac, packet):
                return True
            waited = time.ticks_diff(time.ticks_ms(), started)
            if waited >= self.SEND_TIMEOUT_MS:
                return False
            time.sleep_ms(self.RETRY_MS)

    def broadcast(self, text):
        """Send text to every robot. Nobody answers, so no retries."""
        self._broadcast(self._packet(DATA, text))

    def announce(self):
        """Tell every robot this robot is here. For pairing."""
        self._broadcast(self._control(ANNOUNCE))

    def hello(self, bot_number):
        """Tell one robot this robot chose it. For pairing.

        One try, no waiting: pairing says it again a second later.
        Returns True if that robot's radio has it.
        """
        return self._try_send(self._mac_for(bot_number),
                              self._control(HELLO))

    def knows(self, bot_number):
        """Return True once this robot has heard bot_number."""
        return bot_number in self._mac_of

    # --- receiving ---

    def receive(self):
        """Return the next message as (bot number, text), or None.

        Never waits. Pairing messages are dropped here. A message held
        back by hold() comes out first.
        """
        if self._held:
            return self._held.pop(0)
        while True:
            packet = self.next_packet()
            if packet is None:
                return None
            sender, kind, body = packet
            if kind == DATA_KIND:
                return sender, body

    def next_packet(self):
        """Return the next packet as (sender, kind, body), or None.

        Never waits. Learns the sender's MAC. Raises DuplicateBot if the
        packet carries this robot's own number. A packet that is not
        ours, from some other ESP32 on the channel, is skipped.
        """
        while True:
            raw_mac, raw_text = self._link.recv(0)
            if raw_text is None:
                return None
            try:
                packet = parse_packet(raw_text.decode())
            except UnicodeError:
                continue
            if packet is None:
                continue
            sender = packet[0]
            if sender == self.my_bot:
                raise DuplicateBot(sender)
            self._mac_of[sender] = bytes(raw_mac)
            return packet

    def hold(self, bot_number, text):
        """Keep a message for the next receive().

        Pairing uses it for a message that arrives before pairing has
        finished.
        """
        self._held.append((bot_number, text))

    # --- the parts above are built from ---

    def _mac_for(self, bot_number):
        """Return the raw MAC for bot_number, or explain why not."""
        if bot_number not in self._mac_of:
            raise ValueError(
                "Bot %s has not been heard yet. Pair with it first: "
                "sb.pair()" % (bot_number,))
        mac = self._mac_of[bot_number]
        self._add_peer(mac)
        return mac

    def _packet(self, mark, text):
        """Return text, with this robot's number in front, as bytes.

        Explains why it cannot be sent if it is not a string or too long.
        """
        if not isinstance(text, str):
            raise TypeError("A message must be a string, not %r" % (text,))
        packet = ("%d%s%s" % (self.my_bot, mark, text)).encode()
        if len(packet) > self.MAX_BYTES:
            room = self.MAX_BYTES - (len(packet) - len(text.encode()))
            raise ValueError(
                "A message can be at most %d bytes; this one is %d"
                % (room, len(text.encode())))
        return packet

    def _control(self, kind):
        """Return a pairing message from this robot, as bytes."""
        return ("%d%s%s" % (self.my_bot, CONTROL, kind)).encode()

    def _broadcast(self, packet):
        """Hand packet to every robot.

        A full send buffer is retried for up to SEND_TIMEOUT_MS, and then
        the packet is dropped.
        """
        self._add_peer(BROADCAST_MAC)
        started = time.ticks_ms()
        while True:
            try:
                self._link.send(BROADCAST_MAC, packet, False)
                return
            except OSError as exc:
                if not _is_error(exc, "ESP_ERR_ESPNOW_NO_MEM"):
                    raise
            waited = time.ticks_diff(time.ticks_ms(), started)
            if waited >= self.SEND_TIMEOUT_MS:
                return
            time.sleep_ms(self.RETRY_MS)

    def _add_peer(self, mac):
        """Tell the radio about mac, once. Already known is fine."""
        if mac in self._peers:
            return
        try:
            self._link.add_peer(mac)
        except OSError as exc:
            if not _is_error(exc, "ESP_ERR_ESPNOW_EXIST"):
                raise
        self._peers.add(mac)

    def _try_send(self, mac, packet):
        """Return True if one attempt landed.

        A full send buffer counts as a failed attempt. Any other radio
        error is a real fault and is raised.
        """
        try:
            return bool(self._link.send(mac, packet, True))
        except OSError as exc:
            if _is_error(exc, "ESP_ERR_ESPNOW_NO_MEM"):
                return False
            raise
