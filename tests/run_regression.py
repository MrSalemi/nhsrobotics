# tests/run_regression.py

from arduino_alvik import ArduinoAlvik
from nhs_robotics import SuperBot
import sys


if "/tests" not in sys.path:
    sys.path.append("/tests")


from regression_utils import RegressionRunner
import regression_logic
import regression_hardware
import regression_peripherals
import regression_filesystem
import regression_line_follower
import regression_host

def main():
    print("Initializing Regression Suite...")

    # Initialize base hardware
    alvik = ArduinoAlvik()
    alvik.begin()

    # Initialize SuperBot wrapper
    bot = SuperBot(alvik)

    runner = RegressionRunner()

    # Same tests run_host_regression.py runs on a laptop. They need no
    # hardware, so a robot run covers them too.
    print("\n--- Running Host Tests ---")
    runner.run_test("Host: light_both_leds", regression_host.test_light_both_leds)
    runner.run_test("Host: Stick Deadzone", regression_host.test_stick_deadzone)
    runner.run_test("Host: Gamepad held/pressed", regression_host.test_gamepad_held_and_pressed)
    runner.run_test("Host: Touch held/pressed", regression_host.test_touch_held_and_pressed)
    runner.run_test("Host: Unknown Button Name", regression_host.test_unknown_button_name_raises)

    print("\n--- Running Logic Tests ---")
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
    runner.run_test("Logic: Calculate Approach Vector", regression_logic.test_calculate_approach_vector, bot)
    runner.run_test("Logic: Logging", regression_logic.test_logging, bot)
    runner.run_test("Logic: LineFollower PID", regression_line_follower.test_line_follower_logic, bot)

    print("\n--- Running Hardware Tests ---")
    runner.run_test("Hardware: API Integrity", regression_hardware.test_api_integrity, bot)
    runner.run_test("Hardware: NanoLED", regression_hardware.test_nano_led, bot)
    runner.run_test("Hardware: Built-in LEDs", regression_hardware.test_builtin_leds, bot)
    runner.run_test("Hardware: Sensor Yaw", regression_hardware.test_sensor_yaw, bot)
    runner.run_test("Hardware: ToF Sensors", regression_hardware.test_tof, bot)
    runner.run_test("Hardware: Line Sensors", regression_hardware.test_line_sensors, bot)
    runner.run_test("Hardware: LineFollower Sensors", regression_line_follower.test_line_follower_sensors, bot)
    runner.run_test("Hardware: Touch Buttons", regression_hardware.test_buttons, bot)
    runner.run_test("Hardware: Motor Drive", regression_hardware.test_motor_drive, bot)
    runner.run_test("Hardware: Motor Rotate", regression_hardware.test_motor_rotate, bot)
    runner.run_test("Hardware: Servo Sweep", regression_hardware.test_servo, bot)

    print("\n--- Running Peripheral Tests ---")
    runner.run_test("Peripheral: Gamepad Controller Init", regression_peripherals.test_gamepad_init, bot)
    runner.run_test("Peripheral: OLED", regression_peripherals.test_oled, bot)
    runner.run_test("Peripheral: Buzzer", regression_peripherals.test_buzzer, bot)
    runner.run_test("Peripheral: HuskyLens", regression_peripherals.test_huskylens, bot)

    print("\n--- Running Filesystem Tests ---")
    runner.run_test("Filesystem: File Operations", regression_filesystem.test_filesystem_unicode, bot)

    runner.print_summary()

if __name__ == "__main__":
    main()
