# tests/regression_initbot.py -- the robot sync scripts. V10
#
# Laptop-side tests for init_bot/initialize_robot.sh,
# init_bot/update_firmware.sh, init_bot/register_bot.sh and
# init_bot/setup_bot.sh. No robot: mpremote
# is replaced with a stub on PATH that records having been called, which
# is how these prove WHEN a check runs and not merely that it exists.
#
# Every test returns (status, message): 1 pass, 0 fail, 2 skip.
#
# The one claim worth testing: a source tree with a symlink pointing at
# nothing must stop the run before the robot is touched. That failure
# deleted the Alvik driver off a robot on 2026-09-04 and reported success,
# because the cleanup uses [ -d ] and [ -f ] to decide a remote file is
# stale and both of those follow symlinks.

import os
import re
import shutil
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SCRIPT = os.path.join(REPO, "init_bot", "initialize_robot.sh")

# The stub prints nothing that looks like a port, so once the script gets
# past the symlink check it stops at "No robot found". That is fine: the
# marker file is what these tests read, not the exit code.
MPREMOTE_STUB = """#!/bin/sh
echo "$@" >> "$MPREMOTE_MARKER"
exit 0
"""


def _have_script():
    return os.path.exists(SCRIPT)


def _run_against(source_dir):
    """Run the script with a stub mpremote. Returns (proc, mpremote_used)."""
    bindir = tempfile.mkdtemp()
    marker = os.path.join(bindir, "called.log")
    stub = os.path.join(bindir, "mpremote")
    try:
        with open(stub, "w") as handle:
            handle.write(MPREMOTE_STUB)
        os.chmod(stub, 0o755)

        env = dict(os.environ)
        env["PATH"] = bindir + os.pathsep + env.get("PATH", "")
        env["MPREMOTE_MARKER"] = marker

        proc = subprocess.run(
            ["bash", SCRIPT, "-d", source_dir],
            env=env, capture_output=True, text=True, timeout=120)
        return proc, os.path.exists(marker)
    finally:
        shutil.rmtree(bindir, ignore_errors=True)


def _tree(broken=False):
    """A miniature source tree, optionally with a dangling link.

    Shaped like the real thing: the link that breaks is one level down
    inside a linked directory, because that is where nhs_lib's submodule
    links live and a shallower check would miss them.
    """
    root = tempfile.mkdtemp()
    real_lib = os.path.join(root, "reallib")
    source = os.path.join(root, "src")
    os.makedirs(real_lib)
    os.makedirs(source)

    with open(os.path.join(real_lib, "present.py"), "w") as handle:
        handle.write("# a real file\n")
    with open(os.path.join(source, "main.py"), "w") as handle:
        handle.write("import present\n")

    # src/lib -> ../reallib, the same shape as phy_robot/lib.
    os.symlink(os.path.join("..", "reallib"), os.path.join(source, "lib"))

    # And inside it, a link standing in for arduino_alvik.
    target = "elsewhere" if broken else "present.py"
    os.symlink(target, os.path.join(real_lib, "driver.py"))

    return root, source


def test_a_broken_symlink_stops_the_run():
    """A dangling link must abort BEFORE mpremote is ever called."""
    if not _have_script():
        return 2, "initialize_robot.sh not present"
    root, source = _tree(broken=True)
    try:
        proc, used_mpremote = _run_against(source)
        if proc.returncode == 0:
            return 0, "script succeeded with a broken symlink in the tree"
        if used_mpremote:
            return 0, ("mpremote was called anyway, so the check runs too "
                       "late to protect the robot")
        if "driver.py" not in proc.stdout:
            return 0, ("the broken link was not named in the output:\n%s"
                       % proc.stdout[-600:])
        return 1, ""
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_the_error_says_how_to_fix_it():
    """Naming the problem is half a fix; the command is the other half."""
    if not _have_script():
        return 2, "initialize_robot.sh not present"
    root, source = _tree(broken=True)
    try:
        proc, _ = _run_against(source)
        if "git submodule update" not in proc.stdout:
            return 0, "the error never mentions git submodule update"
        return 1, ""
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_a_healthy_tree_is_not_blocked():
    """The guard must not stand in the way of a normal sync.

    Without this the check could be a plain `exit 1` and the test above
    would still pass.
    """
    if not _have_script():
        return 2, "initialize_robot.sh not present"
    root, source = _tree(broken=False)
    try:
        proc, used_mpremote = _run_against(source)
        if not used_mpremote:
            return 0, ("the script never reached mpremote on a tree with no "
                       "broken links:\n%s" % proc.stdout[-600:])
        return 1, ""
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_no_single_bracket_uses_double_equals():
    """`[ "$x" == "y" ]` is bash-only, and these scripts get run by zsh.

    zsh treats a word beginning with = as a command to look up, so the
    line dies with "= not found" -- and on 2026-09-04 it died half way
    through the loop that decides what to delete off the robot. `=` means
    the same thing in bash, zsh and sh. Double brackets are fine and are
    left alone.
    """
    if not _have_script():
        return 2, "initialize_robot.sh not present"
    pattern = re.compile(r'(?<!\[)\[ [^]]*[^=!<>]==')
    offenders = []
    initbot = os.path.join(REPO, "init_bot")
    for name in sorted(os.listdir(initbot)):
        if not name.endswith(".sh"):
            continue
        path = os.path.join(initbot, name)
        with open(path) as handle:
            for number, line in enumerate(handle, 1):
                if line.lstrip().startswith("#"):
                    continue
                if pattern.search(line):
                    offenders.append("%s:%d" % (name, number))
    if offenders:
        return 0, ("single-bracket == (use =): %s" % ", ".join(offenders))
    return 1, ""


def _source_it(source_dir):
    """Source the script from a shell, the way Ray calls it.

    Returns what the calling shell reported afterwards. The point is what
    survives: the shell has to still be running, and `set -e` must not
    have been left switched on in it.

    bash stands in for zsh here, since zsh is not installed on every
    machine that runs this suite. The hazard is identical -- a sourced
    file runs in the caller -- and the fix is shell-agnostic.
    """
    bindir = tempfile.mkdtemp()
    marker = os.path.join(bindir, "called.log")
    stub = os.path.join(bindir, "mpremote")
    try:
        with open(stub, "w") as handle:
            handle.write(MPREMOTE_STUB)
        os.chmod(stub, 0o755)

        env = dict(os.environ)
        env["PATH"] = bindir + os.pathsep + env.get("PATH", "")
        env["MPREMOTE_MARKER"] = marker

        script = (". '%s' -d '%s' >/dev/null 2>&1\n"
                  "echo ALIVE\n"
                  "case $- in *e*) echo ERREXIT_LEAKED ;; esac\n"
                  % (SCRIPT, source_dir))
        proc = subprocess.run(["bash", "-c", script],
                              env=env, capture_output=True, text=True,
                              timeout=120)
        return proc
    finally:
        shutil.rmtree(bindir, ignore_errors=True)


def test_sourcing_does_not_kill_the_shell():
    """`. ./initialize_robot.sh` must not close the terminal.

    Sourced, every `exit` in the script belongs to the caller's shell --
    and the symlink guard is one of them. On 2026-09-04 this shut iTerm.
    """
    if not _have_script():
        return 2, "initialize_robot.sh not present"
    root, source = _tree(broken=True)
    try:
        proc = _source_it(source)
        if "ALIVE" not in proc.stdout:
            return 0, ("the calling shell died; a sourced exit closed it "
                       "instead of ending the script")
        return 1, ""
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_sourcing_does_not_leave_errexit_on():
    """`set -e` must not survive into the caller's session.

    This is the nastier half: the script finishes, looking fine, and the
    shell is left armed so the NEXT unrelated command that returns
    nonzero closes the window.
    """
    if not _have_script():
        return 2, "initialize_robot.sh not present"
    root, source = _tree(broken=False)
    try:
        proc = _source_it(source)
        if "ALIVE" not in proc.stdout:
            return 0, "the calling shell died"
        if "ERREXIT_LEAKED" in proc.stdout:
            return 0, ("set -e was left switched on in the calling shell; "
                       "the next failing command anywhere closes it")
        return 1, ""
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_every_script_is_executable():
    """`./initialize_robot.sh` has to work, or the shebang never runs.

    Lose the executable bit and the shell says "permission denied". The
    natural next move is `zsh initialize_robot.sh`, which starts it but
    ignores `#!/bin/bash` -- so the script runs under the wrong shell and
    fails somewhere in the middle instead of at the start. That is how
    2026-09-04 went: a `sed -i` rewrote the file and dropped the bit.
    """
    if not _have_script():
        return 2, "initialize_robot.sh not present"
    initbot = os.path.join(REPO, "init_bot")
    not_executable = []
    for name in sorted(os.listdir(initbot)):
        if not name.endswith(".sh"):
            continue
        if not os.access(os.path.join(initbot, name), os.X_OK):
            not_executable.append(name)
    if not_executable:
        return 0, ("not executable, so ./%s will not run: %s -- fix with "
                   "chmod +x" % (not_executable[0], ", ".join(not_executable)))
    return 1, ""


def test_every_script_parses_under_bash():
    """A syntax error here is a robot half-synced, so catch it in the suite."""
    if not _have_script():
        return 2, "initialize_robot.sh not present"
    initbot = os.path.join(REPO, "init_bot")
    for name in sorted(os.listdir(initbot)):
        if not name.endswith(".sh"):
            continue
        proc = subprocess.run(["bash", "-n", os.path.join(initbot, name)],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            return 0, "%s: %s" % (name, proc.stderr.strip()[:300])
    return 1, ""


def test_the_real_source_trees_are_intact():
    """The three trees Ray actually syncs, checked as they are on disk.

    This is the one that would have caught 2026-09-04 before a robot was
    plugged in. It fails on a machine whose submodules are not checked
    out, which is the point.
    """
    if not _have_script():
        return 2, "initialize_robot.sh not present"
    broken = []
    for name in ("nhs_robot", "phy_robot", "eng_bot"):
        tree = os.path.join(REPO, "init_bot", name)
        if not os.path.isdir(tree):
            continue
        found = subprocess.run(
            ["find", "-L", tree, "-type", "l"],
            capture_output=True, text=True)
        broken.extend(line for line in found.stdout.split("\n") if line)
    if broken:
        relative = [os.path.relpath(path, REPO) for path in sorted(broken)]
        return 0, ("dangling links, so a sync would delete these off a "
                   "robot: %s -- run: git submodule update --init "
                   "--recursive" % ", ".join(relative))
    return 1, ""


# --- update_firmware.sh ---

FIRMWARE_SCRIPT = os.path.join(REPO, "init_bot", "update_firmware.sh")

# Records every call, one per line. "run" prints DONE, the line the
# library's flasher prints when it finishes, unless FLASH_FAILS is set.
FLASH_STUB = """#!/bin/sh
echo "$@" >> "$MPREMOTE_MARKER"
if [ "$1" = "run" ] && [ -z "$FLASH_FAILS" ]; then
    echo "STM32 FOUND"
    echo "DONE"
fi
exit 0
"""


def _flash(args, fails=False, sourced=False, fw_dir=None):
    """Run update_firmware.sh with a stub mpremote.

    fw_dir stands in for init_bot/firmware/. Left out, it is an empty
    folder, so no test ever flashes the real firmware by accident.

    Returns (proc, calls), where calls is the list of mpremote argument
    lines in the order they were made.
    """
    bindir = tempfile.mkdtemp()
    marker = os.path.join(bindir, "called.log")
    stub = os.path.join(bindir, "mpremote")
    try:
        with open(stub, "w") as handle:
            handle.write(FLASH_STUB)
        os.chmod(stub, 0o755)

        env = dict(os.environ)
        env["PATH"] = bindir + os.pathsep + env.get("PATH", "")
        env["MPREMOTE_MARKER"] = marker
        env["FIRMWARE_DIR"] = fw_dir or os.path.join(bindir, "no_firmware")
        if fails:
            env["FLASH_FAILS"] = "1"

        quoted = " ".join("'%s'" % arg for arg in args)
        if sourced:
            command = ["bash", "-c",
                       ". '%s' %s >/dev/null 2>&1\necho ALIVE\n"
                       % (FIRMWARE_SCRIPT, quoted)]
        else:
            command = ["bash", FIRMWARE_SCRIPT] + list(args)
        proc = subprocess.run(command, env=env, capture_output=True,
                              text=True, timeout=60)
        calls = []
        if os.path.exists(marker):
            with open(marker) as handle:
                calls = [line.strip() for line in handle if line.strip()]
        return proc, calls
    finally:
        shutil.rmtree(bindir, ignore_errors=True)


def _fake_bin():
    handle, path = tempfile.mkstemp(suffix=".bin")
    os.write(handle, b"firmware")
    os.close(handle)
    return path


def test_firmware_needs_a_file_or_a_firmware_folder():
    """No argument and nothing in the folder: say so, touch no robot."""
    if not os.path.exists(FIRMWARE_SCRIPT):
        return 2, "update_firmware.sh not present"
    proc, calls = _flash([])
    if proc.returncode == 0:
        return 0, "succeeded with no file and an empty folder"
    if calls:
        return 0, "called mpremote with no file: %s" % calls
    if "Usage" not in proc.stdout or "firmware_X_Y_Z.bin" not in proc.stdout:
        return 0, "did not say what was missing:\n%s" % proc.stdout
    return 1, ""


def test_firmware_refuses_two_files():
    """Two arguments is a mistake: say how to use it, touch no robot."""
    if not os.path.exists(FIRMWARE_SCRIPT):
        return 2, "update_firmware.sh not present"
    path = _fake_bin()
    try:
        proc, calls = _flash([path, path])
    finally:
        os.remove(path)
    if proc.returncode == 0 or calls or "Usage" not in proc.stdout:
        return 0, "accepted two files"
    if "no file named" in proc.stdout:
        return 0, "treated two files as none"
    return 1, ""


def _have_flasher():
    return os.path.exists(os.path.join(
        REPO, "libs_on_github", "arduino-alvik-mpy", "examples",
        "flash_firmware.py"))


def _firmware_folder(names):
    folder = tempfile.mkdtemp()
    for name in names:
        with open(os.path.join(folder, name), "w") as handle:
            handle.write(name)
    return folder


def test_firmware_picks_the_newest_in_the_folder():
    """By version number: 1_10_0 is newer than 1_9_0 and 1_2_0."""
    if not os.path.exists(FIRMWARE_SCRIPT):
        return 2, "update_firmware.sh not present"
    if not _have_flasher():
        return 2, "arduino-alvik-mpy submodule not checked out"
    folder = _firmware_folder([
        "firmware_1_1_1.bin", "firmware_1_9_0.bin", "firmware_1_10_0.bin",
        "firmware_1_2_0.bin", "firmware_0_99_99.bin", "firmware_2_x_0.bin",
        "notes.txt", "other_9_9_9.bin"])
    try:
        proc, calls = _flash([], fw_dir=folder)
        if proc.returncode != 0:
            return 0, "failed:\n%s" % proc.stdout[-600:]
        want = "fs cp %s :firmware.bin" % os.path.join(
            folder, "firmware_1_10_0.bin")
        if not calls or calls[0] != want:
            return 0, "flashed %s" % (calls[:1] or "nothing")
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_firmware_skips_a_name_that_is_not_a_version():
    """firmware_9_x_0.bin is not a version and must not win."""
    if not os.path.exists(FIRMWARE_SCRIPT):
        return 2, "update_firmware.sh not present"
    if not _have_flasher():
        return 2, "arduino-alvik-mpy submodule not checked out"
    folder = _firmware_folder(["firmware_1_1_1.bin", "firmware_9_x_0.bin"])
    try:
        proc, calls = _flash([], fw_dir=folder)
        want = "fs cp %s :firmware.bin" % os.path.join(
            folder, "firmware_1_1_1.bin")
        if not calls or calls[0] != want:
            return 0, "flashed %s\n%s" % (calls[:1] or "nothing",
                                          proc.stdout[-300:])
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_firmware_named_file_beats_the_folder():
    """A file named on the command line is the one flashed."""
    if not os.path.exists(FIRMWARE_SCRIPT):
        return 2, "update_firmware.sh not present"
    if not _have_flasher():
        return 2, "arduino-alvik-mpy submodule not checked out"
    folder = _firmware_folder(["firmware_9_9_9.bin"])
    path = _fake_bin()
    try:
        proc, calls = _flash([path], fw_dir=folder)
        if not calls or calls[0] != "fs cp %s :firmware.bin" % path:
            return 0, "flashed %s" % (calls[:1] or "nothing")
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        os.remove(path)


def test_firmware_folder_is_init_bot_firmware():
    """With no override, the script looks in init_bot/firmware/."""
    if not os.path.exists(FIRMWARE_SCRIPT):
        return 2, "update_firmware.sh not present"
    with open(FIRMWARE_SCRIPT) as handle:
        text = handle.read()
    if 'FIRMWARE_DIR="${FIRMWARE_DIR:-$HERE/firmware}"' not in text:
        return 0, "the default folder is not init_bot/firmware/"
    return 1, ""


def test_firmware_refuses_a_missing_file():
    """A typo in the file name must stop before the robot is touched."""
    if not os.path.exists(FIRMWARE_SCRIPT):
        return 2, "update_firmware.sh not present"
    proc, calls = _flash(["/no/such/firmware.bin"])
    if proc.returncode == 0:
        return 0, "succeeded with a file that does not exist"
    if calls:
        return 0, "called mpremote for a missing file: %s" % calls
    return 1, ""


def test_firmware_copies_flashes_cleans_and_resets():
    """The four mpremote steps, in order, with the file the user named."""
    if not os.path.exists(FIRMWARE_SCRIPT):
        return 2, "update_firmware.sh not present"
    if not os.path.exists(os.path.join(
            REPO, "libs_on_github", "arduino-alvik-mpy", "examples",
            "flash_firmware.py")):
        return 2, "arduino-alvik-mpy submodule not checked out"
    path = _fake_bin()
    try:
        proc, calls = _flash([path])
        if proc.returncode != 0:
            return 0, "failed on a good flash:\n%s" % proc.stdout[-600:]
        if len(calls) != 4:
            return 0, "expected 4 mpremote calls, got %s" % calls
        if calls[0] != "fs cp %s :firmware.bin" % path:
            return 0, "first call should copy the file: %s" % calls[0]
        if not (calls[1].startswith("run ")
                and calls[1].endswith("examples/flash_firmware.py")):
            return 0, "second call should run the flasher: %s" % calls[1]
        if calls[2] != "fs rm :firmware.bin":
            return 0, "third call should delete the copy: %s" % calls[2]
        if calls[3] != "reset":
            return 0, "last call should reset: %s" % calls[3]
        return 1, ""
    finally:
        os.remove(path)


def test_firmware_reports_a_flash_that_did_not_finish():
    """No DONE from the flasher means failure, and no reset after it."""
    if not os.path.exists(FIRMWARE_SCRIPT):
        return 2, "update_firmware.sh not present"
    if not os.path.exists(os.path.join(
            REPO, "libs_on_github", "arduino-alvik-mpy", "examples",
            "flash_firmware.py")):
        return 2, "arduino-alvik-mpy submodule not checked out"
    path = _fake_bin()
    try:
        proc, calls = _flash([path], fails=True)
        if proc.returncode == 0:
            return 0, "reported success when the flasher never said DONE"
        if "reset" in calls:
            return 0, "reset the robot after a failed flash"
        if "did not finish" not in proc.stdout:
            return 0, "the failure was not explained"
        return 1, ""
    finally:
        os.remove(path)


def test_firmware_sourcing_does_not_kill_the_shell():
    """`. ./update_firmware.sh` with no file must not close the terminal."""
    if not os.path.exists(FIRMWARE_SCRIPT):
        return 2, "update_firmware.sh not present"
    proc, _ = _flash([], sourced=True)
    if "ALIVE" not in proc.stdout:
        return 0, "the calling shell died; a sourced exit closed it"
    return 1, ""


# --- register_bot.sh ---

REGISTER_SCRIPT = os.path.join(REPO, "init_bot", "register_bot.sh")

# Answers "mpremote exec" the way a robot does, with a little boot noise
# and a carriage return, or with nothing useful when FAKE_MAC is empty.
MAC_STUB = """#!/bin/sh
echo "$@" >> "$MPREMOTE_MARKER"
printf 'SuperBot Init Complete.\\r\\n'
if [ -n "$FAKE_MAC" ]; then
    printf 'MAC=%s\\r\\n' "$FAKE_MAC"
else
    echo "mpremote: no device found"
fi
exit 0
"""

MAC_A = "e4:b0:63:ae:5c:bc"
MAC_B = "e4:b0:63:11:22:33"


def _record(args, mac, roster, sourced=False):
    """Run register_bot.sh against a stub robot. Returns (proc, called)."""
    bindir = tempfile.mkdtemp()
    marker = os.path.join(bindir, "called.log")
    stub = os.path.join(bindir, "mpremote")
    try:
        with open(stub, "w") as handle:
            handle.write(MAC_STUB)
        os.chmod(stub, 0o755)

        env = dict(os.environ)
        env["PATH"] = bindir + os.pathsep + env.get("PATH", "")
        env["MPREMOTE_MARKER"] = marker
        env["FAKE_MAC"] = mac
        env["ROSTER"] = roster

        quoted = " ".join("'%s'" % arg for arg in args)
        if sourced:
            command = ["bash", "-c",
                       ". '%s' %s >/dev/null 2>&1\necho ALIVE\n"
                       % (REGISTER_SCRIPT, quoted)]
        else:
            command = ["bash", REGISTER_SCRIPT] + list(args)
        proc = subprocess.run(command, env=env, capture_output=True,
                              text=True, timeout=60)
        return proc, os.path.exists(marker)
    finally:
        shutil.rmtree(bindir, ignore_errors=True)


def _robots(roster):
    """ROSTER from the module the script wrote, as (number, mac) pairs.

    The file is run as Python, the way a robot imports it, so a file
    that does not parse or has no ROSTER fails here too.
    """
    if not os.path.exists(roster):
        return []
    found = {}
    with open(roster) as handle:
        exec(handle.read(), found)
    return [(str(number), mac) for number, mac in found["ROSTER"].items()]


def _roster_dir():
    folder = tempfile.mkdtemp()
    return folder, os.path.join(folder, "roster.py")


def test_register_needs_a_bot_number():
    """No number, or not a number: refuse without touching the robot."""
    if not os.path.exists(REGISTER_SCRIPT):
        return 2, "register_bot.sh not present"
    folder, roster = _roster_dir()
    try:
        for args in ([], ["seven"], ["-3"]):
            proc, called = _record(args, MAC_A, roster)
            if proc.returncode == 0:
                return 0, "succeeded with arguments %s" % args
            if called:
                return 0, "called mpremote with arguments %s" % args
        if os.path.exists(roster):
            return 0, "wrote a roster without a valid number"
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_register_is_recorded_in_number_order():
    """Bot 12 then bot 7 gives a file with 7 first, and the right MACs."""
    if not os.path.exists(REGISTER_SCRIPT):
        return 2, "register_bot.sh not present"
    folder, roster = _roster_dir()
    try:
        proc, _ = _record(["12"], MAC_B, roster)
        if proc.returncode != 0:
            return 0, "failed to record bot 12:\n%s" % proc.stdout[-400:]
        proc, _ = _record(["07"], MAC_A, roster)
        if proc.returncode != 0:
            return 0, "failed to record bot 7:\n%s" % proc.stdout[-400:]
        robots = _robots(roster)
        if robots != [("7", MAC_A), ("12", MAC_B)]:
            return 0, "roster reads %s" % robots
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_register_same_robot_twice_is_fine():
    """Recording the same robot under the same number adds no second line."""
    if not os.path.exists(REGISTER_SCRIPT):
        return 2, "register_bot.sh not present"
    folder, roster = _roster_dir()
    try:
        _record(["7"], MAC_A, roster)
        proc, _ = _record(["7"], MAC_A, roster)
        if proc.returncode != 0:
            return 0, "the second run failed"
        if _robots(roster) != [("7", MAC_A)]:
            return 0, "roster reads %s" % _robots(roster)
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_register_refuses_a_number_already_taken():
    """A different robot under a number already used changes nothing."""
    if not os.path.exists(REGISTER_SCRIPT):
        return 2, "register_bot.sh not present"
    folder, roster = _roster_dir()
    try:
        _record(["7"], MAC_A, roster)
        proc, _ = _record(["7"], MAC_B, roster)
        if proc.returncode == 0:
            return 0, "accepted a second robot as bot 7"
        if _robots(roster) != [("7", MAC_A)]:
            return 0, "roster changed: %s" % _robots(roster)
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_register_refuses_a_robot_already_recorded():
    """The same robot under a second number changes nothing."""
    if not os.path.exists(REGISTER_SCRIPT):
        return 2, "register_bot.sh not present"
    folder, roster = _roster_dir()
    try:
        _record(["7"], MAC_A, roster)
        proc, _ = _record(["8"], MAC_A, roster)
        if proc.returncode == 0:
            return 0, "accepted bot 7 again as bot 8"
        if _robots(roster) != [("7", MAC_A)]:
            return 0, "roster changed: %s" % _robots(roster)
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_register_no_robot_means_no_change():
    """No MAC in mpremote's output: fail, and leave the roster alone."""
    if not os.path.exists(REGISTER_SCRIPT):
        return 2, "register_bot.sh not present"
    folder, roster = _roster_dir()
    try:
        _record(["7"], MAC_A, roster)
        proc, _ = _record(["8"], "", roster)
        if proc.returncode == 0:
            return 0, "succeeded with no robot answering"
        if _robots(roster) != [("7", MAC_A)]:
            return 0, "roster changed: %s" % _robots(roster)
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_register_sourcing_does_not_kill_the_shell():
    """`. ./register_bot.sh` with no number must not close the terminal."""
    if not os.path.exists(REGISTER_SCRIPT):
        return 2, "register_bot.sh not present"
    folder, roster = _roster_dir()
    try:
        proc, _ = _record([], MAC_A, roster, sourced=True)
        if "ALIVE" not in proc.stdout:
            return 0, "the calling shell died; a sourced exit closed it"
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_register_roster_is_a_module_with_int_keys():
    """ROSTER maps whole numbers to MAC strings, in number order."""
    if not os.path.exists(REGISTER_SCRIPT):
        return 2, "register_bot.sh not present"
    folder, roster = _roster_dir()
    try:
        _record(["12"], MAC_B, roster)
        _record(["7"], MAC_A, roster)
        found = {}
        with open(roster) as handle:
            exec(handle.read(), found)
        if found.get("ROSTER") != {7: MAC_A, 12: MAC_B}:
            return 0, "ROSTER is %r" % found.get("ROSTER")
        if list(found["ROSTER"]) != [7, 12]:
            return 0, "not in number order: %r" % list(found["ROSTER"])
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_register_writes_the_library_roster():
    """With no ROSTER override, register_bot.sh writes the roster SuperBot reads.

    Read from the script rather than run, so the real roster is never
    touched by the suite.
    """
    if not os.path.exists(REGISTER_SCRIPT):
        return 2, "register_bot.sh not present"
    with open(REGISTER_SCRIPT) as handle:
        text = handle.read()
    match = re.search(r'ROSTER="\$\{ROSTER:-\$HERE/([^}]+)\}"', text)
    if not match:
        return 0, "no default ROSTER path found in register_bot.sh"
    default = os.path.normpath(
        os.path.join(REPO, "init_bot", match.group(1)))
    wanted = os.path.join(REPO, "nhs_lib", "nhs_robotics", "roster.py")
    if default != wanted:
        return 0, "writes %s, but SuperBot reads %s" % (
            os.path.relpath(default, REPO), os.path.relpath(wanted, REPO))
    return 1, ""


def test_register_force_replaces_a_number():
    """-f gives a taken number to the plugged-in robot."""
    if not os.path.exists(REGISTER_SCRIPT):
        return 2, "register_bot.sh not present"
    folder, roster = _roster_dir()
    try:
        _record(["3"], MAC_B, roster)
        _record(["7"], MAC_A, roster)
        new_nano = "e4:b0:63:99:88:77"
        proc, _ = _record(["-f", "7"], new_nano, roster)
        if proc.returncode != 0:
            return 0, "-f failed:\n%s" % proc.stdout[-400:]
        if _robots(roster) != [("3", MAC_B), ("7", new_nano)]:
            return 0, "roster reads %s" % _robots(roster)
        if "Bot 7 was the robot with MAC %s" % MAC_A not in proc.stdout:
            return 0, "did not say what it replaced:\n%s" % proc.stdout
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_register_force_moves_a_robot():
    """-f on a robot recorded elsewhere drops its old number."""
    if not os.path.exists(REGISTER_SCRIPT):
        return 2, "register_bot.sh not present"
    folder, roster = _roster_dir()
    try:
        _record(["3"], MAC_B, roster)
        _record(["7"], MAC_A, roster)
        proc, _ = _record(["-f", "8"], MAC_A, roster)
        if proc.returncode != 0:
            return 0, "-f failed:\n%s" % proc.stdout[-400:]
        if _robots(roster) != [("3", MAC_B), ("8", MAC_A)]:
            return 0, "roster reads %s" % _robots(roster)
        if ("This robot was bot 7. It is now bot 8. "
                "Bot 7 is removed from the roster.") not in proc.stdout:
            return 0, "did not say it dropped bot 7:\n%s" % proc.stdout
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_register_refusal_names_the_fix():
    """Without -f, the refusal tells you about -f."""
    if not os.path.exists(REGISTER_SCRIPT):
        return 2, "register_bot.sh not present"
    folder, roster = _roster_dir()
    try:
        _record(["7"], MAC_A, roster)
        proc, _ = _record(["7"], MAC_B, roster)
        if "-f 7" not in proc.stdout:
            return 0, "the refusal does not mention -f"
        return 1, ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


# --- setup_bot.sh ---

SETUP_SCRIPT = os.path.join(REPO, "init_bot", "setup_bot.sh")
NHS_ROBOT = os.path.join(REPO, "init_bot", "nhs_robot")

# Answers "mpremote connect list" with FAKE_PORTS robots plugged in.
PORTS_STUB = """#!/bin/sh
i=0
while [ "$i" -lt "${FAKE_PORTS:-0}" ]; do
    echo "/dev/cu.usbmodem110$i 1234 2341:056b Arduino Nano ESP32"
    i=$((i + 1))
done
exit 0
"""

# Stands in for register_bot.sh and initialize_robot.sh: logs its name
# and arguments, and fails when its name is in FAIL.
STEP_STUB = """#!/bin/sh
name=$(basename "$0")
echo "$name $*" >> "$STEP_LOG"
case " $FAIL " in *" $name "*) exit 1 ;; esac
exit 0
"""


def _setup(args, ports=1, fail="", sourced=False):
    """Run setup_bot.sh with stub steps. Returns (proc, steps run)."""
    bindir = tempfile.mkdtemp()
    log = os.path.join(bindir, "steps.log")
    try:
        for name, body in (("mpremote", PORTS_STUB),
                           ("register", STEP_STUB),
                           ("initialize", STEP_STUB)):
            path = os.path.join(bindir, name)
            with open(path, "w") as handle:
                handle.write(body)
            os.chmod(path, 0o755)

        env = dict(os.environ)
        env["PATH"] = bindir + os.pathsep + env.get("PATH", "")
        env["FAKE_PORTS"] = str(ports)
        env["STEP_LOG"] = log
        env["FAIL"] = fail
        env["REGISTER"] = os.path.join(bindir, "register")
        env["INITIALIZE"] = os.path.join(bindir, "initialize")

        quoted = " ".join("'%s'" % arg for arg in args)
        if sourced:
            command = ["bash", "-c",
                       ". '%s' %s >/dev/null 2>&1\necho ALIVE\n"
                       "case $- in *e*) echo ERREXIT_LEAKED ;; esac\n"
                       % (SETUP_SCRIPT, quoted)]
        else:
            command = ["bash", SETUP_SCRIPT] + list(args)
        proc = subprocess.run(command, env=env, capture_output=True,
                              text=True, timeout=60)
        steps = []
        if os.path.exists(log):
            with open(log) as handle:
                steps = handle.read().splitlines()
        return proc, steps
    finally:
        shutil.rmtree(bindir, ignore_errors=True)


def test_setup_registers_then_syncs():
    """Register first, then sync nhs_robot to the one port found."""
    if not os.path.exists(SETUP_SCRIPT):
        return 2, "setup_bot.sh not present"
    proc, steps = _setup(["7"])
    if proc.returncode != 0:
        return 0, "failed:\n%s" % proc.stdout[-400:]
    want = ["register 7",
            "initialize -d %s -p /dev/cu.usbmodem1100" % NHS_ROBOT]
    if steps != want:
        return 0, "ran %s" % steps
    return 1, ""


def test_setup_passes_force_clean_and_tree():
    """-f goes to register, -c and -d go to the sync."""
    if not os.path.exists(SETUP_SCRIPT):
        return 2, "setup_bot.sh not present"
    proc, steps = _setup(["-f", "-c", "-d", "phy_robot", "7"])
    if proc.returncode != 0:
        return 0, "failed:\n%s" % proc.stdout[-400:]
    tree = os.path.join(REPO, "init_bot", "phy_robot")
    want = ["register -f 7",
            "initialize -d %s -p /dev/cu.usbmodem1100 -c" % tree]
    if steps != want:
        return 0, "ran %s" % steps
    return 1, ""


def test_setup_stops_when_register_fails():
    """A refused registration means nothing is synced."""
    if not os.path.exists(SETUP_SCRIPT):
        return 2, "setup_bot.sh not present"
    proc, steps = _setup(["7"], fail="register")
    if proc.returncode == 0:
        return 0, "reported success after register failed"
    if steps != ["register 7"]:
        return 0, "ran %s" % steps
    return 1, ""


def test_setup_needs_exactly_one_robot():
    """None plugged in, or two: refuse before either step runs."""
    if not os.path.exists(SETUP_SCRIPT):
        return 2, "setup_bot.sh not present"
    for ports in (0, 2):
        proc, steps = _setup(["7"], ports=ports)
        if proc.returncode == 0:
            return 0, "succeeded with %d robots plugged in" % ports
        if steps:
            return 0, "ran %s with %d robots plugged in" % (steps, ports)
    return 1, ""


def test_setup_needs_a_bot_number():
    """No number, a word, or a bad tree: refuse before either step runs."""
    if not os.path.exists(SETUP_SCRIPT):
        return 2, "setup_bot.sh not present"
    for args in ([], ["seven"], ["7", "8"], ["-d", "no_such_tree", "7"]):
        proc, steps = _setup(args)
        if proc.returncode == 0:
            return 0, "succeeded with arguments %s" % args
        if steps:
            return 0, "ran %s with arguments %s" % (steps, args)
    return 1, ""


def test_setup_sourcing_does_not_kill_the_shell():
    """`. ./setup_bot.sh 7` must not close the terminal or leave set -e."""
    if not os.path.exists(SETUP_SCRIPT):
        return 2, "setup_bot.sh not present"
    proc, _ = _setup(["7"], ports=0, sourced=True)
    if "ALIVE" not in proc.stdout:
        return 0, "the calling shell died"
    if "ERREXIT_LEAKED" in proc.stdout:
        return 0, "set -e was left switched on in the calling shell"
    return 1, ""


# --- initialize_robot.sh: the roster check ---

# One robot on a port. "exec" answers with FAKE_MAC, as a robot does,
# with boot noise and carriage returns. Every call is logged, so a test
# can prove nothing touched the robot after a refusal.
ROBOT_STUB = """#!/bin/sh
printf '%s' "$*" | tr '\\n' ' ' >> "$MPREMOTE_MARKER"
echo >> "$MPREMOTE_MARKER"
case "$*" in
    "connect list")
        echo "/dev/cu.usbmodem1101 1234 2341:056b Arduino Nano ESP32" ;;
    *" exec "*)
        printf 'SuperBot Init Complete.\\r\\n'
        if [ -n "$FAKE_MAC" ]; then
            printf 'MAC=%s\\r\\n' "$FAKE_MAC"
        fi ;;
esac
exit 0
"""

ROSTER_WITH_7 = 'ROSTER = {\n    7: "%s",\n}\n' % MAC_A


def _sync_one(mac, roster_text):
    """Run initialize_robot.sh on a healthy tree against a stub robot.
    Returns (proc, the mpremote calls made)."""
    root, source = _tree(broken=False)
    bindir = tempfile.mkdtemp()
    marker = os.path.join(bindir, "called.log")
    roster = os.path.join(bindir, "roster.py")
    try:
        stub = os.path.join(bindir, "mpremote")
        with open(stub, "w") as handle:
            handle.write(ROBOT_STUB)
        os.chmod(stub, 0o755)
        with open(roster, "w") as handle:
            handle.write(roster_text)

        env = dict(os.environ)
        env["PATH"] = bindir + os.pathsep + env.get("PATH", "")
        env["MPREMOTE_MARKER"] = marker
        env["FAKE_MAC"] = mac
        env["ROSTER"] = roster
        proc = subprocess.run(["bash", SCRIPT, "-d", source], env=env,
                              capture_output=True, text=True, timeout=120)
        calls = []
        if os.path.exists(marker):
            with open(marker) as handle:
                calls = handle.read().splitlines()
        return proc, calls
    finally:
        shutil.rmtree(bindir, ignore_errors=True)
        shutil.rmtree(root, ignore_errors=True)


def _touched_robot(calls):
    """Calls past the port search and the MAC read."""
    return [call for call in calls
            if call != "connect list" and " exec " not in " %s " % call]


def test_sync_refuses_a_robot_not_in_the_roster():
    """An unregistered robot stops the sync before the robot changes,
    and the error says how to register it."""
    if not _have_script():
        return 2, "initialize_robot.sh not present"
    proc, calls = _sync_one(MAC_B, ROSTER_WITH_7)
    if proc.returncode == 0:
        return 0, "synced a robot that is not in the roster"
    if _touched_robot(calls):
        return 0, "touched the robot first: %s" % _touched_robot(calls)[0]
    if "not in the roster" not in proc.stdout:
        return 0, "the error does not say why:\n%s" % proc.stdout[-400:]
    if "./register_bot.sh" not in proc.stdout:
        return 0, "the error does not say how to register it"
    return 1, ""


def test_sync_lets_a_registered_robot_through():
    """A robot in the roster passes the check and the sync goes on."""
    if not _have_script():
        return 2, "initialize_robot.sh not present"
    proc, calls = _sync_one(MAC_A, ROSTER_WITH_7)
    if "Bot 7 (%s)" % MAC_A not in proc.stdout:
        return 0, "did not find bot 7:\n%s" % proc.stdout[-400:]
    if not _touched_robot(calls):
        return 0, "stopped after the check"
    return 1, ""


def test_sync_refuses_when_the_mac_cannot_be_read():
    """No MAC from the robot is a stop, not a pass."""
    if not _have_script():
        return 2, "initialize_robot.sh not present"
    proc, calls = _sync_one("", ROSTER_WITH_7)
    if proc.returncode == 0:
        return 0, "synced with no MAC address"
    if _touched_robot(calls):
        return 0, "touched the robot first: %s" % _touched_robot(calls)[0]
    return 1, ""
