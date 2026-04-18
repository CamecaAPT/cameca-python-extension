import logging
from typing import Any

from cameca_apt.extension.host import Host
from cameca_apt.extension.mapping import prepare_rpc
from cameca_apt.extension.models import HostLogRecord
from cameca_apt.extension.rpc import RpcPeer

logger = logging.getLogger(__name__)


class RpcHost(Host):
    """Typed proxy for calling methods on the .NET host."""

    __slots__ = ("_rpc",)

    def __init__(self, rpc: RpcPeer) -> None:
        self._rpc = rpc

    def invoke_raw(self, method: str, *args) -> Any:
        return self._rpc.invoke(method, args)

    def log(self, record: HostLogRecord) -> None:
        return self.invoke_raw("log", [prepare_rpc(record)])
