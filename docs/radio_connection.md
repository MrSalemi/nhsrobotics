# Radio connection: design for review

*2026-12-15. Built: `radio.py` V04, `pairing.py` V02, `memory.py` V01, `superbot.py` V08, `set_bot_number.sh` v01. Not yet run on a robot.*

Replaces the roster. Each robot keeps its own bot number, and robots find
each other over the radio. Adding or renumbering a robot no longer means
re-syncing every robot in the room.

## 1. The library: two ways to talk

| Calls | Used by | What happens |
|---|---|---|
| `pair()` + `send()` | P11 | Two robots choose each other. Messages go to one robot, with a "got it" reply. |
| `broadcast()` | Aerobics, Fireflies | Messages go to every robot. Each project decides whose messages to act on. |

| | `sb.broadcast(text)` | `sb.send(bot, text)` |
|---|---|---|
| Goes to | Every robot running the radio | One robot |
| Needs that robot's MAC | No | Yes. `pair()` learns it. |
| "Got it" reply | None. Sent once. | Yes. Keeps trying for 2 seconds. |
| Gives back | Nothing | True if it arrived, False if the robot is gone |
| Can be missed | Yes, rarely | No, unless the robot is gone |

**Every message carries the sender's bot number,** hidden from the student.
On the receiving end, `broadcast()` and `send()` look the same.

**`sb.receive()` does the same thing every time,** whatever was called
before it:

1. Take the next message out of the mailbox. If there is none, return None.
2. Read the hidden sender number, and remember that number's MAC.
3. If the number is this robot's own but came from another MAC, write
   `Another robot` / `is also Bot 7.` / `See Mr. Salemi.` on the screen,
   and flash the Nano LED red, yellow, green forever. It never returns.
4. If it is a library message (`BOT` or `HELLO`, below), drop it and go back
   to step 1.
5. Return `(sender, text)`.

It never filters by partner or leader. That is the student's
`if sender == partner:` or `if sender == leader:`.

**`sb.choose_bot(word)`** is only the choose screen: "Play Bot 3?" or
"Follow Bot 3?". It returns the number chosen, or None on Cancel. Nothing
goes over the radio. Anything that arrived while choosing is thrown away,
so a follower does not replay old moves. `pair()` uses it, and so can any project.

**The mailbox is larger.** `sb.start_radio()` sets the radio's receive
buffer well above its default. A loop that blocks in a `rotate()` or a
`sleep()` loses nothing; it only falls behind.

**Nothing runs in the background.** MicroPython runs one thing at a time.
The radio driver fills the mailbox on its own, underneath MicroPython; the
program only reads it. Every radio program calls `sb.receive()` once per
pass of its loop.

### Example: aerobics

Setup is left out, as in P03.

**Leader**

```python
gamepad = RobotGamepad(alvik)
sb.start_radio()

while not sb.held('cancel'):
    if gamepad.pressed('left'):
        sb.broadcast("LEFT")
        alvik.rotate(90)             # the leader does the move too
    elif gamepad.pressed('right'):
        sb.broadcast("RIGHT")
        alvik.rotate(-90)
    elif gamepad.pressed('cross'):
        sb.broadcast("FLASH")
        # flash the lights
    time.sleep_ms(20)
```

**Follower**

```python
sb.start_radio()
leader = sb.choose_bot("Follow")     # the screen; leader is now 3

while not sb.held('cancel'):
    message = sb.receive()           # (sender, text), or None
    if message is not None:
        sender, text = message
        if sender == leader:         # ignore every other robot
            if text == "LEFT":
                alvik.rotate(90)
            elif text == "RIGHT":
                alvik.rotate(-90)
            elif text == "FLASH":
                # flash the lights
    time.sleep_ms(20)
```

The leader never calls `sb.receive()`, because it has nothing to listen to.
The follower never calls `sb.broadcast()` or `sb.send()`, because it has
nothing to say.

While a `rotate()` runs, the robot reads nothing: not the gamepad, the
radio or Cancel. The follower's moves wait in the mailbox and are done in
order afterwards. The leader can't send faster than it moves, so followers
stay about one move behind at most.

## 2. What the student sees

**A robot with no number** (new, or just cleared) asks once:

| Line 1 | Line 2 | Line 3 | Student does |
|---|---|---|---|
| `Which bot am I?` | `Bot 1` | `Up/Down, then OK` | Up and Down to the number on the sticker, then OK |

After that it never asks again. Only Mr. Salemi can change it.

**Pairing, in P11:**

| Step | Line 1 | Line 2 | Line 3 | Student does |
|---|---|---|---|---|
| Choose | `I am Bot 7` | `Play Bot 3?` | `Up/Down, then OK` | Starts on the last partner, or Bot 1 the first time. Up and Down through Bots 1 to 20, skipping their own, then OK. Cancel ends the program. |
| Look | `Looking for` | `Bot 3...` | `Cancel: go back` | Nothing. Bot 3 has to be running the program. |
| Wait | `Found Bot 3.` | `Waiting for it` | `to choose you.` | Nothing. Bot 3 has to choose Bot 7. |
| Play | `Me 0 Bot 3: 0` | `PICKING` | `Round 1` | Play |

If both partners choose each other at about the same time, Look and Wait
flash by in a second.

**When something goes wrong:**

| What the student sees | What it means | Fix |
|---|---|---|
| Stuck on "Looking for Bot 3..." | No robot is answering as Bot 3: it is off, not running the program, or no robot has that number. It waits until Cancel. There is no time limit. | Check the number and that the partner's program is running. Cancel goes back to choosing. |
| Stuck on "Waiting for it to choose you." | The partner chose a different number | The partner chooses this robot's number |
| `Another robot` / `is also Bot 7.` / `See Mr. Salemi.` on the screen, and the Nano LED flashes red, yellow, green | Two robots have the same number | Both robots go to Mr. Salemi. He clears one. |
| "Bot 3 is gone." | Bot 3 turned off during the game | Restart both robots |

## 3. How `pair()` works

`partner = sb.pair("Play")` runs Choose, Look and Wait in its own loop, and
returns the partner's number once both robots have chosen each other. It
returns None if Cancel is pressed on the Choose screen. It never returns on
a duplicate number.

Its two jobs, both so that `send()` works afterwards:

| Job | Why |
|---|---|
| Learn the partner's MAC | `send()` goes to one MAC. A robot only learns a MAC by hearing that robot. |
| Make sure the partner chose this robot back | Otherwise picks go to a robot looking for someone else, and both wait forever. |

The library messages it uses:

| Message | Sent to | When |
|---|---|---|
| `BOT 7` | Everyone (broadcast) | About once a second, from Choose until Play |
| `HELLO 7` | The partner only | About once a second, from Look until Play |

| Step | Leaves when | Next step |
|---|---|---|
| Choose | OK pressed | Look |
| Look | It hears `BOT 3` | Wait, and starts sending `HELLO 7` to Bot 3 |
| Wait | It has heard `HELLO 3` from Bot 3 | Play. `pair()` returns 3. |
| Any step | It hears its own number from another MAC | The duplicate screen, and red, yellow, green forever |

Two rules keep one robot from playing while its partner still waits.
Both were found by the review, by running the real code for up to 20
robots on one pretend radio:

| Rule | Why |
|---|---|
| The Choose screen empties the mailbox on every pass | Old HELLOs from a robot that has since chosen someone else are thrown away. And a mailbox left unread fills up in about 25 s with 20 robots announcing; after that, packets are dropped but still reported as received. |
| Only a HELLO sent after the partner's own HELLO arrived counts | By then both robots are reading their mailboxes, so that HELLO is read, not dropped |

A message from the partner during Look or Wait also ends pairing: the
partner has finished and started its program.

Announcing only happens inside `pair()`'s own loop. Once it returns,
nothing announces again, and the room is quiet for the rest of the game.

If the partner finishes first and sends its round-1 pick while this robot
is still inside `pair()`, `pair()` keeps that message. The first
`sb.receive()` after `pair()` returns hands it back.

`broadcast()` programs never call `pair()`, never announce, and never
handshake.

A duplicate number is caught by any robot that hears its own number from
another MAC, in `pair()` or in `sb.receive()`. Both show the same screen and
the same flashing, in every project, `pair()` or `broadcast()`. Two Bot 7s that never hear
each other won't notice.

No watchdog. A partner who turns off mid-game shows up as "Bot 3 is gone."
the next time this robot sends, or as a robot waiting on yellow that the
students can see.

## 4. Where the number lives

In the ESP32's NVS: a small key-and-value store in its own part of the flash
chip, separate from the file system. Namespace `nhs`, key `bot`.

| Event | Number kept? |
|---|---|
| Program stopped, robot turned off | Yes |
| `initialize_robot.sh`, with or without `-c` | Yes. The sync only touches files. |
| A student deletes files in Thonny | Yes. NVS is not a file. |
| Firmware reflash | Unknown, and it doesn't matter. If it is lost, the robot asks. |
| `set_bot_number.sh -c` | No. That is what it is for. |

If the number is lost, nothing breaks. The robot asks "Which bot am I?".

**`esp32.NVS` has never been run on one of our robots.** The first real
check is `./set_bot_number.sh 7` and then `./set_bot_number.sh -c` on one
robot: each reads the number back from the robot.

NVS also keeps the last choice, key `last`, so the Choose screen starts
there. Clearing the number clears it too.

### `init_bot/set_bot_number.sh`

```bash
./set_bot_number.sh 7      # the plugged-in robot is now Bot 7
./set_bot_number.sh -c     # clear it; the robot asks on its next run
```

It writes with one `mpremote exec`, reads the number back, and prints it.
It refuses a number outside 1 to 20 and refuses to run with two robots
plugged in. `setup_bot.sh` calls it in place of `register_bot.sh`.

## 5. What changes in the code

| Piece | Change |
|---|---|
| `SuperBot.MAX_BOTS` | New. 20. |
| `sb.get_bot_number()` | Reads NVS. With no number, shows "Which bot am I?" and saves the answer. Never returns None. |
| `sb.start_radio()` | Sets a larger receive buffer |
| `sb.choose_bot(word)` | New. The choose screen only. |
| `sb.pair(word)` | New. Section 3. |
| `sb.broadcast(text)` | New. To every robot, no reply. |
| `sb.send(bot, text)` | Same call. Uses the MAC learned by `pair()` instead of the roster. |
| `sb.receive()` | Same call. Reads the hidden sender number, learns its MAC, checks for a duplicate, and drops `BOT` and `HELLO`. |
| `sb.get_other_bots()` | Removed |
| `radio.py` | Adds the hidden sender number, the broadcast peer, and the MAC table learned from what it hears |
| `nhs_lib/nhs_robotics/roster.py` | Deleted |
| `init_bot/register_bot.sh` and its tests | Deleted |
| `init_bot/initialize_robot.sh` | The v34 roster check comes back out (v35) |
| `init_bot/setup_bot.sh` | Calls `set_bot_number.sh` |
| P11 solution, starter file and guide | `choose_opponent()` and the "Not registered" screen go. The start-up becomes `opponent = sb.pair("Play")`. The guide's start-up paragraph changes to match. The student's state machine does not change. |

## 6. Tests

| Test | Checks |
|---|---|
| Number | No number asks once and saves; a saved number never asks; the answer stays in 1 to 20 |
| Last choice | The Choose screen starts on the last choice, and on Bot 1 the first time |
| `choose_bot()` | Returns the number chosen, None on Cancel, and sends nothing |
| `broadcast()` | Every listening robot gets `(sender, text)`; nothing waits for a reply |
| `receive()` | Hands back the right sender for both kinds; drops `BOT` and `HELLO`; never filters by sender |
| Blocking loop | A follower that blocks for a second while 20 moves arrive gets all 20, in order |
| Pair, both choose at once | Both return each other's number; `BOT` and `HELLO` stop afterwards |
| Pair, one chooses late | The early robot shows Wait until the other chooses it |
| Pair, partner chose someone else | Stays on Wait; never returns that partner |
| Pair, partner sends first | The early round-1 pick comes out of the first `receive()` |
| Cancel on Choose | `pair()` returns None and sends nothing more |
| Cancel on Look | Goes back to Choose |
| Duplicate number | Both robots show the duplicate screen and flash red, yellow, green, in `pair()` and in `receive()` |
| `set_bot_number.sh` | Writes, reads back, clears, and refuses bad numbers or two robots, with a stub `mpremote` |
| P11 | Every existing P11 test, run against the new start-up |

Each check is broken on purpose once to make sure it fails.

## 7. Decided

| Question | Answer |
|---|---|
| Does a firmware reflash erase NVS? | Not needed to go ahead. If it does, the robot asks again. |
| How fast do `BOT` and `HELLO` repeat? | Once a second |
| Where does the Choose screen start? | On the last choice. Bot 1 the first time. |
| A partner number no robot has | The robot stays on "Looking for Bot 3..." until Cancel |
| How many bots | 20, as `SuperBot.MAX_BOTS` |
| Who sets a number | The robot asks when it has none. Only Mr. Salemi's script changes or clears one. |
| P11: `send()` or `broadcast()`? | `pair()` and `send()`. A missed pick would freeze both robots. |
| Watchdog | None |
| Mailbox | Larger, set in `sb.start_radio()` |
