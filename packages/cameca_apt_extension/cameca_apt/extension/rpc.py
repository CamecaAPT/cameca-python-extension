import json
import logging
import socket
import struct
import threading
import uuid
from collections.abc import Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any

from cameca_apt.extension.exceptions import (
    CancellationError,
    MethodNotFoundError,
    RpcError,
)
from cameca_apt.extension.mapping import prepare_rpc
from cameca_apt.extension.registry import MethodRegistry

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Protocol constants & I/O helpers
# ---------------------------------------------------------------------------

_MAX_LEN = 64 * 1024 * 1024


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise RuntimeError("Remote closed.")
        buf.extend(chunk)
    return bytes(buf)


def _recv_msg(sock: socket.socket) -> dict:
    # StreamJsonRpc LengthHeaderMessageHandler: big-endian 32-bit length prefix.
    header = _recv_exact(sock, 4)
    (length,) = struct.unpack(">I", header)
    if length > _MAX_LEN:
        raise RuntimeError(f"Message too large: {length}")
    payload = _recv_exact(sock, length)
    str_pl = payload.decode("utf-8")
    logger.debug("Recv Msg: %s", str_pl)
    return json.loads(str_pl)


def _send_msg(sock: socket.socket, msg: dict) -> None:
    try:
        payload = json.dumps(msg, separators=(",", ":"), ensure_ascii=False).encode(
            "utf-8"
        )
    except:
        logger.exception("Exception serializing message data")
        raise
    logger.debug("Send Msg: %s", payload)
    header = struct.pack(">I", len(payload))
    sock.sendall(header + payload)


def _is_request(msg: dict) -> bool:
    return "method" in msg


def _is_response(msg: dict) -> bool:
    return "id" in msg and "method" not in msg and ("result" in msg or "error" in msg)


# ---------------------------------------------------------------------------
# JSON-RPC 2.0 message factories
# ---------------------------------------------------------------------------


def _make_request(method: str, params: Sequence | dict | None, req_id: str) -> dict:
    msg: dict = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params is not None:
        msg["params"] = params
    return msg


def _make_notification(method: str, params: Sequence | dict | None) -> dict:
    msg: dict = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        msg["params"] = params
    return msg


def _make_result(req_id: str, result: Any) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "result": prepare_rpc(result)}


def _make_error(req_id: str, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


# ---------------------------------------------------------------------------
# JSON-RPC 2.0 error codes  (spec §5.1)
# ---------------------------------------------------------------------------


class RpcErrorCode:
    INVALID_REQUEST = -32600  # Not a valid Request object
    METHOD_NOT_FOUND = -32601  # Method does not exist / is not available
    INVALID_PARAMS = -32602  # Invalid method parameter(s)
    INTERNAL_ERROR = -32603  # Internal JSON-RPC error
    PARSE_ERROR = -32700  # Invalid JSON received
    REQUEST_CANCELLED = -32800  # Request cancelled (client- or server-initiated)
    # -32000 to -32099 are reserved for server-defined errors


# ---------------------------------------------------------------------------
# RpcPeer
# ---------------------------------------------------------------------------


class RpcPeer:
    """Bidirectional JSON-RPC 2.0 peer over a connected TCP socket.

    The reader thread owns all socket reads and routes messages to either
    the pending-call ``Future`` dict (responses) or the thread-pool executor
    (inbound requests).  The ``sys.shutdown`` method is handled as a built-in
    before registry dispatch and cannot be overridden by application handlers.
    """

    _BUILTIN_SHUTDOWN = "sys.shutdown"
    _BUILTIN_CANCEL = "$/cancelRequest"

    def __init__(
        self,
        sock: socket.socket,
        registry: MethodRegistry,
        *,
        max_workers: int = 1,
    ) -> None:
        self._sock = sock
        self._registry = registry

        self._send_lock = threading.Lock()

        self._pending: dict[str, Future] = {}
        self._pending_lock = threading.Lock()

        self._cancel_event = threading.Event()
        self._cancel_request_id: int | str | None = None
        self._current_request_lock = threading.Lock()

        self._done = threading.Event()

        self._reader_thread = threading.Thread(
            target=self._reader_loop, name="rpc-reader", daemon=True
        )
        self._executor = ThreadPoolExecutor(max_workers=max_workers)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Start the background reader thread.  Call once after constructing."""
        logger.debug("Starting RpcPeer")
        self._reader_thread.start()

    def invoke(
        self,
        method: str,
        params: Sequence | dict | None = None,
        *,
        timeout: float | None = None,
    ) -> Any:
        """Send a JSON-RPC request and block until a response arrives.

        Args:
            method: The RPC method name.
            params: Positional (list), named (dict), or no params (None).
            timeout: Optional seconds to wait before raising ``TimeoutError``.

        Returns:
            The ``result`` value from the response.

        Raises:
            RpcError: If the remote returns an error object.
            TimeoutError: If *timeout* elapses before a response arrives.
        """
        req_id = str(uuid.uuid4())
        fut: Future = Future()
        with self._pending_lock:
            self._pending[req_id] = fut
        self._send(_make_request(method, params, req_id))
        try:
            return fut.result(timeout=timeout)
        finally:
            with self._pending_lock:
                self._pending.pop(req_id, None)

    def notify(
        self,
        method: str,
        params: Sequence | dict | None = None,
    ) -> None:
        """Send a JSON-RPC notification (no ``id``; no response expected)."""
        self._send(_make_notification(method, params))

    def is_cancellation_requested(self) -> bool:
        """Return True if a cancellation request has been received since the last call."""
        return self._cancel_event.is_set()

    def wait(self) -> None:
        """dafs
        Block the calling thread until the peer shuts down or the connection drops.
        """
        self._done.wait()

    def close(self) -> None:
        """Signal shutdown, drain the executor, and close the socket.  Idempotent."""
        logger.debug("Shutting down RpcPeer")
        if self._done.is_set():
            return
        self._fail_all_pending(RuntimeError("RPC peer closed"))
        self._done.set()
        try:
            self._sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self._sock.close()
        except OSError:
            pass
        self._executor.shutdown(wait=False)

    # ------------------------------------------------------------------
    # Internal — reader loop
    # ------------------------------------------------------------------

    def _reader_loop(self) -> None:
        try:
            while not self._done.is_set():
                msg = _recv_msg(self._sock)
                if _is_response(msg):
                    self._handle_response(msg)
                elif _is_request(msg):
                    method = msg.get("method", "")
                    # Handle shutdown and cancellation control messages in the reader
                    # thread to correctly handle inturrupting long-running handlers.
                    if method in (self._BUILTIN_SHUTDOWN, self._BUILTIN_CANCEL):
                        self._handle_control(msg)
                    else:
                        self._executor.submit(self._handle_inbound_request, msg)
                # Unknown message shapes are silently dropped (spec-compliant).
        except Exception as ex:
            self._fail_all_pending(ex)
            self._done.set()

    def _handle_response(self, msg: dict) -> None:
        req_id = msg.get("id")
        if req_id is None:
            return
        with self._pending_lock:
            fut = self._pending.get(req_id)
        if fut is None or fut.done():
            return
        if "error" in msg:
            fut.set_exception(RpcError(msg["error"]))
        else:
            fut.set_result(msg.get("result"))

    def _handle_control(self, req: dict) -> None:
        is_notification = "id" not in req
        method = req.get("method", "")

        # --- Built-in: sys.shutdown ---
        if method == self._BUILTIN_SHUTDOWN:
            if not is_notification:
                self._send(_make_result(req["id"], None))
            self._done.set()
            # Run close() on a separate thread to avoid closing the socket
            # from inside the reader thread (which is mid-recv).
            threading.Thread(target=self.close, daemon=True).start()
            return

        # --- Built-in: $/cancelRequest ---
        if method == self._BUILTIN_CANCEL:
            params = req.get("params")
            target_id = params.get("id") if isinstance(params, dict) else None
            with self._current_request_lock:
                if target_id is not None and target_id == self._cancel_request_id:
                    self._cancel_event.set()
            if not is_notification:
                self._send(_make_result(req["id"], None))
            return

    def _handle_inbound_request(self, req: dict) -> None:
        is_notification = "id" not in req
        method = req.get("method", "")

        # --- Registry dispatch ---
        req_id = req.get("id")
        with self._current_request_lock:
            self._cancel_request_id = req_id
            self._cancel_event.clear()
        try:
            try:
                result = self._registry.dispatch(method, req.get("params"))
            except CancellationError:
                if not is_notification:
                    self._send(
                        _make_error(
                            req["id"],
                            RpcErrorCode.REQUEST_CANCELLED,
                            "Request cancelled",
                        )
                    )
                return
            except MethodNotFoundError:
                if not is_notification:
                    self._send(
                        _make_error(
                            req["id"], RpcErrorCode.METHOD_NOT_FOUND, "Method not found"
                        )
                    )
                return
            except Exception as ex:
                if not is_notification:
                    self._send(
                        _make_error(req["id"], RpcErrorCode.INTERNAL_ERROR, str(ex))
                    )
                return
        finally:
            with self._current_request_lock:
                self._cancel_event.clear()
                self._cancel_request_id = None

        logger.debug("Returning Result:")
        logger.debug(result)
        if not is_notification:
            self._send(_make_result(req["id"], result))

    # ------------------------------------------------------------------
    # Internal — helpers
    # ------------------------------------------------------------------

    def _send(self, msg: dict) -> None:
        with self._send_lock:
            _send_msg(self._sock, msg)

    def _fail_all_pending(self, ex: Exception) -> None:
        with self._pending_lock:
            pending = list(self._pending.values())
            self._pending.clear()
        for fut in pending:
            if not fut.done():
                fut.set_exception(ex)
