import logging

import numpy as np
from cameca_apt.extension.host import Host
from cameca_apt.extension.models import (
    AnalysisTreeNode,
    DataState,
    HostLogLevel,
    HostLogRecord,
    IonRange,
    MassSpectrumData,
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

    def get_data_types(self, node_id: str) -> list[str]:
        raise NotImplementedError("DevHost.get_data_types not implemented")

    def get_data(self, node_id: str, type: str) -> None:
        raise NotImplementedError("DevHost.get_data not implemented")

    def mass_spectrum_data(self, node_id: str | None = None) -> MassSpectrumData | None:
        raise NotImplementedError("DevHost.mass_spectrum_data not implemented")

    def get_ranges(self, node_id: str | None = None) -> list[IonRange]:
        raise NotImplementedError("DevHost.get_ranges not implemented")

    def set_ranges(self, ranges: list[IonRange], node_id: str | None = None) -> bool:
        raise NotImplementedError("DevHost.set_ranges not implemented")

    def data_state(self) -> DataState:
        raise NotImplementedError("DevHost.data_state not implemented")
