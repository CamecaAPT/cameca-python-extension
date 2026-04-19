from abc import ABC, abstractmethod

import numpy as np

from cameca_apt.extension.models import HostLogRecord, SectionInfo


class Host(ABC):
    """Interface of available methods exposed by the Host"""

    @abstractmethod
    def log(self, record: HostLogRecord) -> None:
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
