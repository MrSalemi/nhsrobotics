# ESP-NOW test -- can two robots talk to each other with no router?
# Version: V01
#
# Not a student project. The same file goes on both robots. At start-up:
#   OK      this robot SENDS
#   Cancel  this robot LISTENS
#
# The sender broadcasts a count twice a second. Its lights flash blue,
# on for one count and off for the next.
# The listener shows the last count on the OLED. Its lights turn green
# when messages arrive and red when nothing has been heard for 2 seconds.
# "lost" counts the numbers that never arrived.
#
# Press Cancel to stop.
#
# Run it:
#   Put this file in the robot's workspace folder, and put one line in the
#   robot's main.py:
#       import workspace.espnow_test
#   Do the same on a second robot. Power both on, press OK on one and
#   Cancel on the other.

import time

import espnow
import network
from arduino_alvik import ArduinoAlvik
from nhs_robotics import SuperBot

alvik = ArduinoAlvik()
alvik.begin()
sb = SuperBot(alvik)

CHANNEL = 1            # every robot must be on the same WiFi channel
SEND_EVERY_MS = 500
QUIET_MS = 2000
BROADCAST = b'\xff' * 6


def mac_text(mac):
    """Turn six raw bytes into aa:bb:cc:dd:ee:ff."""
    return ':'.join('%02x' % b for b in mac)


def start_radio():
    """Turn on the WiFi radio without joining any network."""
    sta = network.WLAN(network.STA_IF)
    sta.active(True)
    sta.disconnect()
    sta.config(channel=CHANNEL)
    radio = espnow.ESPNow()
    radio.active(True)
    print('My MAC:', mac_text(sta.config('mac')))
    return radio


def pick_role():
    """Wait for OK (send) or Cancel (listen)."""
    sb.update_display('ESP-NOW test', 'OK = send', 'Cancel = listen')
    while True:
        if sb.pressed('ok'):
            return 'send'
        if sb.pressed('cancel'):
            return 'listen'
        time.sleep_ms(20)


def send(radio):
    """Broadcast 1, 2, 3, ... until Cancel."""
    radio.add_peer(BROADCAST)
    count = 0
    next_send = time.ticks_ms()
    while not sb.pressed('cancel'):
        now = time.ticks_ms()
        if time.ticks_diff(now, next_send) >= 0:
            count += 1
            radio.send(BROADCAST, str(count))
            if count % 2:
                sb.light_both_leds(0, 0, 1)
            else:
                sb.light_both_leds(0, 0, 0)
            sb.update_display('SENDING', 'count %d' % count)
            print('sent', count)
            next_send = time.ticks_add(next_send, SEND_EVERY_MS)
        time.sleep_ms(10)


def listen(radio):
    """Show every count that arrives, and how many went missing."""
    last_count = None
    lost = 0
    last_heard = time.ticks_ms()
    while not sb.pressed('cancel'):
        peer, msg = radio.recv(50)      # waits at most 50 ms
        now = time.ticks_ms()
        if msg:
            count = int(msg)
            if last_count is not None and count > last_count + 1:
                lost += count - last_count - 1
            last_count = count
            last_heard = now
            sb.light_both_leds(0, 1, 0)
            sb.update_display('LISTENING', 'got %d' % count,
                              'lost %d' % lost)
            print('from', mac_text(peer), 'got', count, 'lost', lost)
        elif time.ticks_diff(now, last_heard) > QUIET_MS:
            sb.light_both_leds(1, 0, 0)


radio = start_radio()
if pick_role() == 'send':
    send(radio)
else:
    listen(radio)

sb.light_both_leds(0, 0, 0)
sb.update_display('Stopped')
print('Stopped')
