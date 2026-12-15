# tests/run_host_regression.py
#
# The laptop half of the regression suite. V05
#
#     python3 tests/run_host_regression.py
#
# Runs every test that needs no robot, using the same RegressionRunner and the
# same PASS/FAIL/SKIP output as run_regression.py. Use this before flashing a
# change to nhs_lib. run_regression.py runs these too, plus everything that
# needs real hardware.

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

for path in (HERE, os.path.join(REPO, "nhs_lib")):
    if path not in sys.path:
        sys.path.insert(0, path)

from regression_utils import RegressionRunner
import regression_host


def main():
    print("Initializing Host Regression Suite (no robot required)...")

    runner = RegressionRunner()

    print("\n--- Running Host Tests ---")
    runner.run_test("Host: light_both_leds", regression_host.test_light_both_leds)
    runner.run_test("Host: Stick Deadzone", regression_host.test_stick_deadzone)
    runner.run_test("Host: Gamepad held/pressed", regression_host.test_gamepad_held_and_pressed)
    runner.run_test("Host: Touch held/pressed", regression_host.test_touch_held_and_pressed)
    runner.run_test("Host: Unknown Button Name", regression_host.test_unknown_button_name_raises)
    runner.run_test("Host: Closest valid distance", regression_host.test_closest_valid)
    runner.run_test("Host: Center touch pad", regression_host.test_center_pad)
    runner.run_test("Host: LINE_THRESHOLD splits white from black",
                    regression_host.test_line_threshold)
    runner.run_test("Host: follow_line has no kick after reset",
                    regression_host.test_follow_line_no_kick_after_reset)
    runner.run_test("Host: Missing HuskyLens is not an error",
                    regression_host.test_missing_huskylens_is_not_an_error)
    runner.run_test("Host: bot number lookup",
                    regression_host.test_lookup_bot_number)
    runner.run_test("Host: bot number is read once",
                    regression_host.test_get_bot_number_reads_once)
    runner.run_test("Host: unknown robot is warned every time",
                    regression_host.test_get_bot_number_unknown_robot)
    runner.run_test("Host: known robot gets no warning",
                    regression_host.test_known_robot_gets_no_warning)
    runner.run_test("Host: missing roster is empty",
                    regression_host.test_missing_roster_is_empty)
    runner.run_test("Host: MAC written like register_bot.sh",
                    regression_host.test_read_mac_matches_register_bot)
    runner.run_test("Host: the real roster is well formed",
                    regression_host.test_the_real_roster_is_well_formed)
    runner.run_test("Radio: send lands first try",
                    regression_host.test_radio_send_first_try)
    runner.run_test("Radio: send retries until it lands",
                    regression_host.test_radio_send_retries_until_it_lands)
    runner.run_test("Radio: send gives up after the timeout",
                    regression_host.test_radio_send_gives_up_after_the_timeout)
    runner.run_test("Radio: send refuses bad messages",
                    regression_host.test_radio_send_refuses_bad_messages)
    runner.run_test("Radio: receive",
                    regression_host.test_radio_receive)
    runner.run_test("Radio: skips a packet that is not text",
                    regression_host.test_radio_skips_a_packet_that_is_not_text)
    runner.run_test("Radio: raises real radio errors",
                    regression_host.test_radio_raises_real_radio_errors)
    runner.run_test("Radio: SuperBot says to start the radio",
                    regression_host.test_superbot_radio_needs_starting)
    runner.run_test("Radio: other bots",
                    regression_host.test_superbot_other_bots)

    print("\n--- Running Robot Sync Tests ---")
    import regression_initbot
    runner.run_test("Sync: a broken symlink stops the run",
                    regression_initbot.test_a_broken_symlink_stops_the_run)
    runner.run_test("Sync: the error says how to fix it",
                    regression_initbot.test_the_error_says_how_to_fix_it)
    runner.run_test("Sync: a healthy tree is not blocked",
                    regression_initbot.test_a_healthy_tree_is_not_blocked)
    runner.run_test("Sync: no single-bracket ==",
                    regression_initbot.test_no_single_bracket_uses_double_equals)
    runner.run_test("Sync: sourcing does not kill the shell",
                    regression_initbot.test_sourcing_does_not_kill_the_shell)
    runner.run_test("Sync: sourcing does not leave errexit on",
                    regression_initbot.test_sourcing_does_not_leave_errexit_on)
    runner.run_test("Sync: every script is executable",
                    regression_initbot.test_every_script_is_executable)
    runner.run_test("Sync: every script parses under bash",
                    regression_initbot.test_every_script_parses_under_bash)
    runner.run_test("Sync: the real source trees are intact",
                    regression_initbot.test_the_real_source_trees_are_intact)
    runner.run_test("Firmware: needs a file or a firmware folder",
                    regression_initbot.test_firmware_needs_a_file_or_a_firmware_folder)
    runner.run_test("Firmware: refuses two files",
                    regression_initbot.test_firmware_refuses_two_files)
    runner.run_test("Firmware: picks the newest in the folder",
                    regression_initbot.test_firmware_picks_the_newest_in_the_folder)
    runner.run_test("Firmware: skips a name that is not a version",
                    regression_initbot.test_firmware_skips_a_name_that_is_not_a_version)
    runner.run_test("Firmware: a named file beats the folder",
                    regression_initbot.test_firmware_named_file_beats_the_folder)
    runner.run_test("Firmware: the folder is init_bot/firmware",
                    regression_initbot.test_firmware_folder_is_init_bot_firmware)
    runner.run_test("Firmware: refuses a missing file",
                    regression_initbot.test_firmware_refuses_a_missing_file)
    runner.run_test("Firmware: copies, flashes, cleans, resets",
                    regression_initbot.test_firmware_copies_flashes_cleans_and_resets)
    runner.run_test("Firmware: reports a flash that did not finish",
                    regression_initbot.test_firmware_reports_a_flash_that_did_not_finish)
    runner.run_test("Firmware: sourcing does not kill the shell",
                    regression_initbot.test_firmware_sourcing_does_not_kill_the_shell)
    runner.run_test("Roster: needs a bot number",
                    regression_initbot.test_register_needs_a_bot_number)
    runner.run_test("Roster: recorded in number order",
                    regression_initbot.test_register_is_recorded_in_number_order)
    runner.run_test("Roster: same robot twice is fine",
                    regression_initbot.test_register_same_robot_twice_is_fine)
    runner.run_test("Roster: refuses a number already taken",
                    regression_initbot.test_register_refuses_a_number_already_taken)
    runner.run_test("Roster: refuses a robot already recorded",
                    regression_initbot.test_register_refuses_a_robot_already_recorded)
    runner.run_test("Roster: no robot means no change",
                    regression_initbot.test_register_no_robot_means_no_change)
    runner.run_test("Roster: sourcing does not kill the shell",
                    regression_initbot.test_register_sourcing_does_not_kill_the_shell)
    runner.run_test("Roster: a module of number to MAC",
                    regression_initbot.test_register_roster_is_a_module_with_int_keys)
    runner.run_test("Roster: writes the roster SuperBot reads",
                    regression_initbot.test_register_writes_the_library_roster)
    runner.run_test("Roster: -f replaces a number",
                    regression_initbot.test_register_force_replaces_a_number)
    runner.run_test("Roster: -f moves a robot",
                    regression_initbot.test_register_force_moves_a_robot)
    runner.run_test("Roster: the refusal names -f",
                    regression_initbot.test_register_refusal_names_the_fix)
    runner.run_test("Sync: refuses a robot not in the roster",
                    regression_initbot.test_sync_refuses_a_robot_not_in_the_roster)
    runner.run_test("Sync: lets a registered robot through",
                    regression_initbot.test_sync_lets_a_registered_robot_through)
    runner.run_test("Sync: no MAC address is a stop",
                    regression_initbot.test_sync_refuses_when_the_mac_cannot_be_read)
    runner.run_test("Setup: registers, then syncs",
                    regression_initbot.test_setup_registers_then_syncs)
    runner.run_test("Setup: passes -f, -c and -d on",
                    regression_initbot.test_setup_passes_force_clean_and_tree)
    runner.run_test("Setup: a failed register syncs nothing",
                    regression_initbot.test_setup_stops_when_register_fails)
    runner.run_test("Setup: needs exactly one robot",
                    regression_initbot.test_setup_needs_exactly_one_robot)
    runner.run_test("Setup: needs a bot number",
                    regression_initbot.test_setup_needs_a_bot_number)
    runner.run_test("Setup: sourcing does not kill the shell",
                    regression_initbot.test_setup_sourcing_does_not_kill_the_shell)

    print("\n--- Running Alvik Doctor Tests ---")
    import regression_doctor
    for name, func in regression_doctor.TESTS:
        runner.run_test(name, func)

    print("\n--- Running Guide Tests ---")
    import regression_guides
    runner.run_test("Guides: P09 and P10 quoted patterns match their projects",
                    regression_guides.test_quoted_patterns_match_their_projects)
    runner.run_test("Guides: P09 and P10 named constants exist",
                    regression_guides.test_named_constants_exist)
    runner.run_test("Guides: the guide checks can fail",
                    regression_guides.test_the_checks_can_fail)

    print("\n--- Running Solution Tests (testbench) ---")
    import regression_solutions
    from run_solution_regression import TESTS as SOLUTION_TESTS
    for name, func in SOLUTION_TESTS:
        runner.run_test(name, func)

    runner.print_summary()
    return 1 if runner.fails else 0


if __name__ == "__main__":
    sys.exit(main())
