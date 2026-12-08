"""Receive a bounded TCP test transfer and acknowledge the payload byte count."""

import argparse
from ipaddress import IPv4Address
import socket
import sys

PORT = 9001
MAX_BYTES = 64 * 1024 * 1024


def receive_transfer(connection: socket.socket) -> int:
    connection.settimeout(5)
    if connection.recv(1) != b"P":
        raise ValueError("Expected the TCP probe byte.")
    connection.sendall(b"P")

    received = 0
    while chunk := connection.recv(65536):
        received += len(chunk)
        if received > MAX_BYTES:
            raise ValueError("Transfer exceeded 64 MiB.")
    connection.sendall(received.to_bytes(8, "big"))
    return received


def serve(host: str) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind((host, PORT))
        listener.listen()
        print(f"TCP measurement receiver listening on {host}:{PORT}", flush=True)

        while True:
            connection, (peer_ip, peer_port) = listener.accept()
            with connection:
                try:
                    received = receive_transfer(connection)
                    print(f"{peer_ip}:{peer_port} received {received} payload bytes", flush=True)
                except (OSError, ValueError) as error:
                    print(f"{peer_ip}:{peer_port}: {error}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", type=IPv4Address, default="127.0.0.1", help="IPv4 bind address")
    try:
        serve(str(parser.parse_args().host))
    except KeyboardInterrupt:
        pass
    except OSError as error:
        parser.exit(1, f"Receiver error: {error}\n")
