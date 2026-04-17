from typing import TYPE_CHECKING, Any, cast

from cameca_apt.extension.host import Host
from cameca_apt.extension.host_base import HostBase


class HostProxy:
    """Singleton proxy for Host allowing for late binding

    Developers need to import and build against an existing singleton,
    but the actual instantiation is done at launcher startup. This proxy
    allows having an instance to build against that forwards all calls
    to the underlying instance at runtime
    """

    def __init__(self):
        self._instance = None

    def _bind(self, instance):
        self._instance = instance

    def __getattr__(self, name):
        if self._instance is None:
            raise RuntimeError("HostProxy is unbound")
        return getattr(self._instance, name)


# For type checking, treat the HostProxy as a Host instance
if TYPE_CHECKING:
    # The IDE thinks HostProxy IS a HostBase
    host: HostBase
    # Fake initialization for type checking that abstract methods are implemented
    _ = Host(cast(Any, None))
else:
    host = HostProxy()
