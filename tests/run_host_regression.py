# tests/run_host_regression.py
#
# The laptop half of the regression suite. V06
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
    runner.run_test("Radio: packets are read apart",
                    regression_host.test_radio_parse_packet)
    runner.run_test("Radio: send lands first try",
                    regression_host.test_radio_send_first_try)
    runner.run_test("Radio: send retries until it lands",
                    regression_host.test_radio_send_retries_until_it_lands)
    runner.run_test("Radio: send gives up after the timeout",
                    regression_host.test_radio_send_gives_up_after_the_timeout)
    runner.run_test("Radio: send refuses bad messages",
                    regression_host.test_radio_send_refuses_bad_messages)
    runner.run_test("Radio: broadcast",
                    regression_host.test_radio_broadcast)
    runner.run_test("Radio: broadcast retries a full buffer",
                    regression_host.test_radio_broadcast_retries_a_full_buffer)
    runner.run_test("Radio: receive",
                    regression_host.test_radio_receive)
    runner.run_test("Radio: learns who it hears",
                    regression_host.test_radio_learns_who_it_hears)
    runner.run_test("Radio: a duplicate number is caught",
                    regression_host.test_radio_duplicate_number)
    runner.run_test("Radio: a held message comes out first",
                    regression_host.test_radio_hold_comes_out_first)
    runner.run_test("Radio: announce and hello",
                    regression_host.test_radio_announce_and_hello)
    runner.run_test("Radio: raises real radio errors",
                    regression_host.test_radio_raises_real_radio_errors)
    runner.run_test("Radio: SuperBot says to start the radio",
                    regression_host.test_superbot_radio_needs_starting)
    runner.run_test("Radio: start() sets the mailbox",
                    regression_host.test_radio_start_sets_the_mailbox)
    runner.run_test("Radio: start() on the robot",
                    regression_host.test_radio_start_on_the_robot)
    runner.run_test("Radio: SuperBot starts the radio once",
                    regression_host.test_superbot_start_radio_once)
    runner.run_test("Radio: SuperBot receive() shows a duplicate",
                    regression_host.test_superbot_receive_shows_a_duplicate)
    runner.run_test("Memory: get, put, forget",
                    regression_host.test_memory_get_put_forget)
    runner.run_test("Memory: a robot keeps its number",
                    regression_host.test_superbot_keeps_its_number)
    runner.run_test("Memory: a robot with no number asks",
                    regression_host.test_superbot_asks_with_no_number)
    runner.run_test("Pairing: Up and Down wrap and skip",
                    regression_host.test_next_bot_wraps_and_skips)

    print("\n--- Running Robot Sync Tests ---")
    import regression_initbot
    runner.run_test("Sync: a broken symlink stops the run",
                    regression_initbot.test_a_broken_symlink_stops_the_run)
    runner.run_test("Sync: the error says how to fix it",
                    regression_initbot.test_the_error_says_how_to_fix_it)
    runner.run_test("Sync: a healthy tree is not blocked",
                    regression_initbot.test_a_healthy_tree_is_not_blocked)
    runner.run_test(
        "Sync: no single-bracket ==",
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
    runner.run_test(
        "Firmware: needs a file or a firmware folder",
        regression_initbot.test_firmware_needs_a_file_or_a_firmware_folder)
    runner.run_test("Firmware: refuses two files",
                    regression_initbot.test_firmware_refuses_two_files)
    runner.run_test(
        "Firmware: picks the newest in the folder",
        regression_initbot.test_firmware_picks_the_newest_in_the_folder)
    runner.run_test(
        "Firmware: skips a name that is not a version",
        regression_initbot.test_firmware_skips_a_name_that_is_not_a_version)
    runner.run_test(
        "Firmware: a named file beats the folder",
        regression_initbot.test_firmware_named_file_beats_the_folder)
    runner.run_test(
        "Firmware: the folder is init_bot/firmware",
        regression_initbot.test_firmware_folder_is_init_bot_firmware)
    runner.run_test("Firmware: refuses a missing file",
                    regression_initbot.test_firmware_refuses_a_missing_file)
    runner.run_test(
        "Firmware: copies, flashes, cleans, resets",
        regression_initbot.test_firmware_copies_flashes_cleans_and_resets)
    runner.run_test(
        "Firmware: reports a flash that did not finish",
        regression_initbot.test_firmware_reports_a_flash_that_did_not_finish)
    runner.run_test(
        "Firmware: sourcing does not kill the shell",
        regression_initbot.test_firmware_sourcing_does_not_kill_the_shell)
    runner.run_test("Setup: numbers, then syncs",
                    regression_initbot.test_setup_numbers_then_syncs)
    runner.run_test("Setup: passes -c and -d on",
                    regression_initbot.test_setup_passes_clean_and_tree)
    runner.run_test("Setup: a failed number syncs nothing",
                    regression_initbot.test_setup_stops_when_numbering_fails)
    runner.run_test("Setup: needs exactly one robot",
                    regression_initbot.test_setup_needs_exactly_one_robot)
    runner.run_test("Setup: needs a bot number",
                    regression_initbot.test_setup_needs_a_bot_number)
    runner.run_test(
        "Setup: sourcing does not kill the shell",
        regression_initbot.test_setup_sourcing_does_not_kill_the_shell)
    runner.run_test("Number: written and read back",
                    regression_initbot.test_number_is_written_and_read_back)
    runner.run_test("Number: cleared",
                    regression_initbot.test_number_is_cleared)
    runner.run_test("Number: refuses bad numbers",
                    regression_initbot.test_number_refuses_bad_numbers)
    runner.run_test("Number: needs exactly one robot",
                    regression_initbot.test_number_needs_exactly_one_robot)
    runner.run_test("Number: no answer is an error",
                    regression_initbot.test_number_not_confirmed_is_an_error)
    runner.run_test(
        "Number: sourcing does not kill the shell",
        regression_initbot.test_number_sourcing_does_not_kill_the_shell)
    runner.run_test("All: green only after each sync",
                    regression_initbot.test_all_lights_green_after_each_sync)
    runner.run_test("All: a robot left in is synced once",
                    regression_initbot.test_all_syncs_a_robot_once)
    runner.run_test("All: a swapped-in robot is synced",
                    regression_initbot.test_all_picks_up_a_swapped_robot)
    runner.run_test(
        "All: a failed sync is red and the rest go on",
        regression_initbot.test_all_a_failed_sync_is_red_and_the_rest_go_on)
    runner.run_test("All: names the bot number",
                    regression_initbot.test_all_names_the_bot_number)
    runner.run_test(
        "All: sourcing does not kill the shell",
        regression_initbot.test_all_sourcing_does_not_kill_the_shell)

    print("\n--- Running BMA400 Tests ---")
    import regression_bma400
    for name, func in regression_bma400.TESTS:
        runner.run_test(name, func)

    print("\n--- Running Alvik Doctor Tests ---")
    import regression_doctor
    for name, func in regression_doctor.TESTS:
        runner.run_test(name, func)

    print("\n--- Running Guide Tests ---")
    import regression_guides
    runner.run_test("Guides: P09-P12 quoted patterns match their projects",
                    regression_guides.test_quoted_patterns_match_their_projects)
    runner.run_test("Guides: P09-P12 named constants exist",
                    regression_guides.test_named_constants_exist)
    runner.run_test("Guides: the guide checks can fail",
                    regression_guides.test_the_checks_can_fail)

    print("\n--- Running Pairing Tests (several robots) ---")
    import regression_pairing
    for name, func in regression_pairing.TESTS:
        runner.run_test(name, func)

    print("\n--- Running Solution Tests (testbench) ---")
    from run_solution_regression import TESTS as SOLUTION_TESTS
    for name, func in SOLUTION_TESTS:
        runner.run_test(name, func)

    runner.print_summary()
    return 1 if runner.fails else 0


if __name__ == "__main__":
    sys.exit(main())
