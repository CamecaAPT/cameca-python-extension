from typing import Any


class MethodNotFoundError(Exception):
    """Raised by MethodRegistry.dispatch when no handler is registered."""

    def __init__(self, method: str) -> None:
        super().__init__(f"Method not found: {method!r}")
        self.method = method


class RpcError(Exception):
    """Raised by RpcPeer.call when the remote returns a JSON-RPC error object."""

    def __init__(self, error: dict) -> None:
        super().__init__(error.get("message", "Unknown RPC error"))
        self.code: int | None = error.get("code")
        self.data: Any = error.get("data")
