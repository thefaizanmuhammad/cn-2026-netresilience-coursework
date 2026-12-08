"""Measure UDP probe RTT and the fraction of probes without a timely reply."""

import argparse
from ipaddress import IPv4Address
import os
import socket
from statistics import mean
from time import perf_counter

PORT = 9002
TIMEOUT_SECONDS = 0.25


def measure(host: str, count: int, size: int) -> list[float]:
    session_id = os.urandom(8)
    padding = bytes(size - 12)
    rtts = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
        sender.connect((host, PORT))
        for sequence in range(count):
            probe = session_id + sequence.to_bytes(4, "big") + padding
            started = perf_counter()
            deadline = started + TIMEOUT_SECONDS
            sender.send(probe)
            while (remaining := deadline - perf_counter()) > 0:
                sender.settimeout(remaining)
                try:
                    reply = sender.recv(size + 1)
                except TimeoutError:
                    break
                arrived = perf_counter()
                if reply == probe and arrived <= deadline:
                    rtts.append((arrived - started) * 1000)
                    break
    return rtts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", type=IPv4Address, help="receiver IPv4 address")
    parser.add_argument("--count", type=int, default=20, help="number of UDP probes (1–200)")
    parser.add_argument("--bytes", type=int, default=256, help="bytes per UDP payload (12–1200)")
    args = parser.parse_args()
    if not 1 <= args.count <= 200 or not 12 <= args.bytes <= 1200:
        parser.error("--count must be 1–200 and --bytes must be 12–1200")
    try:
        rtts = measure(str(args.host), args.count, args.bytes)
    except OSError as error:
        parser.exit(1, f"Measurement failed: {error}\n")

    missed = args.count - len(rtts)
    print(f"Sent: {args.count}; timely replies: {len(rtts)}; missed: {missed}")
    print(f"Round-trip loss (250 ms deadline): {missed / args.count:.1%}")
    if rtts:
        print(f"Application RTT min/mean/max: {min(rtts):.3f}/{mean(rtts):.3f}/{max(rtts):.3f} ms")
    else:
        print("Application RTT unavailable (no timely replies).")
