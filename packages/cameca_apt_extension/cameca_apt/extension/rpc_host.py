import logging
import mmap
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any, cast

import numpy as np

from cameca_apt.extension.host import Host
from cameca_apt.extension.models import (
    AnalysisTreeNode,
    BufferDef,
    DataState,
    HistogramData,
    HostLogRecord,
    IonRange,
    MassSpectrumData,
    MemMapArrayInfo,
    RpcAnalysisTreeNode,
    RpcHistogramData,
    RpcMassSpectrumData,
    SectionInfo,
)
from cameca_apt.extension.rpc import RpcPeer
from cameca_apt.extension.rpc_protocol import RpcProtocol

logger = logging.getLogger(__name__)


class RpcHost(Host):
    """Typed proxy for calling methods on the .NET host."""

    __slots__ = ("_rpc",)

    def __init__(self, rpc: RpcPeer) -> None:
        self._rpc = RpcProtocol(rpc)

    @property
    def is_cancelled(self) -> bool:
        return self._rpc.is_cancellation_requested()

    def log(self, record: HostLogRecord) -> None:
        self._rpc.log(record)

    def report_progress(self, token: int | str, value: float) -> None:
        self._rpc.report_progress(token, value)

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

    def analysis_id(self) -> str:
        return self._rpc.analysis_id()

    def analysis_tree(self) -> AnalysisTreeNode:
        root = self._rpc.analysis_tree()
        return self._map_analysis_tree(root, None, {})

    def get_data_types(self, node_id: str) -> list[str]:
        return self._rpc.get_data_types(node_id)

    def get_data(self, node_id: str, type: str) -> Any:
        return self._rpc.get_data(node_id, type)

    def mass_spectrum_data(self, node_id: str | None = None) -> MassSpectrumData | None:
        data = self._rpc.mass_spectrum_data(node_id)
        if data is None:
            return None
        return self._map_mass_spectrum_data(data)

    def get_ranges(self, node_id: str | None = None) -> list[IonRange]:
        return self._rpc.get_ranges(node_id)

    def set_ranges(self, ranges: list[IonRange], node_id: str | None = None) -> bool:
        return self._rpc.set_ranges(ranges, node_id)

    def data_state(self) -> DataState:
        return self._rpc.data_state()

    def _map_mass_spectrum_data(
        self,
        data: RpcMassSpectrumData,
    ) -> MassSpectrumData:

        return MassSpectrumData(
            mass_histogram=self._map_histogram_data(data.mass_histogram),
            background_model=self._map_histogram_data(data.background_model),
        )

    def _map_histogram_data(
        self,
        data: RpcHistogramData,
    ) -> HistogramData:

        return HistogramData(data.start, data.bin_width, self._read_mmap(data.values))

    def _map_analysis_tree(
        self,
        node: RpcAnalysisTreeNode,
        parent: AnalysisTreeNode | None,
        ion_data_owners: dict[str, AnalysisTreeNode],
    ) -> AnalysisTreeNode:

        new_node = AnalysisTreeNode(
            id=node.id,
            name=node.name,
            title=node.title,
            data_section_name=node.data_section_name,
            type_id=node.type_id,
            parent=parent,
            # Following populated after object creation
            ion_data_owner=cast(AnalysisTreeNode, None),
            children=[],
        )
        ion_data_owners[node.id] = new_node
        new_node.ion_data_owner = ion_data_owners[node.ion_data_owner_id]
        new_node.children = [
            self._map_analysis_tree(child, new_node, ion_data_owners)
            for child in node.children
        ]
        return new_node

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

    @contextmanager
    def _write_mmap(self, data: np.ndarray) -> Iterator[str]:
        # Get array single type
        mm_name = None
        try:
            mm_name = self._write_to_host_mmap(data)
            yield mm_name
        finally:
            if mm_name is not None:
                self._mmap_dispose(mm_name)

    def _write_to_host_mmap(self, data: np.ndarray) -> str:
        # Get array single type
        if data.dtype.name is None:
            raise RuntimeError(
                f"Only basic datatypes can be mapped to the host: {data.dtype.name=}"
            )
        buffer_def = BufferDef(type_str=data.dtype.str, shape=list(data.shape))
        mm_name = None
        try:
            mm_name = self._rpc.mmap_alloc(buffer_def)
            with mmap.mmap(
                -1, data.nbytes, tagname=mm_name, access=mmap.ACCESS_WRITE
            ) as mm:
                mmap_array = np.ndarray(data.shape, dtype=data.dtype, buffer=mm)
                np.copyto(mmap_array, data)
                # delete the view after using to write to the underlying mmap to allow
                # mmap to be closed
                del mmap_array
            return mm_name
        except Exception:
            logger.error("Failure writing data to the shared memory map")
            raise

    def _mmap_dispose(self, id: str) -> None:
        return self._rpc.mmap_dispose(id)
