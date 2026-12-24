# --- "SuperBot" Class ---
# MicroPython Hardware
from machine import Pin, I2C, PWM

# Third-Party / Drivers
import ssd1306
import qwiic_buzzer
from qwiic_huskylens import QwiicHuskylens
from qwiic_i2c.micropython_i2c import MicroPythonI2C


class Button:
    """
    Detects a single 'rising edge' press event.
    """
    def __init__(self, getter_func):
        self.get_value = getter_func
        self.previous_state = False

    def is_pressed(self):
        """Returns True only on the moment the button is first touched."""
        current_state = self.get_value()
        pressed = False
        if current_state and not self.previous_state:
            pressed = True
        self.previous_state = current_state
        return pressed



class OLED:
    """
    Wrapper for the SSD1306 OLED Display.
    """
    def __init__(self, i2c_driver=None):
        scl_pin = 12
        sda_pin = 11
        i2c_address = 0x3c
        oled_width = 128
        oled_height = 32
        self.i2c = None
        self.display = None

        try:
            if i2c_driver is None:
                i2c_driver = I2C(1, scl=Pin(scl_pin), sda=Pin(sda_pin), freq=400000)
            self.i2c = i2c_driver
            self.display = ssd1306.SSD1306_I2C(
                oled_width, oled_height, i2c_driver, i2c_address
            )
            self.clear()
        except Exception:
            pass

    def clear(self):
        if self.display:
            try:
                self.display.fill(0)
                self.display.show()
            except Exception:
                pass

    def show_lines(self, line1="", line2="", line3=""):
        if self.display:
            try:
                self.display.fill(0)
                self.display.text(str(line1), 0, 0)
                self.display.text(str(line2), 0, 10)
                self.display.text(str(line3), 0, 20)
                self.display.show()
            except Exception:
                pass






class Buzzer:
    def __init__(self, scl_pin=12, sda_pin=11, i2c_driver=None):
        self.frequency = 2730
        self.duration = 100
        self._buzzer = None

        # Constants (initialized to 0, populated if connected)
        self.NOTE_C4 = 0
        self.NOTE_G3 = 0
        self.NOTE_A3 = 0
        self.NOTE_B3 = 0
        self.NOTE_REST = 0
        self.EFFECT_SIREN = 0
        self.EFFECT_YES = 0
        self.EFFECT_NO = 0
        self.EFFECT_LAUGH = 0
        self.EFFECT_CRY = 0

        try:
            if i2c_driver is None:
                # Use the class directly to avoid circular dependency or import issues
                i2c_driver = MicroPythonI2C(
                    esp32_i2c=I2C(1, scl=Pin(scl_pin), sda=Pin(sda_pin))
                )

            self._buzzer = qwiic_buzzer.QwiicBuzzer(i2c_driver=i2c_driver)
            if self._buzzer.begin() is False:
                self._buzzer = None
                return

            self._volume = self._buzzer.VOLUME_LOW
            self.NOTE_C4 = self._buzzer.NOTE_C4
            self.NOTE_G3 = self._buzzer.NOTE_G3
            self.NOTE_A3 = self._buzzer.NOTE_A3
            self.NOTE_B3 = self._buzzer.NOTE_B3
            self.NOTE_REST = 0
            self.EFFECT_SIREN = 0
            self.EFFECT_YES = 2
            self.EFFECT_NO = 4
            self.EFFECT_LAUGH = 6
            self.EFFECT_CRY = 8
            self.connected = True
        except Exception:
            self._buzzer = None
            self.connected = False

    def set_frequency(self, new_frequency):
        self.frequency = new_frequency

    def set_duration(self, new_duration_ms):
        self.duration = new_duration_ms

    def on(self):
        if self._buzzer:
            try:
                self._buzzer.configure(
                    self.frequency, self.duration, self._volume
                )
                self._buzzer.on()
            except Exception:
                pass

    def off(self):
        if self._buzzer:
            try:
                self._buzzer.off()
            except Exception:
                pass

    def play_effect(self, effect_number):
        if self._buzzer:
            self._buzzer.play_sound_effect(effect_number, self._volume)




class NanoLED:
    """
    A singleton helper class to control the Alvik's onboard Nano ESP32 RGB LED.
    This ensures that there is only one controlling object for the physical LED,
    preventing hardware conflicts.
    """
    _instance = None

    # Define the GPIO pins for each color channel
    _RED_PIN = 46
    _GREEN_PIN = 0
    _BLUE_PIN = 45

    def __new__(cls):
        """Implements the singleton pattern."""
        if cls._instance is None:
            cls._instance = super(NanoLED, cls).__new__(cls)
            # Add a flag to ensure one-time initialization.
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """
        Initializes the RGB LED's state and hardware controllers.
        The _initialized flag prevents this from running more than once.
        """
        if self._initialized:
            return
            
        # Create and store the Pin objects once to be reused.
        self._red_pin_obj = Pin(self._RED_PIN, Pin.OUT)
        self._green_pin_obj = Pin(self._GREEN_PIN, Pin.OUT)
        self._blue_pin_obj = Pin(self._BLUE_PIN, Pin.OUT)
        
        # The PWM attributes will hold either PWM objects or None.
        self._red_pwm = None
        self._green_pwm = None
        self._blue_pwm = None

        # Store the current color and brightness state
        self._color = (0, 0, 0)
        self._brightness = 1.0  # Brightness as a float from 0.0 to 1.0
        
        # Start with the LED fully off and mark as initialized.
        self.off()
        self._initialized = True

    def set_color(self, r, g, b):
        """
        Sets the color of the LED using binary on/off values.
        This now works just like the Alvik's built-in LED controllers.
        
        Args:
            r (int): The red value, 1 for ON, 0 for OFF.
            g (int): The green value, 1 for ON, 0 for OFF.
            b (int): The blue value, 1 for ON, 0 for OFF.
        """
        # Convert binary (0/1) input to 8-bit (0/255) scale for internal use.
        r = 1 if r != 0 else 0
        g = 1 if g != 0 else 0
        b = 1 if b != 0 else 0
        self._color = (r * 255, g * 255, b * 255)
        self._update_led()

    # --- NEW FUNCTION ---
    def set_rgb(self, r, g, b):
        """
        Sets the color of the LED using 8-bit RGB values (0-255).
        This allows for setting any custom color.
        
        Args:
            r (int): The red value, from 0 to 255.
            g (int): The green value, from 0 to 255.
            b (int): The blue value, from 0 to 255.
        """
        # Clamp values to the valid 0-255 range to prevent errors.
        r = max(0, min(255, int(r)))
        g = max(0, min(255, int(g)))
        b = max(0, min(255, int(b)))
        
        self._color = (r, g, b)
        self._update_led()
    # --- END NEW FUNCTION ---

    def set_brightness(self, percentage):
        """
        Sets the overall brightness of the LED.
        
        Args:
            percentage (int): The brightness level, from 0 to 100.
        """
        # Clamp the value between 0 and 100
        if percentage < 0: percentage = 0
        if percentage > 100: percentage = 100
            
        self._brightness = percentage / 100.0
        self._update_led()
        
    def _init_pwm(self):
        """Internal method to initialize PWM objects if they are not already active."""
        if self._red_pwm is None:
            self._red_pwm = PWM(self._red_pin_obj, freq=1000)
            self._green_pwm = PWM(self._green_pin_obj, freq=1000)
            self._blue_pwm = PWM(self._blue_pin_obj, freq=1000)

    def _update_led(self):
        """
        Internal function to apply the current color and brightness to the LED.
        """
        self._init_pwm() # Ensure PWM controllers are active

        r, g, b = self._color
        
        # Apply the brightness factor
        bright_r = r * self._brightness
        bright_g = g * self._brightness
        bright_b = b * self._brightness
        
        # For a common anode LED, duty 1023 is OFF, and 0 is FULL BRIGHTNESS.
        duty_r = int(max(0, 1023 - (bright_r * 4)))
        duty_g = int(max(0, 1023 - (bright_g * 4)))
        duty_b = int(max(0, 1023 - (bright_b * 4)))

        # Set the duty cycle for each pin
        self._red_pwm.duty(duty_r)
        self._green_pwm.duty(duty_g)
        self._blue_pwm.duty(duty_b)

    def off(self):
        """
        Turns the LED completely off by stopping the PWM signals and driving the
        pins HIGH.
        """
        if self._red_pwm is not None:
            self._red_pwm.deinit()
            self._green_pwm.deinit()
            self._blue_pwm.deinit()
            
            self._red_pwm = None
            self._green_pwm = None
            self._blue_pwm = None
        
        # Force the pins HIGH (off state for common-anode)
        Pin(self._RED_PIN, Pin.OUT).value(1)
        Pin(self._GREEN_PIN, Pin.OUT).value(1)
        Pin(self._BLUE_PIN, Pin.OUT).value(1)
        
    def __del__(self):
        """
        Destructor to ensure the LED is turned off.
        """
        self.off()

print("Loaded peripherals.py V01")
