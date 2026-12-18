#!/bin/bash
# initialize_all.sh -- sync every robot that is plugged in, and keep
# watching for more until Ctrl-C.
#
# v04 - Keeps watching. When a robot is done, its Nano LED (the small
#       light by the USB port) turns green, and the line printed names
#       its bot number if it has one. Unplug it and plug in the next.
#       A robot whose sync failed turns red and is not retried until it
#       is unplugged. Runs from any folder, and is safe to source.
# v03 - Added support for passing the --clean-workspace flag to
#       individual robots.
#
# Usage:
#     ./initialize_all.sh -d nhs_robot        sync every robot plugged in
#     ./initialize_all.sh -c -d nhs_robot     also wipe /workspace and main.py
#
# A robot is synced once per plugging-in. Unplug it and plug it back in
# to sync it again.
#
# INITIALIZE=<path>, POLL_SECONDS=<n> and MAX_POLLS=<n> are for the
# tests: the sync script to run, the wait between looks, and how many
# looks before stopping on its own.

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
    echo "Usage: $0 [-c] -d <tree>"
    exit 1
}

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INITIALIZE="${INITIALIZE:-$HERE/initialize_robot.sh}"
POLL_SECONDS="${POLL_SECONDS:-2}"
MAX_POLLS="${MAX_POLLS:-0}"

SOURCE_DIR=""
CLEAN=""
while [ $# -gt 0 ]; do
    case "$1" in
        -d|--dir) [ $# -ge 2 ] || usage; SOURCE_DIR="$2"; shift 2 ;;
        -c|--clean-workspace) CLEAN="-c"; shift ;;
        *) usage ;;
    esac
done

echo "Running initialize_all.sh - v04"
[ -n "$SOURCE_DIR" ] || usage

# A tree name is looked for beside this script, so "-d nhs_robot" works
# from any folder.
if [ ! -d "$SOURCE_DIR" ] && [ -d "$HERE/$SOURCE_DIR" ]; then
    SOURCE_DIR="$HERE/$SOURCE_DIR"
fi
[ -d "$SOURCE_DIR" ] || die "no source tree called '$SOURCE_DIR'"

command -v mpremote >/dev/null 2>&1 || die "mpremote is not installed"

# --- THE LIGHT ---
# The Nano LED is common anode: a pin driven low is a colour that is on.
# Red is pin 46, green 0, blue 45. The robot is not reset after this, so
# the light stays on until it is unplugged. The same call reads the bot
# number from NVS, where set_bot_number.sh and the robot keep it.
light() {
    port="$1"
    red="$2"
    green="$3"
    code="from machine import Pin
Pin(46, Pin.OUT).value($red)
Pin(0, Pin.OUT).value($green)
Pin(45, Pin.OUT).value(1)
import esp32
try:
    print('BOT=%d' % esp32.NVS('nhs').get_i32('bot'))
except OSError:
    print('BOT=none')"
    mpremote connect "$port" exec "$code" 2>/dev/null | tr -d '\r' \
        | grep -oE 'BOT=[0-9]+' | tail -n 1 | cut -d= -f2 || true
}

name_of() {
    if [ -n "$2" ]; then
        echo "Bot $2 on $1"
    else
        echo "$1"
    fi
}

SYNCED=0
FAILED=0
trap 'echo ""; echo "Stopped. $SYNCED synced, $FAILED failed."; exit 0' INT

# Ports handled since they were plugged in. A port that disappears is
# forgotten, so the next robot plugged into it counts as new.
HANDLED=" "
WAITING_SAID=0
POLLS=0

while :; do
    PORTS=" $(mpremote connect list 2>/dev/null | grep 'usbmodem' \
        | awk '{print $1}' | tr '\n' ' ') " || PORTS=" "

    KEEP=" "
    for port in $HANDLED; do
        case "$PORTS" in *" $port "*) KEEP="$KEEP$port " ;; esac
    done
    HANDLED="$KEEP"

    for port in $PORTS; do
        case "$HANDLED" in *" $port "*) continue ;; esac
        echo "------------------------------------------"
        echo "Syncing the robot on $port"
        if "$INITIALIZE" -d "$SOURCE_DIR" -p "$port" $CLEAN; then
            number="$(light "$port" 1 0)"
            SYNCED=$((SYNCED + 1))
            echo "DONE: $(name_of "$port" "$number"). Its light is green."
        else
            number="$(light "$port" 0 1)"
            FAILED=$((FAILED + 1))
            echo "FAILED: $(name_of "$port" "$number"). Its light is red."
        fi
        HANDLED="$HANDLED$port "
        WAITING_SAID=0
    done

    if [ "$WAITING_SAID" = 0 ]; then
        echo ""
        echo "Swap in the next robot, or press Ctrl-C to stop."
        WAITING_SAID=1
    fi

    POLLS=$((POLLS + 1))
    if [ "$MAX_POLLS" -gt 0 ] && [ "$POLLS" -ge "$MAX_POLLS" ]; then
        echo "Stopped. $SYNCED synced, $FAILED failed."
        exit 0
    fi
    sleep "$POLL_SECONDS"
done
