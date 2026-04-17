import logging
from typing import Any

from cameca_apt.extension.host_base import HostBase
from cameca_apt.extension.rpc import RpcPeer

logger = logging.getLogger(__name__)


class Host(HostBase):
    """Typed proxy for calling methods on the .NET host."""

    __slots__ = ("_rpc_instance",)

    def __init__(self, rpc: RpcPeer) -> None:
        self._rpc = rpc

    def invoke_raw(self, method: str, *args) -> Any:
        return self._rpc.invoke(method, args)
