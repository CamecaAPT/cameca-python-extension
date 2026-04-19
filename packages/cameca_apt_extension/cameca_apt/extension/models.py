from dataclasses import dataclass
from enum import IntEnum


class HostLogLevel(IntEnum):
    DEBUG = 1
    INFO = 2
    WARNING = 3
    ERROR = 4
    CRITICAL = 5


@dataclass
class HostLogRecord:
    level: HostLogLevel
    logger_name: str
    message: str
    timestamp: int
    exception: str | None
    stack_info: str | None
