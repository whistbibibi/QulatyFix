#!/usr/bin/env python3
"""USB CDC monitor for the GD32F503R CAN receiver firmware."""

from __future__ import annotations

import argparse
import re
import sys
import time
from dataclasses import dataclass

try:
    import serial
    from serial.tools import list_ports
except ImportError as exc:
    raise SystemExit(
        "Missing dependency: pyserial\n"
        "Install it with: python3 -m pip install pyserial"
    ) from exc


CAN_LINE_RE = re.compile(
    r"^CAN\s+"
    r"(?P<frame_type>std|ext)\s+"
    r"id=0x(?P<can_id>[0-9A-Fa-f]+)\s+"
    r"len=(?P<length>\d+)\s+"
    r"data=(?P<data>[0-9A-Fa-f ]*)"
    r"(?:\s+remote)?\s+"
    r"count=(?P<count>\d+)"
)


@dataclass
class CanMessage:
    frame_type: str
    can_id: int
    length: int
    data: bytes
    count: int
    raw: str


def parse_can_line(line: str) -> CanMessage | None:
    match = CAN_LINE_RE.match(line.strip())
    if match is None:
        return None

    data_text = match.group("data").strip()
    data = bytes.fromhex(data_text) if data_text else b""

    return CanMessage(
        frame_type=match.group("frame_type"),
        can_id=int(match.group("can_id"), 16),
        length=int(match.group("length")),
        data=data,
        count=int(match.group("count")),
        raw=line,
    )


def find_usb_cdc_ports() -> list[str]:
    ports: list[str] = []

    for port in list_ports.comports():
        device = port.device
        description = f"{port.description} {port.manufacturer or ''} {port.product or ''}"
        is_cdc_name = (
            "usbmodem" in device
            or "ttyACM" in device
            or "COM" in device
        )
        is_gd32_cdc = (
            "GD32" in description
            or "GigaDevice" in description
            or "CDC" in description
            or "ACM" in description
        )

        if is_cdc_name or is_gd32_cdc:
            ports.append(device)

    return ports


def choose_port(requested_port: str | None) -> str:
    if requested_port:
        return requested_port

    ports = find_usb_cdc_ports()

    if not ports:
        raise SystemExit(
            "No USB CDC port found.\n"
            "Check that the board is flashed, running, and connected to the top USB port marked 'USB'."
        )

    if len(ports) > 1:
        print("Found multiple possible USB CDC ports:", file=sys.stderr)
        for port in ports:
            print(f"  {port}", file=sys.stderr)
        print(f"Using: {ports[0]}", file=sys.stderr)

    return ports[0]


def print_port_list() -> None:
    for port in list_ports.comports():
        print(f"{port.device}\t{port.description}")


def monitor(port: str, baudrate: int, parse: bool) -> None:
    print(f"Opening {port} at {baudrate} baud. Press Ctrl-C to stop.", file=sys.stderr)

    with serial.Serial(port=port, baudrate=baudrate, timeout=0.2) as ser:
        buffer = bytearray()

        while True:
            chunk = ser.read(256)
            if not chunk:
                continue

            buffer.extend(chunk)

            while b"\n" in buffer:
                line_bytes, _, rest = buffer.partition(b"\n")
                buffer = bytearray(rest)
                line = line_bytes.decode("utf-8", errors="replace").strip("\r")

                if not parse:
                    print(line, flush=True)
                    continue

                message = parse_can_line(line)
                if message is None:
                    print(line, flush=True)
                    continue

                data_hex = " ".join(f"{byte:02X}" for byte in message.data)
                print(
                    f"[CAN {message.count}] "
                    f"{message.frame_type.upper()} "
                    f"ID=0x{message.can_id:X} "
                    f"LEN={message.length} "
                    f"DATA={data_hex}",
                    flush=True,
                )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Monitor GD32F503R USB CDC CAN log output."
    )
    parser.add_argument(
        "-p",
        "--port",
        help="Serial port, for example /dev/cu.usbmodemxxxx, /dev/ttyACM0, or COM3.",
    )
    parser.add_argument(
        "-b",
        "--baudrate",
        type=int,
        default=115200,
        help="CDC line coding baudrate. Default: 115200.",
    )
    parser.add_argument(
        "--raw",
        action="store_true",
        help="Print raw firmware log lines without CAN line parsing.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available serial ports and exit.",
    )
    args = parser.parse_args()

    if args.list:
        print_port_list()
        return 0

    port = choose_port(args.port)

    try:
        monitor(port, args.baudrate, parse=not args.raw)
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 0
    except serial.SerialException as exc:
        print(f"Serial error: {exc}", file=sys.stderr)
        time.sleep(0.1)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
