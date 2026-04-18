import logging

from cameca_apt.extension.host import Host
from cameca_apt.extension.models import HostLogRecord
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
