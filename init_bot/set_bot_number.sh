#!/bin/bash
# set_bot_number.sh -- give the plugged-in robot its bot number, or clear
# it so the robot asks "Which bot am I?" on its next run.
#
# v01 - First version. Replaces register_bot.sh and the roster: the
#       number now lives on the robot itself, in its NVS, and robots
#       find each other over the radio.
#
# Usage:
#     ./set_bot_number.sh 7      the plugged-in robot is now Bot 7
#     ./set_bot_number.sh -c     clear it; the robot asks on its next run
#
# The number goes in the ESP32's NVS, namespace "nhs", key "bot" -- the
# same place SuperBot reads it from. NVS is not a file, so the sync, a
# wiped /workspace and Thonny all leave it alone. Clearing also drops
# "last", the robot chosen last time.
#
# Plug in exactly one robot. It reads the number back from the robot and
# prints it, so a robot that did not take it says so.
#
# Only this script changes a number once a robot has one. Students set a
# number only on a robot that has none.

# --- SOURCED, OR RUN? ---
# Same guard as initialize_robot.sh: if this file was sourced with ".",
# run it properly under bash and return, so no "exit" or "set -e" below
# ever touches the caller's shell.
__nhs_sourced=0
if [ -n "${ZSH_VERSION:-}" ]; then
    case "${ZSH_EVAL_CONTEXT:-}" in *:file*) __nhs_sourced=1 ;; esac
elif [ -n "${BASH_VERSION:-}" ]; then
    (return 0 2>/dev/null) && __nhs_sourced=1
fi

if [ "$__nhs_sourced" = 1 ]; then
    if [ -n "${BASH_VERSION:-}" ]; then
        __nhs_self="${BASH_SOURCE}"
    else
        __nhs_self="$0"
    fi
    unset __nhs_sourced
    bash "$__nhs_self" "$@"
    return $?
fi
unset __nhs_sourced

set -e

die() {
    echo "ERROR: $*"
    exit 1
}

usage() {
    echo "Usage: $0 <bot number>    or    $0 -c"
    exit 1
}

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# The highest bot number, read from SuperBot so the two never disagree.
MAX_BOTS="$(sed -nE 's/^[[:space:]]*MAX_BOTS[[:space:]]*=[[:space:]]*([0-9]+).*/\1/p' \
    "$HERE/../nhs_lib/nhs_robotics/superbot.py" | head -n 1)"
[ -n "$MAX_BOTS" ] || die "could not read MAX_BOTS from superbot.py"

[ $# -eq 1 ] || usage
if [ "$1" = "-c" ]; then
    NUMBER=""
else
    NUMBER="$1"
    case "$NUMBER" in
        ''|*[!0-9]*) die "the bot number must be a whole number, not '$NUMBER'" ;;
    esac
    NUMBER=$((10#$NUMBER))    # "07" and "7" are the same robot
    if [ "$NUMBER" -lt 1 ] || [ "$NUMBER" -gt "$MAX_BOTS" ]; then
        die "the bot number must be from 1 to $MAX_BOTS, not $NUMBER"
    fi
fi

command -v mpremote >/dev/null 2>&1 || die "mpremote is not installed"

PORTS="$(mpremote connect list 2>/dev/null | grep 'usbmodem' \
    | awk '{print $1}')" || true
COUNT="$(printf '%s' "$PORTS" | grep -c . || true)"
[ "$COUNT" -ge 1 ] || die "no robot is plugged in."
[ "$COUNT" -eq 1 ] || die "$COUNT robots are plugged in. Plug in only the
one you are numbering. Nothing was changed."

if [ -n "$NUMBER" ]; then
    CODE="import esp32
s = esp32.NVS('nhs')
s.set_i32('bot', $NUMBER)
s.commit()
print('BOT=%d' % s.get_i32('bot'))"
    WANT="BOT=$NUMBER"
else
    CODE="import esp32
s = esp32.NVS('nhs')
for key in ('bot', 'last'):
    try:
        s.erase_key(key)
    except OSError:
        pass
s.commit()
try:
    print('BOT=%d' % s.get_i32('bot'))
except OSError:
    print('BOT=none')"
    WANT="BOT=none"
fi

OUTPUT="$(mpremote connect "$PORTS" exec "$CODE" 2>&1 | tr -d '\r')" || true
GOT="$(printf '%s\n' "$OUTPUT" | grep -oE 'BOT=[a-z0-9]+' | tail -n 1)"
[ "$GOT" = "$WANT" ] || die "the robot did not confirm it. It said:
$OUTPUT"

if [ -n "$NUMBER" ]; then
    echo "This robot is now Bot $NUMBER."
else
    echo "This robot has no number. It will ask \"Which bot am I?\" on its next run."
fi
