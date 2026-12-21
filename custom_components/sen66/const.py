"""Constants for the Sensirion SEN66 integration."""
from __future__ import annotations

DOMAIN = "sen66"
DEFAULT_NAME = "SEN66"

CONF_BUS = "i2c_bus"
CONF_ADDR = "addr"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_BUS = 1
DEFAULT_ADDR = 0x6B
DEFAULT_SCAN_INTERVAL = 30
