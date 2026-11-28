"""Identify the peer of a short IPv4 TCP connection."""

import argparse
import errno
import socket
import sys

PORT = 9000


def classify_peer(peer_ip: str, server_ip: str) -> str:
    if peer_ip in ("127.0.0.1", server_ip):
        return "LOCAL"

    # A laptop can use one of its other interface addresses as the source.
    # Binding an unused local port checks ownership without sending any traffic.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.bind((peer_ip, 0))
        except OSError as error:
            if error.errno != errno.EADDRNOTAVAIL:
                raise
            return "REMOTE"
    return "LOCAL"


def serve(host: str) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind((host, PORT))
        listener.listen()
        print(f"Listening on {host}:{PORT}", flush=True)

        while True:
            connection, (peer_ip, peer_port) = listener.accept()
            with connection:
                print(f"Client {peer_ip}:{peer_port}", flush=True)
                try:
                    connection.settimeout(30)
                    if not connection.recv(1024):
                        continue

                    # A wildcard listener's accepted socket has a concrete local IP.
                    server_ip = connection.getsockname()[0]
                    location = classify_peer(peer_ip, server_ip)
                    connection.sendall(location.encode("ascii"))
                    print(f"Reply to {peer_ip}:{peer_port}: {location}", flush=True)
                except OSError as error:
                    print(f"Client {peer_ip}:{peer_port}: {error}", file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--host", choices=("127.0.0.1", "0.0.0.0"), default="127.0.0.1",
        help="bind to loopback (default) or listen on all IPv4 interfaces",
    )
    try:
        serve(parser.parse_args().host)
    except KeyboardInterrupt:
        pass
    except OSError as error:
        parser.exit(1, f"Server error: {error}\n")
