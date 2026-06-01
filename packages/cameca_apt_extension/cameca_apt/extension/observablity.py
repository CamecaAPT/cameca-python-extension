from __future__ import annotations

import functools
import inspect
import logging
import queue
import threading
import time
import traceback

from cameca_apt.extension.instances import host
from cameca_apt.extension.models import HostLogLevel, HostLogRecord

logger = logging.getLogger(__name__)


class RpcLogHandler(logging.Handler):
    def __init__(self, level: logging._Level) -> None:
        super().__init__(level)
        self._queue: queue.SimpleQueue[logging.LogRecord | None] = queue.SimpleQueue()
        self._thread = threading.Thread(
            target=self._drain, name="rpc-log-drain", daemon=True
        )
        self._thread.start()

    def emit(self, record: logging.LogRecord) -> None:
        if threading.current_thread() is self._thread:
            # Avoid deadlock if logging from the drain thread
            return
        self._queue.put(record)

    def close(self) -> None:
        self._queue.put(None)
        super().close()

    def _drain(self) -> None:
        while True:
            record = self._queue.get()
            if record is None:
                break
            try:
                exc_text = None
                if record.exc_info and record.exc_info[0] is not None:
                    exc_text = "".join(traceback.format_exception(*record.exc_info))

                host.log(
                    HostLogRecord(
                        level=self._map_to_host_level(record.levelno),
                        logger_name=record.name,
                        message=record.getMessage(),
                        timestamp=int(record.created) * 1000 + int(record.msecs),
                        exception=exc_text,
                        stack_info=record.stack_info,
                    )
                )
            except Exception:
                self.handleError(record)

    @staticmethod
    def _map_to_host_level(level: logging._Level) -> HostLogLevel:
        if level == logging.DEBUG:
            return HostLogLevel.DEBUG
        elif level == logging.INFO:
            return HostLogLevel.INFO
        elif level == logging.WARNING:
            return HostLogLevel.WARNING
        elif level == logging.ERROR:
            return HostLogLevel.ERROR
        else:
            return HostLogLevel.CRITICAL


def configure_logging(level: logging._Level = logging.INFO):
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
        force=True,
    )


def attach_rpc_log_handler(level: logging._Level = logging.WARNING):
    rpc_handler = RpcLogHandler(level)
    logging.getLogger().addHandler(rpc_handler)


def log_call(logger: logging.Logger | None = None, level: int = logging.DEBUG):
    """
    Logs method calls with arguments, automatically filtering out 'self' or 'cls'.
    Defaults to the module-level logger and DEBUG level.
    """
    # Use provided logger or create/get a default one
    log_obj = logger or logging.getLogger(__name__)

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Get function signature to map args to names
            sig = inspect.signature(func)
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()

            # Filter out 'self' or 'cls' for cleaner logs
            pos_items = []
            kw_items = []

            for name, value in bound.arguments.items():
                if name in ("self", "cls"):
                    continue

                formatted = f"{name}={repr(value)}"

                # If name was explicitly passed in kwargs, it's a keyword arg
                if name in kwargs:
                    kw_items.append(formatted)
                else:
                    # Otherwise, it was passed positionally (or is a default)
                    pos_items.append(formatted)

            # Build the string: [pos_args, *, kw_args]
            log_elements = pos_items
            if kw_items:
                log_elements.append("*")
                log_elements.extend(kw_items)

            params_str = ", ".join(log_elements)

            log_obj.log(level, "Invoking: %s(%s)", func.__qualname__, params_str)

            t0 = time.perf_counter()
            try:
                result = func(*args, **kwargs)
                elapsed = time.perf_counter() - t0
                log_obj.log(
                    level,
                    "  -> %s returned in %.4fs: %s",
                    func.__name__,
                    elapsed,
                    repr(result),
                )
                return result
            except Exception as e:
                elapsed = time.perf_counter() - t0

                # Include the full traceback if DEBUG logging
                # exc_info=True makes it behave like logger.exception()
                include_traceback = log_obj.isEnabledFor(logging.DEBUG)

                log_obj.error(
                    "ERROR: %s failed after %.4fs: %r",
                    func.__qualname__,
                    elapsed,
                    e,
                    exc_info=include_traceback,
                )
                raise

        return wrapper

    return decorator
