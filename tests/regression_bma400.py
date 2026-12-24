# tests/regression_bma400.py -- BMA400 driver and drop-test script. V01
#
# Runs the real nhs_robotics.bma400 driver against a fake I2C bus.
# Every test returns (status, message): 1 pass, 0 fail, 2 skip.

import ast
import os

from nhs_robotics import bma400

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DROP_TEST = os.path.join(REPO, "dev", "bma400_drop_test.py")


def _encode_12bit(raw):
    val = raw & 0x0FFF
    return bytes((val & 0xFF, (val >> 8) & 0x0F))


def _encode_xyz(rx, ry, rz):
    return _encode_12bit(rx) + _encode_12bit(ry) + _encode_12bit(rz)


class FakeI2C:
    def __init__(self, devices):
        # devices: {addr: {reg: byte_or_bytes}}
        self.devices = devices
        self.writes = []
        self.reads = []

    def readfrom_mem(self, addr, reg, nbytes):
        self.reads.append((addr, reg, nbytes))
        if addr not in self.devices:
            raise OSError("ENODEV")
        data = self.devices[addr][reg]
        if isinstance(data, int):
            return bytes((data,))
        return bytes(data[:nbytes])

    def readfrom_mem_into(self, addr, reg, buf):
        data = self.readfrom_mem(addr, reg, len(buf))
        for i in range(len(buf)):
            buf[i] = data[i]

    def writeto_mem(self, addr, reg, buf):
        if addr not in self.devices:
            raise OSError("ENODEV")
        raw = bytes(buf)
        self.writes.append((addr, reg, raw))
        self.devices[addr][reg] = raw


def test_bma400_init_configures_16g_800hz():
    bus = FakeI2C({0x14: {0x00: 0x90}})
    dev = bma400.BMA400(i2c_driver=bus)

    if dev.address != 0x14:
        return 0, f"expected address 0x14, got {hex(dev.address)}"
    if (0x14, 0x00, 1) not in bus.reads:
        return 0, f"did not read CHIP_ID at 0x14: {bus.reads}"

    expected = [
        (0x14, 0x19, bytes((0x02,))),
        (0x14, 0x1A, bytes((0xFB,))),
        (0x14, 0x1B, bytes((0x00,))),
    ]
    if bus.writes != expected:
        return 0, f"expected writes {expected}, got {bus.writes}"
    return 1, ""


def test_bma400_alt_address():
    bus = FakeI2C({0x15: {0x00: 0x90}})
    dev = bma400.BMA400(i2c_driver=bus)
    if dev.address != 0x15:
        return 0, f"expected fallback address 0x15, got {hex(dev.address)}"
    if not bus.writes or bus.writes[0][0] != 0x15:
        return 0, f"expected writes to 0x15, got {bus.writes}"
    return 1, ""


def test_bma400_missing_or_wrong_chip_id_raises():
    empty_bus = FakeI2C({})
    try:
        bma400.BMA400(i2c_driver=empty_bus)
        return 0, "expected OSError when bus has no BMA400"
    except OSError:
        pass

    wrong_bus = FakeI2C({0x14: {0x00: 0x42}, 0x15: {0x00: 0x42}})
    try:
        bma400.BMA400(i2c_driver=wrong_bus)
        return 0, "expected OSError when CHIP_ID is wrong"
    except OSError:
        pass
    return 1, ""


def test_bma400_decodes_12bit_signed_and_scales_16g():
    bus = FakeI2C({0x14: {0x00: 0x90, 0x04: _encode_xyz(128, -128, 2047)}})
    dev = bma400.BMA400(i2c_driver=bus)

    ax, ay, az = dev.read_g()
    if (
        abs(ax - 1.0) > 1e-6
        or abs(ay - (-1.0)) > 1e-6
        or abs(az - (2047 / 128.0)) > 1e-6
    ):
        return 0, f"unexpected (+1, -1, max) decode: {(ax, ay, az)}"

    bus.devices[0x14][0x04] = _encode_xyz(-2048, 0, 0)
    ax, ay, az = dev.read_g()
    if abs(ax - (-16.0)) > 1e-6 or ay != 0.0 or az != 0.0:
        return 0, f"unexpected (-2048, 0, 0) decode: {(ax, ay, az)}"

    bus.devices[0x14][0x04] = _encode_xyz(3 * 128, -4 * 128, 0)
    mag = dev.read_magnitude_g()
    if abs(mag - 5.0) > 1e-6:
        return 0, f"expected magnitude 5.0 G, got {mag}"
    return 1, ""


def test_bma400_rejects_bad_config():
    bus = FakeI2C({0x14: {0x00: 0x90}})
    for kwargs in (
        {"range_g": 3}, {"odr_hz": 1600}, {"osr": 4}, {"osr": True}
    ):
        try:
            bma400.BMA400(i2c_driver=bus, **kwargs)
            return 0, f"expected ValueError for {kwargs}"
        except ValueError:
            pass
    return 1, ""


def _encode_fifo_12bit(raw):
    val = raw & 0x0FFF
    return bytes((val & 0x0F, (val >> 4) & 0xFF))


def _encode_fifo_xyz(rx, ry, rz):
    return (
        _encode_fifo_12bit(rx)
        + _encode_fifo_12bit(ry)
        + _encode_fifo_12bit(rz)
    )


def test_bma400_fifo_enable_and_parse():
    stream = (
        bytes((0x9E,)) + _encode_fifo_xyz(128, -128, 256)
        + bytes((0x48, 0x00))  # control frame skipped
        + bytes((0x9E,)) + _encode_fifo_xyz(0, 0, 512)
        + bytes((0x80,))       # empty sentinel stops parse
    )
    bus = FakeI2C({
        0x14: {
            0x00: 0x90,
            0x12: bytes((len(stream) & 0xFF, (len(stream) >> 8) & 0x07)),
            0x14: stream,
        }
    })
    dev = bma400.BMA400(i2c_driver=bus)
    dev.enable_fifo()

    if (0x14, 0x26, bytes((0xE0,))) not in bus.writes:
        return 0, f"FIFO_CONFIG0 not set to 0xE0: {bus.writes}"
    if (0x14, 0x7E, bytes((0xB0,))) not in bus.writes:
        return 0, f"FIFO flush cmd 0xB0 not sent: {bus.writes}"

    raw = dev.read_fifo_bytes()
    frames = dev.parse_fifo_g(raw)
    if len(frames) != 2:
        return 0, f"expected 2 FIFO frames, got {frames}"
    if frames[0] != (1.0, -1.0, 2.0) or frames[1] != (0.0, 0.0, 4.0):
        return 0, f"unexpected FIFO frame values: {frames}"
    return 1, ""


def test_bma400_fifo_wrapped_misaligned_stream():
    # Leading garbage mimics a wrapped 1 KB FIFO starting mid-frame,
    # including a decoy 0x9E data byte.
    stream = (
        bytes((0x9E, 0x11, 0x22))
        + bytes((0x9E,)) + _encode_fifo_xyz(128, 0, 256)
        + bytes((0x9E,)) + _encode_fifo_xyz(0, 128, 512)
        + bytes((0x9E,)) + _encode_fifo_xyz(-128, 0, 128)
    )
    bus = FakeI2C({0x14: {0x00: 0x90}})
    dev = bma400.BMA400(i2c_driver=bus)
    frames = dev.parse_fifo_g(stream)
    expected = [
        (1.0, 0.0, 2.0),
        (0.0, 1.0, 4.0),
        (-1.0, 0.0, 1.0),
    ]
    if frames != expected:
        return 0, f"expected aligned frames {expected}, got {frames}"
    return 1, ""


def test_drop_test_compiles_without_builtin_imu():
    source = open(DROP_TEST).read()
    tree = ast.parse(source, DROP_TEST)
    compile(tree, DROP_TEST, "exec")
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Attribute)
            and node.attr == "get_accelerations"
        ):
            return 0, "bma400_drop_test.py must not call get_accelerations"
    return 1, ""


TESTS = [
    ("BMA400: init configures normal mode, +/-16g, 800 Hz",
     test_bma400_init_configures_16g_800hz),
    ("BMA400: falls back to alt address 0x15",
     test_bma400_alt_address),
    ("BMA400: missing or wrong CHIP_ID raises OSError",
     test_bma400_missing_or_wrong_chip_id_raises),
    ("BMA400: decodes 12-bit signed values and scales +/-16g",
     test_bma400_decodes_12bit_signed_and_scales_16g),
    ("BMA400: rejects bad configuration values",
     test_bma400_rejects_bad_config),
    ("BMA400: FIFO enable, read, and parse 12-bit frames",
     test_bma400_fifo_enable_and_parse),
    ("BMA400: FIFO aligns wrapped mid-frame stream",
     test_bma400_fifo_wrapped_misaligned_stream),
    ("BMA400: drop test compiles and avoids built-in IMU",
     test_drop_test_compiles_without_builtin_imu),
]
