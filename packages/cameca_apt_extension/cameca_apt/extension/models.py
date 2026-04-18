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
    loggerName: str
    message: str
    timestamp: float
    exception: str | None
    stackInfo: str | None
