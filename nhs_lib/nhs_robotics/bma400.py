# bma400.py -- V04
# Zero-dependency MicroPython driver for the Bosch BMA400 accelerometer (I2C).
import math

try:
    from machine import I2C, Pin
except ImportError:
    I2C = None
    Pin = None

try:
    from time import sleep_ms
except ImportError:
    import time

    def sleep_ms(ms):
        time.sleep(ms / 1000.0)


ADDR_PRIMARY = 0x14
ADDR_ALT = 0x15

REG_CHIP_ID = 0x00
CHIP_ID = 0x90

REG_ACC_X_LSB = 0x04

REG_ACC_CONFIG0 = 0x19
MODE_NORMAL = 0x02  # filt1_bw = 0 (0.48 * ODR), power_mode = normal

REG_ACC_CONFIG1 = 0x1A
REG_ACC_CONFIG2 = 0x1B

REG_FIFO_LENGTH0 = 0x12
REG_FIFO_DATA = 0x14
REG_FIFO_CONFIG0 = 0x26
FIFO_XYZ_12BIT = 0xE0  # z, y, x enabled, 12-bit, filter1, ring buffer
REG_CMD = 0x7E
CMD_FIFO_FLUSH = 0xB0

FIFO_HDR_XYZ_12BIT = 0x9E
FIFO_HDR_DATA_MASK = 0xC0
FIFO_HDR_DATA_VAL = 0x80
FIFO_HDR_CTRL = 0x48
FIFO_HDR_EMPTY = 0x80
FIFO_HDR_TIME = 0xA0

RANGES = {
    2: (0x00, 1024.0),
    4: (0x40, 512.0),
    8: (0x80, 256.0),
    16: (0xC0, 128.0),
}

ODRS = {
    100: 0x08,
    200: 0x09,
    400: 0x0A,
    800: 0x0B,
}


def _decode_12bit(lsb, msb):
    """Decode a 12-bit two's-complement value from registers 0x04..0x09."""
    val = ((msb & 0x0F) << 8) | lsb
    return val - 4096 if val >= 2048 else val


def _decode_fifo_12bit(lsb, msb):
    """Decode a 12-bit two's-complement axis value from FIFO data (0x14).

    In FIFO 12-bit mode the chip packs bits [3:0] in the low nibble of the
    first byte and bits [11:4] in the second byte.
    """
    val = (msb << 4) | (lsb & 0x0F)
    return val - 4096 if val >= 2048 else val


class BMA400:
    """Minimal I2C driver for the Bosch BMA400 triple-axis accelerometer."""

    def __init__(
        self,
        i2c_driver=None,
        address=None,
        range_g=16,
        odr_hz=800,
        osr=3,
        scl_pin=12,
        sda_pin=11,
    ):
        if range_g not in RANGES:
            raise ValueError(f"Unsupported range_g: {range_g}")
        if odr_hz not in ODRS:
            raise ValueError(f"Unsupported odr_hz: {odr_hz}")
        if isinstance(osr, bool) or osr not in (0, 1, 2, 3):
            raise ValueError(f"Unsupported osr: {osr}")

        if i2c_driver is None:
            if I2C is None or Pin is None:
                raise RuntimeError(
                    "i2c_driver is required outside MicroPython"
                )
            i2c_driver = I2C(
                1, scl=Pin(scl_pin), sda=Pin(sda_pin), freq=400000
            )

        self.i2c = i2c_driver
        candidates = (
            (address,) if address is not None else (ADDR_PRIMARY, ADDR_ALT)
        )
        found = None
        for addr in candidates:
            try:
                chip = self.i2c.readfrom_mem(addr, REG_CHIP_ID, 1)
            except OSError:
                continue
            if chip and chip[0] == CHIP_ID:
                found = addr
                break

        if found is None:
            raise OSError("BMA400 not found on I2C bus")

        self.address = found
        self.range_g = range_g
        self.odr_hz = odr_hz
        self.osr = osr
        range_bits, self._lsb_per_g = RANGES[range_g]
        odr_bits = ODRS[odr_hz]

        self.i2c.writeto_mem(
            self.address, REG_ACC_CONFIG0, bytes((MODE_NORMAL,))
        )
        sleep_ms(2)
        config1 = range_bits | (osr << 4) | odr_bits
        self.i2c.writeto_mem(self.address, REG_ACC_CONFIG1, bytes((config1,)))
        self.i2c.writeto_mem(self.address, REG_ACC_CONFIG2, bytes((0x00,)))
        sleep_ms(2)

        self._buf = bytearray(6)

    def read_g(self):
        """Return (ax, ay, az) acceleration in Earth Gs."""
        buf = self._buf
        self.i2c.readfrom_mem_into(self.address, REG_ACC_X_LSB, buf)
        scale = self._lsb_per_g
        return (
            _decode_12bit(buf[0], buf[1]) / scale,
            _decode_12bit(buf[2], buf[3]) / scale,
            _decode_12bit(buf[4], buf[5]) / scale,
        )

    def read_magnitude_g(self):
        """Return total acceleration magnitude in Earth Gs."""
        ax, ay, az = self.read_g()
        return math.sqrt(ax * ax + ay * ay + az * az)

    def flush_fifo(self):
        """Clear all unread samples from the 1 KB hardware FIFO."""
        self.i2c.writeto_mem(self.address, REG_CMD, bytes((CMD_FIFO_FLUSH,)))

    def enable_fifo(self):
        """Enable continuous 12-bit XYZ capture in the hardware FIFO."""
        self.i2c.writeto_mem(
            self.address, REG_FIFO_CONFIG0, bytes((FIFO_XYZ_12BIT,))
        )
        self.flush_fifo()

    def fifo_length(self):
        """Return number of bytes currently waiting in the hardware FIFO."""
        buf = self.i2c.readfrom_mem(self.address, REG_FIFO_LENGTH0, 2)
        return buf[0] | ((buf[1] & 0x07) << 8)

    def read_fifo_bytes(self, max_bytes=None):
        """Read up to max_bytes (or all waiting) from the hardware FIFO."""
        n = self.fifo_length()
        if max_bytes is not None and n > max_bytes:
            n = max_bytes
        if n <= 0:
            return b""
        return self.i2c.readfrom_mem(self.address, REG_FIFO_DATA, n)

    def parse_fifo_g(self, raw):
        """Parse BMA400 FIFO bytes into a list of (ax, ay, az) tuples in Gs."""
        scale = self._lsb_per_g
        out = []
        total = len(raw)
        if total < 7:
            return out

        # When the 1 KB ring buffer wraps, raw[0] can land mid-frame.
        # Pick the offset 0..6 with the most 0x9E headers at stride 7.
        best_off = 0
        best_hits = -1
        for off in range(7):
            hits = 0
            j = off
            while j < total:
                if raw[j] == FIFO_HDR_XYZ_12BIT:
                    hits += 1
                j += 7
            if hits > best_hits:
                best_hits = hits
                best_off = off

        i = best_off
        while i < total:
            hdr = raw[i]
            if hdr == FIFO_HDR_EMPTY:
                break
            if hdr == FIFO_HDR_CTRL:
                i += 2
                continue
            if hdr == FIFO_HDR_TIME:
                i += 4
                continue
            if (hdr & FIFO_HDR_DATA_MASK) == FIFO_HDR_DATA_VAL:
                if hdr == FIFO_HDR_XYZ_12BIT:
                    if i + 7 > total:
                        break
                    ax = _decode_fifo_12bit(raw[i + 1], raw[i + 2]) / scale
                    ay = _decode_fifo_12bit(raw[i + 3], raw[i + 4]) / scale
                    az = _decode_fifo_12bit(raw[i + 5], raw[i + 6]) / scale
                    out.append((ax, ay, az))
                    i += 7
                    continue
                # Any other data frame header: advance by payload size
                has_12 = (hdr & 0x10) != 0
                bytes_per_axis = 2 if has_12 else 1
                axes_count = (
                    ((hdr >> 1) & 1) + ((hdr >> 2) & 1) + ((hdr >> 3) & 1)
                )
                if axes_count == 0:
                    i += 1
                    continue
                frame_len = 1 + axes_count * bytes_per_axis
                if i + frame_len > total:
                    break
                i += frame_len
                continue
            i += 1
        return out
