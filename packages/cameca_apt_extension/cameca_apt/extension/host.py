from abc import ABC, abstractmethod

from cameca_apt.extension.models import HostLogRecord


class Host(ABC):
    """Interface of available methods exposed by the Host"""

    @abstractmethod
    def log(self, record: HostLogRecord) -> None:
        pass

    @abstractmethod
    def filename(self) -> str:
        pass
