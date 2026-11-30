"""Robot-to-robot messages over ESP-NOW. V02.

A message is one string, sent to one robot by its bot number. The radio
does not know what the string means: that is the program's job.

ESP-NOW is a direct radio link between ESP32 chips. It needs no router,
carries up to 250 bytes per message, and, when sending to one robot,
reports whether that robot's radio received it. RobotRadio builds three
things on top of that:

* bot numbers instead of MAC addresses, using the roster
* resending until the other robot's radio has the message, or until
  SEND_TIMEOUT_MS runs out
* plain strings in and out, instead of bytes

The link is anything with ESPNow's add_peer(), send() and recv(). On the
robot it is the real espnow.ESPNow(). The tests hand in a fake one.

A True from send() means the other robot's radio received the message.
Its program reads it later, with receive(). If the confirmation is lost
on the way back, send() tries again, so a message can arrive twice.
"""

import time

print("Loaded radio.py V02")


def mac_to_bytes(mac):
    """Return 'e4:b0:63:ae:5c:bc' as the six raw bytes the radio uses."""
    return bytes(int(part, 16) for part in mac.split(':'))


def mac_to_text(raw):
    """Return six raw bytes as 'e4:b0:63:ae:5c:bc', as the roster has it."""
    return ':'.join('%02x' % b for b in raw)


def _is_error(exc, name):
    """Return True if the OSError exc is the ESP-NOW error called name."""
    return name in str(exc)


class RobotRadio:
    """Send strings to other robots by bot number, and receive theirs."""

    # Every robot must use the same WiFi channel, or none of them hear
    # each other.
    CHANNEL = 1

    # How long send() keeps trying before it gives up and returns False.
    SEND_TIMEOUT_MS = 2000

    # Time between tries, so a missing robot is not flooded.
    RETRY_MS = 20

    # The most ESP-NOW carries in one message, in bytes.
    MAX_BYTES = 250

    def __init__(self, roster, link=None):
        """Use roster, bot number to MAC string, as in roster.py.

        link is the ESP-NOW object to use. Leave it out on the robot and
        start() makes the real one.
        """
        self._mac_of = {}
        self._bot_of = {}
        for number, mac in roster.items():
            self._mac_of[number] = mac_to_bytes(mac)
            self._bot_of[mac.lower()] = number
        self._link = link
        self._peers = set()

    def start(self):
        """Turn the radio on, on CHANNEL, without joining any network."""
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
            self._link.active(True)

    def send(self, bot_number, text):
        """Send text to one robot. Return True once its radio has it.

        Keeps trying for SEND_TIMEOUT_MS. False means the other robot
        never answered: it is switched off, out of range, or not running
        its radio.
        """
        mac = self._mac_for(bot_number)
        message = self._encode(text)
        if mac not in self._peers:
            self._add_peer(mac)

        started = time.ticks_ms()
        while True:
            if self._try_send(mac, message):
                return True
            waited = time.ticks_diff(time.ticks_ms(), started)
            if waited >= self.SEND_TIMEOUT_MS:
                return False
            time.sleep_ms(self.RETRY_MS)

    def receive(self):
        """Return the next message as (bot number, text), or None.

        Never waits. The bot number is None for a robot not in the
        roster. A packet that is not text, from some other ESP32 on the
        channel, is skipped.
        """
        raw_mac, raw_text = self._link.recv(0)
        if raw_text is None:
            return None
        try:
            text = raw_text.decode()
        except UnicodeError:
            return None
        return self._bot_of.get(mac_to_text(raw_mac)), text

    # --- the parts above are built from ---

    def _mac_for(self, bot_number):
        """Return the raw MAC for bot_number, or explain that it has none."""
        if bot_number not in self._mac_of:
            raise ValueError(
                "No bot %s in the roster. Registered bots: %s"
                % (bot_number, sorted(self._mac_of)))
        return self._mac_of[bot_number]

    def _encode(self, text):
        """Return text as bytes, or explain why it cannot be sent."""
        if not isinstance(text, str):
            raise TypeError("A message must be a string, not %r" % (text,))
        message = text.encode()
        if len(message) > self.MAX_BYTES:
            raise ValueError(
                "A message can be at most %d bytes; this one is %d"
                % (self.MAX_BYTES, len(message)))
        return message

    def _add_peer(self, mac):
        """Tell the radio about mac, once. Already known is fine."""
        try:
            self._link.add_peer(mac)
        except OSError as exc:
            if not _is_error(exc, "ESP_ERR_ESPNOW_EXIST"):
                raise
        self._peers.add(mac)

    def _try_send(self, mac, message):
        """Return True if one attempt landed.

        A full send buffer counts as a failed attempt. Any other radio
        error is a real fault and is raised.
        """
        try:
            return bool(self._link.send(mac, message, True))
        except OSError as exc:
            if _is_error(exc, "ESP_ERR_ESPNOW_NO_MEM"):
                return False
            raise
