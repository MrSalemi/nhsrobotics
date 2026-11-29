#!/bin/bash
# record_mac.sh -- add the plugged-in robot's MAC address to the roster,
# under the bot number printed on the robot.
#
# v02 - The roster is a Python module, roster.py, holding one dictionary,
#       ROSTER, from bot number to MAC. A robot imports it instead of
#       parsing a text file.
# v01 - First version.
#
# Usage:
#     ./record_mac.sh 7
#
# Adds the entry 7: "e4:b0:63:ae:5c:bc" to ROSTER in nhs_robot/roster.py,
# kept in number order. initialize_robot.sh ships that file to every
# robot, so each robot can find its own number from its own MAC:
#
#     from roster import ROSTER
#
# The script rewrites the whole file every time, so never edit it by hand.
#
# It refuses, and changes nothing, when:
#   * that number already has a different MAC (wrong number typed, or
#     the wrong robot plugged in)
#   * that MAC is already recorded under another number
# Running it twice on the same robot with the same number is fine.
#
# ROSTER=<path> overrides where the roster lives. The tests use it.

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

if [ $# -ne 1 ]; then
    echo "Usage: $0 <bot number>"
    exit 1
fi

NUMBER="$1"
case "$NUMBER" in
    ''|*[!0-9]*) die "the bot number must be a whole number, not '$NUMBER'" ;;
esac
NUMBER=$((10#$NUMBER))    # "07" and "7" are the same robot

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROSTER="${ROSTER:-$HERE/nhs_robot/roster.py}"

command -v mpremote >/dev/null 2>&1 || die "mpremote is not installed"

READ_MAC="import network
w = network.WLAN(network.STA_IF)
w.active(True)
print('MAC=' + ':'.join('%02x' % b for b in w.config('mac')))"

OUTPUT="$(mpremote exec "$READ_MAC" 2>&1 | tr -d '\r')" || true
MAC="$(printf '%s\n' "$OUTPUT" \
    | grep -oE 'MAC=([0-9a-f]{2}:){5}[0-9a-f]{2}' | tail -1 | cut -c5-)"
[ -n "$MAC" ] || die "could not read a MAC address. Is a robot plugged in?
$OUTPUT"

# The entries already recorded, one "number mac" pair per line. Only lines
# shaped like an entry count, so the rest of the file can be anything.
ENTRIES=""
if [ -f "$ROSTER" ]; then
    ENTRIES="$(sed -nE 's/^[[:space:]]*([0-9]+):[[:space:]]*"(([0-9a-f]{2}:){5}[0-9a-f]{2})",?[[:space:]]*$/\1 \2/p' "$ROSTER")"
fi

HAS_NUMBER="$(printf '%s\n' "$ENTRIES" | awk -v n="$NUMBER" '$1 == n {print $2}')"
HAS_MAC="$(printf '%s\n' "$ENTRIES" | awk -v m="$MAC" '$2 == m {print $1}')"

if [ "$HAS_NUMBER" = "$MAC" ]; then
    echo "Bot $NUMBER is already recorded as $MAC. Nothing to do."
    exit 0
fi
[ -z "$HAS_NUMBER" ] || die "bot $NUMBER is already recorded as $HAS_NUMBER, but this robot is $MAC.
Wrong number, or the wrong robot plugged in? Nothing was changed."
[ -z "$HAS_MAC" ] || die "this robot ($MAC) is already recorded as bot $HAS_MAC.
Nothing was changed."

# Write the whole module again, robots in number order.
NEW="$ROSTER.new"
{
    echo "# roster.py -- bot number to MAC address, for every robot."
    echo "#"
    echo "# Written by init_bot/record_mac.sh, which rewrites the whole file."
    echo "# Do not edit by hand: add a robot with ./record_mac.sh <bot number>."
    echo ""
    echo "ROSTER = {"
    {
        [ -z "$ENTRIES" ] || printf '%s\n' "$ENTRIES"
        echo "$NUMBER $MAC"
    } | sort -n | awk '{printf "    %s: \"%s\",\n", $1, $2}'
    echo "}"
} > "$NEW"
mv "$NEW" "$ROSTER"

echo "Recorded bot $NUMBER as $MAC in $ROSTER"
