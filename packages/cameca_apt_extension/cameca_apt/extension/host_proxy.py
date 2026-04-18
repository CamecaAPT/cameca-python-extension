from typing import Any, cast

from cameca_apt.extension.rpc_host import RpcHost

# Fake initialization so mypy verifies RpcHost implements all abstract methods
_ = RpcHost(cast(Any, None))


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
