"""Echo UDP measurement datagrams on port 9002."""

import argparse
from ipaddress import IPv4Address
import socket
import sys

PORT = 9002
MAX_BYTES = 1200


def serve(host: str) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as receiver:
        receiver.bind((host, PORT))
        print(f"UDP measurement receiver listening on {host}:{PORT}", flush=True)

        while True:
            # Read a full datagram so Windows can reject oversized probes by length.
            probe, peer = receiver.recvfrom(65535)
            if 12 <= len(probe) <= MAX_BYTES:
                try:
                    receiver.sendto(probe, peer)
                except OSError as error:
                    print(f"Could not reply to {peer[0]}:{peer[1]}: {error}", file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", type=IPv4Address, default="127.0.0.1", help="IPv4 bind address")
    try:
        serve(str(parser.parse_args().host))
    except KeyboardInterrupt:
        pass
    except OSError as error:
        parser.exit(1, f"Receiver error: {error}\n")
