"""Send a greeting to the course TCP server and print its reply."""

import argparse
from ipaddress import IPv4Address
import socket


def request_location(host: IPv4Address) -> str:
    with socket.create_connection((str(host), 9000), timeout=5) as connection:
        connection.sendall(b"Hello from NetResilience")
        # The server closes the connection after its reply. Read across TCP
        # segments, allowing one extra byte to detect an oversized reply.
        with connection.makefile("rb") as stream:
            reply = stream.read(7)

    if reply not in (b"LOCAL", b"REMOTE"):
        raise ValueError("expected LOCAL or REMOTE from the server")
    return reply.decode("ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", type=IPv4Address, help="server IPv4 address")
    args = parser.parse_args()
    try:
        print(request_location(args.host))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Client error ({args.host}:9000): {error}\n")
