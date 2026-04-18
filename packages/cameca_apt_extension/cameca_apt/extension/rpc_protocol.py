from typing import Any

from cameca_apt.extension.mapping import prepare_rpc
from cameca_apt.extension.models import HostLogRecord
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
