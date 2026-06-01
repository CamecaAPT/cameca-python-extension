from abc import ABC, abstractmethod

import numpy as np

from cameca_apt.extension.models import (
    AnalysisTreeNode,
    DataState,
    HostLogRecord,
    IonRange,
    MassSpectrumData,
    SectionInfo,
)


class Host(ABC):
    """Interface of available methods exposed by the Host"""

    @property
    @abstractmethod
    def is_cancelled(self) -> bool:
        pass

    @abstractmethod
    def log(self, record: HostLogRecord) -> None:
        pass

    @abstractmethod
    def report_progress(self, token: int | str, value: float) -> None:
        pass

    @abstractmethod
    def filename(self) -> str:
        pass

    @abstractmethod
    def sections(self) -> list[str]:
        pass

    @abstractmethod
    def section_info(self, section_name: str) -> SectionInfo | None:
        pass

    @abstractmethod
    def section_data(self, section_name: str) -> np.ndarray | None:
        pass

    @abstractmethod
    def analysis_id(self) -> str:
        pass

    @abstractmethod
    def analysis_tree(self) -> AnalysisTreeNode:
        pass

    @abstractmethod
    def get_data_types(self, node_id: str) -> list[str]:
        pass

    @abstractmethod
    def get_data(self, node_id: str, type: str) -> None:
        pass

    @abstractmethod
    def mass_spectrum_data(self, node_id: str | None = None) -> MassSpectrumData | None:
        pass

    @abstractmethod
    def get_ranges(self, node_id: str | None = None) -> list[IonRange]:
        pass

    @abstractmethod
    def set_ranges(self, ranges: list[IonRange], node_id: str | None = None) -> bool:
        pass

    @abstractmethod
    def data_state(self) -> DataState:
        pass
