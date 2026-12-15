"""Whole numbers the robot keeps through a restart. V01.

Kept in the ESP32's NVS: a small key-and-value store in its own part of
the flash chip, separate from the file system. The sync, a wiped
/workspace and a file deleted in Thonny all leave it alone.

SuperBot keeps two numbers here, under the namespace "nhs":

    bot     this robot's bot number
    last    the robot it chose last, so the choose screen starts there

init_bot/set_bot_number.sh writes and clears the same two keys.
"""

print("Loaded memory.py V01")


class RobotMemory:
    """get(), put() and forget() whole numbers by name."""

    NAMESPACE = "nhs"

    def __init__(self, store=None):
        """store is the NVS object to use. Leave it out on the robot."""
        if store is None:
            # Imported here, not at the top, so the tests can load this
            # file on a laptop, where esp32 does not exist.
            import esp32
            store = esp32.NVS(self.NAMESPACE)
        self._store = store

    def get(self, key):
        """Return the number kept under key, or None if none is."""
        try:
            return self._store.get_i32(key)
        except OSError:
            return None

    def put(self, key, value):
        """Keep the whole number value under key."""
        self._store.set_i32(key, value)
        self._store.commit()

    def forget(self, key):
        """Drop key. Dropping a key that is not there is fine."""
        try:
            self._store.erase_key(key)
        except OSError:
            return
        self._store.commit()
