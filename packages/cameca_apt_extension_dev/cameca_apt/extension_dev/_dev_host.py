import logging

from cameca_apt.extension.host import Host
from cameca_apt.extension.models import HostLogLevel, HostLogRecord

_LOG_LEVEL_MAP: dict[HostLogLevel, int] = {
    HostLogLevel.DEBUG: logging.DEBUG,
    HostLogLevel.INFO: logging.INFO,
    HostLogLevel.WARNING: logging.WARNING,
    HostLogLevel.ERROR: logging.ERROR,
    HostLogLevel.CRITICAL: logging.CRITICAL,
}

logger = logging.getLogger(__name__)
logger.propagate = False


class DevHost(Host):
    """In-process Host implementation for dev/test use — no RPC required."""

    # Don't log this call with log_call -- infinite recursion
    def log(self, record: HostLogRecord) -> None:
        level = _LOG_LEVEL_MAP.get(record.level, logging.INFO)
        logger.log(level, "[%s] %s", record.logger_name, record.message)
        if record.exception:
            logger.log(level, record.exception)

    def filename(self) -> str:
        return "No filename in DevHost"
