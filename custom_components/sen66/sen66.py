"""I2C reader for the Sensirion SEN66. """

from __future__ import annotations
import logging
from typing import Any
from time import sleep
import logging
import struct
import smbus2 as smbus
from smbus2 import i2c_msg
from .const import DEFAULT_ADDR, DEFAULT_BUS

_LOGGER = logging.getLogger(__name__)

# I2C commands
I2C_START_MEASUREMENT = [0x00, 0x21]
I2C_STOP_MEASUREMENT = [0x01, 0x04]
I2C_READ_DATA_READY_FLAG = [0x02, 0x02]
I2C_READ_MEASURED_VALUES = [0x03, 0x00]
I2C_READ_MEASURED_NUM_VALUES = [0x03, 0x16]
I2C_START_FAN_CLEANING = [0x56, 0x07]
I2C_SERIAL_NUMBER = [0xD0, 0x33]
I2C_FIRMWARE_VERSION = [0xD1, 0x00]
I2C_READ_STATUS_REGISTER = [0xD2, 0x06]
I2C_CLEAR_STATUS_REGISTER = [0xD2, 0x10]
I2C_ACTIVATE_SHT_HEATER = [0x67, 0x65]
I2C_RESET = [0xD3, 0x04]

# Length of response in bytes
NBYTES_READ_DATA_READY_FLAG = 3
NBYTES_MEASURED_VALUES = 27
NBYTES_MEASURED_NUM_VALUES = 15
NBYTES_SERIAL_NUMBER = 48
NBYTES_FIRMWARE_VERSION = 3
NBYTES_READ_STATUS_REGISTER = 6

# Packet size including checksum byte [data1, data2, checksum]
PACKET_SIZE = 3

# SEN66 sensor-keys
MASS_CATEGORIES = (
    "v_MassPM1",
    "v_MassPM2",
    "v_MassPM4",
    "v_MassPM10"
)

NUM_CATEGORIES = (
    "v_NumPM0",
    "v_NumPM1",
    "v_NumPM2",
    "v_NumPM4",
    "v_NumPM10"
)

OTHER_CATEGORIES = (
    "v_hum",
    "v_temp",
    "v_voc",
    "v_nox",
    "v_co2",
)

# Status register for SEN66
STATUS_SPEED_MASK = 1 << 21  # Bit 21: SPEED warning
STATUS_PM_MASK = 1 << 11     # Bit 11: PM sensor error
STATUS_CO2_MASK = 1 << 9     # Bit 9: CO2 sensor error
STATUS_GAS_MASK = 1 << 7     # Bit 7: Gas sensor error
STATUS_RHT_MASK = 1 << 6     # Bit 6: RH&T sensor error
STATUS_FAN_MASK = 1 << 4     # Bit 4: FAN error

def parse_i2c_address(value: object) -> int:
    """Parse a decimal or 0x-hex I2C address.

    Raises:
        ValueError: The value is empty or not numeric.
    """
    return int(str(value).strip(), 0)

def probe_device(
    i2c_bus: int,
    addr: int,
    retries: int = 15,
    delay: float = 0.2,
    ) -> dict[str, Any]:

    """Start the SEN66, wait until data is ready, read once, and close."""
    dev = SEN66(i2c_bus=i2c_bus, addr=addr)
    try:
        dev.open()
        _LOGGER.debug("check for device")
        for _ in range(retries):
            data = dev.read()
            if data:
                return data
            sleep(delay)
        return {}
    finally:
        dev.close()

class SEN66:
    """Raw reader for the SEN66.  """

    def __init__(self, i2c_bus: int = DEFAULT_BUS, addr: int = DEFAULT_ADDR) -> None:
        self.addr = addr
        self._i2c_bus = i2c_bus
        self._bus: Any | None = None
        self._started = False               # to prevent IO errors after stop measurement
        self.result: dict[str, Any] = {}         # to prevent IO errors after stop measurement

    # SMB bus functions
    def open(self) -> None:
        """Open the I2C bus. Blocking; call from an executor.

        Raises:
            OSError: The bus device does not exist or cannot be opened.
        """
        if self._bus is None:
            self._bus = smbus.SMBus(self._i2c_bus)
            _LOGGER.debug("opening device on I2C_bus %s", self._i2c_bus)
            self.start_measurement()

    def close(self) -> None:
        """Close the I2C bus if it is open. Blocking; call from an executor."""
        if self._bus is not None:
            try:
                self.stop_measurement()
            finally:
                self._bus.close()
                self._bus = None

    # SEN66 read and write functions
    def read_sen66(self, length: int) -> list[int] | None:
        """ read from SEN66 bytes received to length """
        if self._bus is None:
            raise OSError(f"I2C bus {self._i2c_bus} is not open")

        if length % PACKET_SIZE != 0:
            raise ValueError(f"Length {length} must be a multiple of {PACKET_SIZE}")

        read_msg = i2c_msg.read(self.addr, length)
        self._bus.i2c_rdwr(read_msg)
        data = list(read_msg)

        for offset in range(0, length, PACKET_SIZE):
            if self._crc_calc(data[offset : offset + 2]) != data[offset + 2]:
                _LOGGER.warning("CRC error at byte offset %s", offset)
                return None

        return data

    def write_sen66(self, data: list) -> None:
        """ write command to SEN66 """
        if self._bus is None:
            raise OSError(f"I2C bus {self._i2c_bus} is not open")

        _LOGGER.debug("write_sen66 [ 0x%x,0x%x ]", data[0], data[1])
        msg = i2c_msg.write(self.addr, data)
        self._bus.i2c_rdwr(msg)

    def write_read_sen66(self, cmd: list, length: int) -> list[int] | None:
        """ write command, stop-bit, and then read response """
        self.write_sen66(cmd)
        sleep(0.1)  # wait 100ms for stable performance
        return self.read_sen66(length)

    # SEN66 instruction functions
    def start_measurement(self) -> None:
        """ start measurement """
        _LOGGER.debug("start measurement ")
        self.write_sen66(I2C_START_MEASUREMENT)
        sleep(0.1)   # wait 100ms
        self._started = True

    def stop_measurement(self) -> None:
        """Stop active measurement without closing the I2C bus."""
        self.write_sen66(I2C_STOP_MEASUREMENT)
        self._started = False

    def read_data_ready_flag(self, retries: int = 15, delay: float = 0.2) -> bool:
        """ check that data is ready """

        for _ in range(retries):
            _LOGGER.debug("check data ready");
            data = self.write_read_sen66(I2C_READ_DATA_READY_FLAG, NBYTES_READ_DATA_READY_FLAG)
            if data:
                if data[1] == 1:
                    return True
            sleep(delay)
        return False
        """
        data = self.write_read_sen66(I2C_READ_DATA_READY_FLAG, NBYTES_READ_DATA_READY_FLAG)
        if data is None:
            return False

        return True if data[1] == 1 else False
        """

    def read(self) -> dict[str, Any]:
        """Read all values and return a parsed dict."""
        if self._started == False:
            result1 = self.result.copy()
            result1["started"] = True     # indicate problem / not started
            return result1
        
        if not self.read_data_ready_flag():
            _LOGGER.warning("not ready")
            return {}

        data = self.write_read_sen66(I2C_READ_MEASURED_VALUES, NBYTES_MEASURED_VALUES)
        if data is None:
            _LOGGER.warning("error during reading Mass-info")
            return {}

        n_data = self.write_read_sen66(I2C_READ_MEASURED_NUM_VALUES, NBYTES_MEASURED_NUM_VALUES)
        if n_data is None:
            _LOGGER.warning("error during reading Num-info")
            return {}

        self.result = {}
        self.result.update(self._parse_int_blocks(data[:12], MASS_CATEGORIES))
        self.result.update(self._parse_int_blocks(data[12:27], OTHER_CATEGORIES))
        self.result.update(self._parse_int_blocks(n_data[:15], NUM_CATEGORIES))

        status = self.read_status_register()
        if status is not None:
            self.result["v_StatusRegister"] = f"0x{status:08X}"
            self.result.update(self.decode_status_register(status))
        result1 = self.result.copy()
        result1["started"] = False   # indicated OK, no problem
        return result1

    def read_serial_number(self) -> str | None:
        """Read the ASCII serial number from the SEN66."""
        self.open()
        data = self.write_read_sen66(
            I2C_SERIAL_NUMBER,
            NBYTES_SERIAL_NUMBER,
        )
        if data is None:
            return None

        raw = bytes(
            byte
            for offset in range(0, NBYTES_SERIAL_NUMBER, PACKET_SIZE)
            for byte in data[offset : offset + 2]
        )
        serial = raw.split(b"\x00", 1)[0].decode("ascii", errors="ignore").strip()
        return serial or None

    def read_firmware(self) -> str | None:
        """Read the ASCII serial number from the SEN66."""
        self.open()
        data = self.write_read_sen66(
            I2C_FIRMWARE_VERSION,
            NBYTES_FIRMWARE_VERSION,
        )
        if data is None:
            return None

        return f"{data[0]}.{data[1]}"

    def read_status_register(self) -> int | None:
        """Read the 32-bit Device Status Register."""
        self.open()
        data = self.write_read_sen66(
            I2C_READ_STATUS_REGISTER,
            NBYTES_READ_STATUS_REGISTER,
        )
        if data is None:
            return None
        return (data[0] << 24) | (data[1] << 16) | (data[3] << 8) | data[4]

    # button functions
    def start_fan_cleaning(self) -> None:
        """Start manual fan cleaning (takes about 10 seconds)."""
        _LOGGER.debug("start_fan_cleaning")
        self.open()
        self.write_sen66(I2C_START_FAN_CLEANING)

    def clear_status_register(self) -> None:
        """Clear latched flags in the Device Status Register."""
        _LOGGER.debug("clear status register")
        self.open()
        self.write_sen66(I2C_CLEAR_STATUS_REGISTER)

    def activate_heater(self) -> None:
        """ activate heater for 1 second."""
        _LOGGER.debug("activate heater")
        self.open()
        self.write_sen66(I2C_ACTIVATE_SHT_HEATER)

    def reset(self) -> None:
        """Soft-reset the SEN66 and resume continuous measurement."""
        _LOGGER.debug("reset")
        self.open()
        self.write_sen66(I2C_RESET)
        sleep(1)  # wait 1 second
        self.start_measurement()


    # parse functions
    @staticmethod
    def _parse_int_blocks(
        data: list[int],
        categories: tuple[str, ...],
    ) -> dict[str, float]:
        """Convert CRC-validated 3-byte SEN66 blocks into big-endian uint16."""
        parsed: dict[str, float] = {}

        scaling = {
            "Mass": 10,
            "Num": 10,
            "hum": 100,
            "temp": 200,
            "voc": 10,
            "nox": 10,
        }

        for block, name in enumerate(categories):
            offset = block * PACKET_SIZE

            value = struct.unpack(
            ">H",
            bytes(data[offset:offset + 2]),)[0]

            divisor = next(
            (fact for key, fact in scaling.items() if key in name),1,)

            # if value is not available yet
            if value in (0xFFFF, 0x7FFF):
                parsed[name] = float(0)
            else:
                parsed[name] = float(value / divisor)

        return parsed

    @staticmethod
    def decode_status_register(status: int) -> dict[str, bool]:
        """Decode documented SEN66 status flags, ignoring reserved bits."""
        return {
            "speed_warning": bool(status & STATUS_SPEED_MASK),
            "co2_sensor_error": bool(status & STATUS_CO2_MASK),
            "pm_sensor_error": bool(status & STATUS_PM_MASK),
            "rht_sensor_error": bool(status & STATUS_RHT_MASK),
            "gas_sensor_error": bool(status & STATUS_GAS_MASK),
            "fan_error": bool(status & STATUS_FAN_MASK),
        }

    # supporting calculation function
    @staticmethod
    def _crc_calc(data: list) -> int:
        """ calculate CRC """
        crc = 0xFF
        for i in range(2):
            crc ^= data[i]
            for _ in range(8, 0, -1):
                if crc & 0x80:
                    crc = (crc << 1) ^ 0x31
                else:
                    crc = crc << 1

        # The checksum only contains 8-bit,
        # so the calculated value has to be masked with 0xFF
        return crc & 0x0000FF

