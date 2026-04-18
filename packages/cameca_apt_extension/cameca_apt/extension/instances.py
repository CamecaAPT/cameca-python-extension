from typing import TYPE_CHECKING

from cameca_apt.extension.host_proxy import HostProxy
from cameca_apt.extension.registry import MethodRegistry

registry = MethodRegistry()
_host_proxy = HostProxy()

if TYPE_CHECKING:
    from cameca_apt.extension.host import Host

    host: Host
else:
    host = _host_proxy


def bind_host(instance: "Host") -> None:
    _host_proxy._bind(instance)
