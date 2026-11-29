#!/bin/bash
# update_firmware.sh -- flash new firmware into the body (the STM32) of the
# Alvik plugged into USB.
#
# v01 - First version. Does by hand what the library's own
#       utilities/flash_firmware.sh does, because that script runs
#       "python3 -m mpremote", which fails on a Mac whose python3 is
#       Xcode's, and it breaks under zsh.
#
# Usage:
#     ./update_firmware.sh ~/Desktop/firmware_1_1_1.bin
#
# The robot must be switched ON. The flasher waits until it is.
#
# Steps: copy the file to the robot, run the library's flasher, check that
# it printed DONE, delete the copy off the robot, reset the Nano.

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
    echo "Usage: $0 <firmware .bin file>"
    exit 1
fi

BIN="$1"
[ -f "$BIN" ] || die "no such file: $BIN"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FLASHER="$HERE/../libs_on_github/arduino-alvik-mpy/examples/flash_firmware.py"
[ -f "$FLASHER" ] || die "the library's flasher is missing:
    $FLASHER
From the repo root run:
    git submodule update --init --recursive"

command -v mpremote >/dev/null 2>&1 || die "mpremote is not installed"

echo "Flashing $BIN"
echo "The robot must be switched ON."

mpremote fs cp "$BIN" :firmware.bin

LOG="$(mktemp)"
mpremote run "$FLASHER" | tee "$LOG"
if ! grep -q "DONE" "$LOG"; then
    rm -f "$LOG"
    die "the flash did not finish. Nothing was reset; firmware.bin is still on the robot."
fi
rm -f "$LOG"

mpremote fs rm :firmware.bin
mpremote reset

echo ""
echo "Flashed. Switch the robot off and on before running it."
