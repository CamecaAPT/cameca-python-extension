from collections.abc import Callable
from typing import Any

from cameca_apt.extension.exceptions import MethodNotFoundError


class MethodRegistry:
    """Maps JSON-RPC method names to Python callables via decorator registration."""

    def __init__(self) -> None:
        self._handlers: dict[str, Callable] = {}

    def register(self, method: str | None = None) -> Callable:
        """Decorator factory.  Usage::

        @registry.register("demo.hello")
        def hello(name: str = "world") -> str:
            return f"Hello from Python, {name}"

        @registry.register()
        def hello(name: str = "world") -> str:
            return f"Hello from Python, {name}"
        """

        def decorator(fn: Callable) -> Callable:
            self._handlers[method if method is not None else fn.__name__] = fn
            return fn

        return decorator

    def dispatch(self, method: str, params: list | dict | None) -> Any:
        """Look up and call the handler for *method*.

        Param dispatch rules:
          - ``list``  → ``handler(*params)``
          - ``dict``  → ``handler(**params)``
          - ``None``  → ``handler()``

        Raises:
            MethodNotFoundError: if no handler is registered for *method*.
            Any exception raised by the handler propagates to the caller.
        """
        handler = self._handlers.get(method)
        if handler is None:
            raise MethodNotFoundError(method)
        if isinstance(params, list):
            return handler(*params)
        elif isinstance(params, dict):
            return handler(**params)
        else:
            return handler()
