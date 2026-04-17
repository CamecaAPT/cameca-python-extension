import functools
import inspect
import logging
import time


def configure_logging(verbose: bool):
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
        force=True,
    )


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
