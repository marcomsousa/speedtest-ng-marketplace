"""Constants for the Speedtest.net NG integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "speedtest_ng"
DEFAULT_NAME: Final = "Speedtest.net NG"
ATTRIBUTION: Final = "Data retrieved from Speedtest.net by Ookla"

CONF_SERVER_NAME: Final = "server_name"
CONF_SERVER_ID: Final = "server_id"
CONF_PROTOCOL: Final = "protocol"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_MANUAL: Final = "manual"

DEFAULT_SERVER: Final = "*Auto Detect"
DEFAULT_PROTOCOL: Final = "auto"
PROTOCOLS: Final[tuple[str, ...]] = ("auto", "tcp", "http")
DEFAULT_SCAN_INTERVAL: Final = 60
MIN_SCAN_INTERVAL: Final = 15
MAX_SCAN_INTERVAL: Final = 1440
DEFAULT_MANUAL: Final = False
DEFAULT_TIMEOUT: Final = 15.0

ATTR_BYTES_RECEIVED: Final = "bytes_received"
ATTR_BYTES_SENT: Final = "bytes_sent"
ATTR_PROTOCOL: Final = "protocol"
ATTR_SERVER_COUNTRY: Final = "server_country"
ATTR_SERVER_DISTANCE: Final = "server_distance"
ATTR_SERVER_ID: Final = "server_id"
ATTR_SERVER_NAME: Final = "server_name"
ATTR_SERVER_SPONSOR: Final = "server_sponsor"
