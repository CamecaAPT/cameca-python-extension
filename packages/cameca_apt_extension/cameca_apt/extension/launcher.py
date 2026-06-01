import argparse
import logging
import socket
import sys

from cameca_apt.extension.instances import bind_host, registry
from cameca_apt.extension.loader import load_file
from cameca_apt.extension.observablity import attach_rpc_log_handler, configure_logging
from cameca_apt.extension.rpc import RpcPeer
from cameca_apt.extension.rpc_host import RpcHost

logger = logging.getLogger(__name__)


def parse_args(args):
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "path", help="Path to the Python extension module to be launched"
    )
    parser.add_argument("-H", "--host", help="TCP host", default="127.0.0.1")
    parser.add_argument("-p", "--port", required=True, type=int, help="TCP port")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Verbose logging output"
    )
    parser.add_argument(
        "--log",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Set the main logging level (default: INFO)",
    )
    parser.add_argument(
        "--log-rpc",
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Set the RPC logging level (default: WARNING)",
    )
    return parser.parse_args(args)


def main() -> None:
    args = parse_args(sys.argv[1:])
    configure_logging(args.verbose)
    try:
        load_file(args.path)
        with socket.create_connection((args.host, args.port)) as sock:
            peer = RpcPeer(sock, registry)
            peer.start()
            bind_host(RpcHost(peer))
            attach_rpc_log_handler(args.log_rpc)
            peer.wait()
    except Exception:
        logger.exception("A fatal error occured running the Python extension")
        raise


if __name__ == "__main__":
    main()
