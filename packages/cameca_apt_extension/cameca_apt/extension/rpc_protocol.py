from typing import Any, cast

from cameca_apt.extension.mapping import prepare_rpc, typed_from_rpc
from cameca_apt.extension.models import (
    BufferDef,
    HostLogRecord,
    MemMapArrayInfo,
    RpcAnalysisTreeNode,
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

    def invoke_raw(self, method: str, *args) -> Any:
        return self._rpc_peer.invoke(method, args)

    def log(self, record: HostLogRecord) -> None:
        return self.invoke_raw("log", prepare_rpc(record))

    def filename(self) -> str:
        return self.invoke_raw("filename")

    def sections(self) -> list[str]:
        return self.invoke_raw("sections")

    def section_info(self, section_name: str) -> SectionInfo | None:
        return typed_from_rpc(SectionInfo, self.invoke_raw("sectionInfo", section_name))

    def section_data(self, section_name: str) -> MemMapArrayInfo | None:
        return typed_from_rpc(
            MemMapArrayInfo, self.invoke_raw("sectionData", section_name)
        )

    def analysis_id(self) -> str:
        return self.invoke_raw("analysisId")

    def analysis_tree(self) -> RpcAnalysisTreeNode:
        """Get tree of nodes in the analysis set

        Always returns root node which can be traversed. All analysis
        trees have a root node, so this will never return None.
        """
        return cast(
            RpcAnalysisTreeNode,
            typed_from_rpc(RpcAnalysisTreeNode, self.invoke_raw("analysisTree")),
        )

    def ion_data_owner_tree(self) -> RpcAnalysisTreeNode:
        """Get tree of nodes IDs in the analysis set

        Always returns root node which can be traversed. The tree is defined
        not by analysis tree parent, but by data ownership. This can in edge
        cases can flatten a level.
        """
        return cast(
            RpcAnalysisTreeNode,
            typed_from_rpc(RpcAnalysisTreeNode, self.invoke_raw("ionDataOwnerTree")),
        )

    def mmap_alloc(self, buffer_def: BufferDef) -> str:
        return self.invoke_raw("mmap.alloc", prepare_rpc(buffer_def))

    def mmap_dispose(self, id: str) -> None:
        return self.invoke_raw("mmap.dispose", id)
