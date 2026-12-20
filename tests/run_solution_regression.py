# tests/run_solution_regression.py
#
# The solution-level regression. V03
#
#     python3 tests/run_solution_regression.py
#     python3 tests/run_solution_regression.py -v      # coverage report too
#
# Runs the real files out of solutions/ inside the testbench in tests/tb/.
# No robot, no simulator, no wall-clock time -- the DUT's own sleep drives
# a simulated clock, so the whole suite finishes in well under a second.
#
# run_host_regression.py calls this too. Use this one when you are working
# on a solution and want the shorter output.

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

for path in (HERE, os.path.join(REPO, "nhs_lib")):
    if path not in sys.path:
        sys.path.insert(0, path)

from regression_utils import RegressionRunner
import regression_solutions as solutions
import regression_move as move
import regression_mars_rover as mars_rover
import regression_p12 as p12


TESTS = [
    ("Solutions: every solution compiles",
     solutions.test_every_solution_compiles),
    ("Solutions: no floor division",
     solutions.test_no_solution_uses_floor_division),
    ("Scaffolds: every scaffold compiles",
     solutions.test_every_project_scaffold_compiles),
    ("Scaffolds: every scaffold has a FLEX line",
     solutions.test_every_scaffold_has_a_flex_line),

    ("P08: stands its ground runs every state",
     solutions.test_p08_stands_its_ground_runs_the_whole_machine),
    ("P08: warns 5 s, standing still, flashing",
     solutions.test_p08_warns_for_five_seconds_standing_still_and_flashing),
    ("P08: lets a fleeing target go",
     solutions.test_p08_lets_a_fleeing_target_go),
    ("P08: the floor is not a clown",
     solutions.test_p08_floor_is_not_a_clown),
    ("P08: empty room never leaves patrol",
     solutions.test_p08_empty_room_never_leaves_patrol),
    ("P08: works with no screen", solutions.test_p08_works_with_no_screen_either),

    ("P09: stays in the ring", solutions.test_p09_stays_in_the_ring),
    ("P09: edge beats a shove", solutions.test_p09_edge_beats_a_shove),
    ("P09: waits for OK", solutions.test_p09_waits_for_ok),
    ("P09: Cancel stops it before the match",
     solutions.test_p09_cancel_stops_it_before_the_match),
    ("P09: stays in with the floor echo",
     solutions.test_p09_stays_in_with_the_floor_echo),
    ("P09: no gamepad", solutions.test_p09_has_no_gamepad),

    ("P10: races to the end, round the obstacle on the left",
     solutions.test_p10_races_to_the_end),
    ("P10: a race runs off the end", solutions.test_p10_race_runs_off_the_end),
    ("P10: Center ping-pongs end to end", solutions.test_p10_ping_pong),
    ("P10: the scaffold runs as handed out",
     solutions.test_p10_scaffold_runs),

    ("P11: plays and keeps score", solutions.test_p11_plays_and_keeps_score),
    ("P11: the screens show the picks",
     solutions.test_p11_screens_show_the_picks),
    ("P11: the result stays up", solutions.test_p11_result_stays_up),
    ("P11: magenta when they picked first",
     solutions.test_p11_magenta_when_they_picked_first),
    ("P11: duplicate picks are harmless",
     solutions.test_p11_duplicates_are_harmless),
    ("P11: ignores other robots", solutions.test_p11_ignores_other_robots),
    ("P11: the opponent quits", solutions.test_p11_opponent_quits),
    ("P11: the opponent is gone", solutions.test_p11_opponent_gone),
    ("Pair: a robot with no number asks for one",
     solutions.test_pair_asks_for_a_number),
    ("Pair: starts on the last choice",
     solutions.test_pair_starts_on_the_last_choice),
    ("Pair: remembers the choice", solutions.test_pair_remembers_the_choice),
    ("Pair: looks until the partner starts",
     solutions.test_pair_looks_until_the_partner_starts),
    ("Pair: waits to be chosen back",
     solutions.test_pair_waits_to_be_chosen_back),
    ("Pair: never with a robot that chose another",
     solutions.test_pair_never_with_a_robot_that_chose_another),
    ("Pair: Cancel goes back to choosing",
     solutions.test_pair_cancel_goes_back_to_choosing),
    ("Pair: the room goes quiet", solutions.test_pair_room_goes_quiet),
    ("Pair: announces while choosing",
     solutions.test_pair_announces_while_choosing),
    ("Pair: a duplicate number while looking",
     solutions.test_duplicate_number_while_looking),
    ("Pair: a pick sent while pairing is kept",
     solutions.test_pair_keeps_a_pick_sent_while_pairing),
    ("Pair: a duplicate number stops everything",
     solutions.test_duplicate_number_stops_everything),
    ("P11: the scaffold runs as handed out",
     solutions.test_p11_scaffold_runs),
    ("P11: WORK is marked in one place",
     solutions.test_p11_scaffold_marks_work_in_one_place),
    ("P11: the scaffold is the solution without its branches",
     solutions.test_p11_scaffold_is_the_solution_without_its_branches),

    ("Line: squares up (directed)", solutions.test_line_squares_up_from_one_approach),
    ("Line: squares up (40 generated approaches)",
     solutions.test_line_random_approaches),
    ("Line: immune to odometry scale",
     solutions.test_line_immune_to_odometry_scale),
    ("Line: reaches every state", solutions.test_line_reaches_every_state),
    ("Line: dead sensors never drive",
     solutions.test_line_dead_sensors_never_drive),
    ("Line: slow sensors still work",
     solutions.test_line_slow_sensors_still_work),
    ("Line: survives ticks_ms rollover",
     solutions.test_line_survives_clock_rollover),
    ("Line: works with no screen", solutions.test_line_works_with_no_screen),
    ("Line: Cancel stops it", solutions.test_line_cancel_stops_it),

    # Physics -- physics/move.py
    ("Move: constant holds its speed",
     move.test_constant_holds_its_speed),
    ("Move: accelerate forwards matches the profile",
     move.test_accelerate_forwards_matches_the_profile),
    ("Move: accelerate backwards slows down",
     move.test_accelerate_backwards_slows_down),
    ("Move: stopped does not move",
     move.test_stopped_does_not_move),
    ("Move: down is backwards in every mode",
     move.test_down_is_backwards_in_every_mode),
    ("Move: right steps forwards through the modes",
     move.test_right_steps_forwards_through_the_modes),
    ("Move: left steps backwards and wraps",
     move.test_left_steps_backwards_and_wraps),
    ("Move: the arrows do nothing before OK",
     move.test_the_arrows_do_nothing_before_ok),
    ("Move: the mode cannot change after OK",
     move.test_the_mode_cannot_change_after_ok),
    ("Move: the lights say which state it is in",
     move.test_the_lights_say_which_state_it_is_in),
    ("Move: the countdown flashes three times",
     move.test_the_countdown_flashes_three_times),
    ("Move: the beat holds when reads cost time",
     move.test_the_beat_holds_when_reads_cost_time),
    ("Move: the robot does not move during the countdown",
     move.test_the_robot_does_not_move_during_the_countdown),
    ("Move: the go light holds through the run",
     move.test_the_go_light_holds_through_the_run),
    ("Move: Cancel during the countdown aborts",
     move.test_cancel_during_the_countdown_aborts),
    ("Move: a run lasts 6.5 seconds",
     move.test_a_run_lasts_six_and_a_half_seconds),
    ("Move: it goes back to waiting after a run",
     move.test_it_goes_back_to_waiting_after_a_run),
    ("Move: an arrow during a run is ignored",
     move.test_an_arrow_during_a_run_is_ignored),
    ("Move: Cancel quits from selection",
     move.test_cancel_quits_from_selection),
    ("Move: Cancel quits during a run",
     move.test_cancel_quits_during_a_run),
    ("Move: the lights go out at the end",
     move.test_the_lights_go_out_at_the_end),
    ("Move: each second gets its own colour",
     move.test_each_second_gets_its_own_colour),
    ("Move: the marks are distinct and none is white",
     move.test_the_marks_are_distinct_and_none_is_white),
    ("Move: the last mark holds then goes out",
     move.test_the_last_mark_holds_then_goes_out),
    ("Move: the marks do not disturb the measurement",
     move.test_the_marks_do_not_disturb_the_measurement),
    ("Move: immune to the drive() speed error",
     move.test_immune_to_the_drive_speed_error),
    ("Move: the readings check has teeth",
     move.test_the_readings_check_has_teeth),
    ("Move: never asks for more than the robot has",
     move.test_it_never_asks_for_more_than_the_robot_has),
    ("Move: drive() is not re-issued every pass",
     move.test_drive_is_not_re_issued_every_pass),
] + mars_rover.TESTS + p12.TESTS


def main():
    verbose = "-v" in sys.argv
    print("Initializing Solution Regression Suite (no robot required)...")
    print("\n--- Running Solution Tests ---")

    runner = RegressionRunner()
    for name, func in TESTS:
        runner.run_test(name, func)

    if verbose:
        print("\n--- Coverage ---")
        print(solutions.coverage_report())

    runner.print_summary()
    return 1 if runner.fails else 0


if __name__ == "__main__":
    sys.exit(main())
