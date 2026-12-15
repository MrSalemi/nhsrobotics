#!/bin/bash
# setup_bot.sh -- set up one robot: give it the number printed on it,
# then load the class software onto it.
#
# v02 - The number goes on the robot, with set_bot_number.sh, instead of
#       into the roster. -f is gone: setting a number always replaces it.
# v01 - First version.
#
# Usage:
#     ./setup_bot.sh 7                  number it Bot 7, sync nhs_robot
#     ./setup_bot.sh -c 7               also wipe /workspace and main.py
#     ./setup_bot.sh -d phy_robot 7     sync a different tree
#
# Plug in exactly one robot.
#
# Numbering comes first. If it fails, nothing is synced.
#
# SET_NUMBER=<path> and INITIALIZE=<path> override the two scripts it
# runs. The tests use them.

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
    echo "Usage: $0 [-c] [-d <tree>] <bot number>"
    exit 1
}

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SET_NUMBER="${SET_NUMBER:-$HERE/set_bot_number.sh}"
INITIALIZE="${INITIALIZE:-$HERE/initialize_robot.sh}"

CLEAN=""
TREE="nhs_robot"
NUMBER=""
while [ $# -gt 0 ]; do
    case "$1" in
        -c) CLEAN="-c"; shift ;;
        -d) [ $# -ge 2 ] || usage; TREE="$2"; shift 2 ;;
        -*) usage ;;
        *)
            [ -z "$NUMBER" ] || usage
            NUMBER="$1"; shift ;;
    esac
done

[ -n "$NUMBER" ] || usage
case "$NUMBER" in
    *[!0-9]*) die "the bot number must be a whole number, not '$NUMBER'" ;;
esac

# A tree name is looked for beside this script, so "-d phy_robot" works
# from any folder.
if [ -d "$HERE/$TREE" ]; then
    TREE="$HERE/$TREE"
fi
[ -d "$TREE" ] || die "no source tree called '$TREE'"

command -v mpremote >/dev/null 2>&1 || die "mpremote is not installed"

PORTS="$(mpremote connect list 2>/dev/null | grep 'usbmodem' \
    | awk '{print $1}')" || true
COUNT="$(printf '%s' "$PORTS" | grep -c . || true)"
[ "$COUNT" -ge 1 ] || die "no robot is plugged in."
[ "$COUNT" -eq 1 ] || die "$COUNT robots are plugged in. Plug in only the
one you are setting up. Nothing was changed."

echo "=== 1. Number it Bot $NUMBER ==="
"$SET_NUMBER" "$NUMBER"

echo ""
echo "=== 2. Load $(basename "$TREE") onto bot $NUMBER ==="
"$INITIALIZE" -d "$TREE" -p "$PORTS" $CLEAN

echo ""
echo "Bot $NUMBER is set up."
