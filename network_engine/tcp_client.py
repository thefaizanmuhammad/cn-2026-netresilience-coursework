"""Measure TCP application round-trip time and payload goodput."""

import argparse
from ipaddress import IPv4Address
import socket
from time import perf_counter

PORT = 9001
MAX_BYTES = 64 * 1024 * 1024


def measure(host: str, payload_bytes: int) -> tuple[float, float, int]:
    chunk = bytes(min(65536, payload_bytes))
    with socket.create_connection((host, PORT), timeout=5) as connection:
        started = perf_counter()
        connection.sendall(b"P")
        if connection.recv(1) != b"P":
            raise ValueError("Invalid probe reply from receiver.")
        rtt_ms = (perf_counter() - started) * 1000

        remaining = payload_bytes
        started = perf_counter()
        while remaining:
            data = chunk[:remaining]
            connection.sendall(data)
            remaining -= len(data)
        # EOF marks the end of the payload while the read side stays open.
        connection.shutdown(socket.SHUT_WR)
        with connection.makefile("rb") as stream:
            receipt = stream.read(8)
        elapsed = perf_counter() - started

    if len(receipt) != 8 or int.from_bytes(receipt, "big") != payload_bytes:
        raise ValueError("Receiver did not confirm the full payload.")
    return rtt_ms, elapsed, payload_bytes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", type=IPv4Address, help="receiver IPv4 address")
    parser.add_argument("--bytes", type=int, default=1024 * 1024, help="payload bytes")
    args = parser.parse_args()
    if not 1 <= args.bytes <= MAX_BYTES:
        parser.error(f"--bytes must be between 1 and {MAX_BYTES}")
    try:
        rtt_ms, elapsed, received = measure(str(args.host), args.bytes)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Measurement failed: {error}\n")

    print(f"Confirmed payload: {received} bytes")
    print(f"Application RTT: {rtt_ms:.3f} ms")
    print(f"Transfer and confirmation time: {elapsed:.6f} s")
    print(f"Payload goodput: {received * 8 / elapsed / 1_000_000:.3f} Mbit/s")
