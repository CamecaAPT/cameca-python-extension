from typing import Any

from cameca_apt.extension.mapping import prepare_rpc, typed_from_rpc
from cameca_apt.extension.models import (
    BufferDef,
    DataState,
    HostLogRecord,
    IonRange,
    MemMapArrayInfo,
    RpcAnalysisTreeNode,
    RpcMassSpectrumData,
    SectionInfo,
)
from cameca_apt.extension.rpc import RpcPeer


class RpcProtocol:
    """Protocol of the RPC communication between Host and Extension

    Directly maps strongly invokations as strongly typed methods around
    the raw `invoke` method of `RpcPeer`. Used by `RpcHost` to implement
    the higher level abstract Host API that may required multiple RPC calls,
    transformations, or specific sequences.
    """

    __slots__ = ("_rpc_peer",)

    def __init__(self, rpc_peer: RpcPeer) -> None:
        self._rpc_peer = rpc_peer

    def is_cancellation_requested(self) -> bool:
        return self._rpc_peer.is_cancellation_requested()

    def invoke_raw(self, method: str, *args, **kwargs) -> Any:
        if args and kwargs:
            raise ValueError("Cannot have both args and kwargs in invoke_raw")
        return self._rpc_peer.invoke(method, kwargs or args or None)

    def notify_raw(self, method: str, *args, **kwargs) -> None:
        if args and kwargs:
            raise ValueError("Cannot have both args and kwargs in notify_raw")
        return self._rpc_peer.notify(method, kwargs or args or None)

    def log(self, record: HostLogRecord) -> None:
        self.notify_raw("log", prepare_rpc(record))

    def report_progress(self, token: int | str, value: float) -> None:
        self.notify_raw("$/progress", **{"token": token, "value": value})

    def filename(self) -> str:
        return self.invoke_raw("filename")

    def sections(self) -> list[str]:
        return self.invoke_raw("sections")

    def section_info(self, section_name: str) -> SectionInfo | None:
        resp = self.invoke_raw("sectionInfo", section_name)
        return typed_from_rpc(SectionInfo, resp) if resp is not None else None

    def section_data(self, section_name: str) -> MemMapArrayInfo | None:
        resp = self.invoke_raw("sectionData", section_name)
        return typed_from_rpc(MemMapArrayInfo, resp) if resp is not None else None

    def analysis_id(self) -> str:
        return self.invoke_raw("analysisId")

    def analysis_tree(self) -> RpcAnalysisTreeNode:
        """Get tree of nodes in the analysis set

        Always returns root node which can be traversed. All analysis
        trees have a root node, so this will never return None.
        """
        return typed_from_rpc(RpcAnalysisTreeNode, self.invoke_raw("analysisTree"))

    def get_data_types(self, node_id: str) -> list[str]:
        return self.invoke_raw("getDataTypes", node_id)

    def get_data(self, node_id: str, type: str) -> Any:
        return self.invoke_raw("getData", node_id, type)

    def mass_spectrum_data(
        self, node_id: str | None = None
    ) -> RpcMassSpectrumData | None:
        resp = self.invoke_raw("massSpectrumData", node_id)
        return typed_from_rpc(RpcMassSpectrumData, resp) if resp is not None else None

    def get_ranges(self, node_id: str | None = None) -> list[IonRange]:
        return typed_from_rpc(IonRange, self.invoke_raw("getRanges", node_id))

    def set_ranges(self, ranges: list[IonRange], node_id: str | None = None) -> bool:
        return self.invoke_raw("setRanges", list(map(prepare_rpc, ranges)), node_id)

    def data_state(self) -> DataState:
        return typed_from_rpc(DataState, self.invoke_raw("dataState", None))

    def mmap_alloc(self, buffer_def: BufferDef) -> str:
        return self.invoke_raw("mmap.alloc", prepare_rpc(buffer_def))

    def mmap_dispose(self, id: str) -> None:
        return self.invoke_raw("mmap.dispose", id)
