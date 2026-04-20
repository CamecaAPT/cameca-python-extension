import logging

import numpy as np
from cameca_apt.extension.host import Host
from cameca_apt.extension.models import (
    AnalysisTreeNode,
    HostLogLevel,
    HostLogRecord,
    SectionInfo,
)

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

    def sections(self) -> list[str]:
        raise NotImplementedError("DevHost.sections not implemented")

    def section_info(self, section_name: str) -> SectionInfo | None:
        raise NotImplementedError("DevHost.section_info not implemented")

    def section_data(self, section_name: str) -> np.ndarray | None:
        raise NotImplementedError("DevHost.section_data not implemented")

    def analysis_id(self) -> str:
        raise NotImplementedError("DevHost.analysis_id not implemented")

    def analysis_tree(self) -> AnalysisTreeNode:
        raise NotImplementedError("DevHost.analysis_tree not implemented")
