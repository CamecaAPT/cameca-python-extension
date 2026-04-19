import logging
import mmap

import numpy as np

from cameca_apt.extension.host import Host
from cameca_apt.extension.models import HostLogRecord, MemMapArrayInfo, SectionInfo
from cameca_apt.extension.rpc import RpcPeer
from cameca_apt.extension.rpc_protocol import RpcProtocol

logger = logging.getLogger(__name__)


class RpcHost(Host):
    """Typed proxy for calling methods on the .NET host."""

    __slots__ = ("_rpc",)

    def __init__(self, rpc: RpcPeer) -> None:
        self._rpc = RpcProtocol(rpc)

    def log(self, record: HostLogRecord) -> None:
        self._rpc.log(record)

    def filename(self) -> str:
        return self._rpc.filename()

    def sections(self) -> list[str]:
        return self._rpc.sections()

    def section_info(self, section_name: str) -> SectionInfo | None:
        return self._rpc.section_info(section_name)

    def section_data(self, section_name: str) -> np.ndarray | None:
        mmap_info = self._rpc.section_data(section_name)
        if mmap_info is None:
            return None
        return self._read_mmap(mmap_info)

    def _read_mmap(self, mm_info: MemMapArrayInfo) -> np.ndarray:
        try:
            mm_type = np.dtype(mm_info.buffer.type_str)
            with mmap.mmap(
                -1, mm_info.buffer.capacity, tagname=mm_info.id, access=mmap.ACCESS_READ
            ) as mm:
                data = np.frombuffer(mm, dtype=mm_type).reshape(
                    tuple(mm_info.buffer.shape), copy=True
                )
            self._mmap_dispose(mm_info.id)
            return data
        finally:
            self._mmap_dispose(mm_info.id)

    def _mmap_dispose(self, id: str) -> None:
        return self._rpc.mmap_dispose(id)
