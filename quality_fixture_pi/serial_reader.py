#!/usr/bin/env python3
import argparse
import os
import select
import sys
import termios
import time
from dataclasses import dataclass


BAUD_MAP = {
    9600: termios.B9600,
    19200: termios.B19200,
    38400: termios.B38400,
    57600: termios.B57600,
    115200: termios.B115200,
    230400: termios.B230400,
    460800: termios.B460800,
    921600: termios.B921600,
}


@dataclass
class FixtureState:
    boot_seen: bool = False
    last_seq: int = 0
    can0_count: int = 0
    can1_count: int = 0
    last_stat: dict | None = None
    last_can: dict | None = None


def configure_serial(fd: int, baud: int) -> None:
    if baud not in BAUD_MAP:
        raise ValueError(f"unsupported baud rate: {baud}")

    attrs = termios.tcgetattr(fd)
    attrs[0] = 0
    attrs[1] = 0
    attrs[2] = termios.CLOCAL | termios.CREAD | termios.CS8
    attrs[3] = 0
    attrs[4] = BAUD_MAP[baud]
    attrs[5] = BAUD_MAP[baud]
    attrs[6][termios.VMIN] = 0
    attrs[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, attrs)


def parse_kv_line(line: str) -> tuple[str, dict[str, str]]:
    parts = line.strip().split(",")
    if not parts:
        return "", {}

    kind = parts[0]
    fields: dict[str, str] = {}
    for item in parts[1:]:
        if "=" in item:
            key, value = item.split("=", 1)
            fields[key] = value
    return kind, fields


def as_int(value: str, default: int = 0) -> int:
    try:
        return int(value, 0)
    except (TypeError, ValueError):
        return default


def handle_line(state: FixtureState, line: str) -> None:
    kind, fields = parse_kv_line(line)

    if kind == "BOOT":
        state.boot_seen = True
        print(f"[BOOT] {line}", flush=True)
        return

    if kind == "STAT":
        state.last_seq = as_int(fields.get("seq", "0"))
        state.can0_count = as_int(fields.get("can0", "0"))
        state.can1_count = as_int(fields.get("can1", "0"))
        state.last_stat = fields
        adc_text = " ".join(
            f"{name}={fields.get(name, '-')}"
            for name in ("pa0", "pa1", "pa4", "pa5", "pa6")
        )
        print(
            f"[STAT] seq={state.last_seq} "
            f"can0={state.can0_count} can1={state.can1_count} {adc_text}",
            flush=True,
        )
        return

    if kind == "CAN":
        state.last_can = fields
        print(
            f"[CAN] bus={fields.get('bus')} count={fields.get('count')} "
            f"type={fields.get('type')} id={fields.get('id')} "
            f"len={fields.get('len')} data={fields.get('data')}",
            flush=True,
        )
        return

    if kind == "PONG":
        print("[PONG]", flush=True)
        return

    if kind:
        print(f"[RAW] {line}", flush=True)


def dump_chunk(chunk: bytes) -> None:
    hex_text = " ".join(f"{byte:02X}" for byte in chunk)
    ascii_text = "".join(chr(byte) if 32 <= byte <= 126 else "." for byte in chunk)
    print(f"[BYTES] {hex_text} |{ascii_text}|", flush=True)


def send_command(fd: int, command: str) -> None:
    os.write(fd, (command.rstrip("\r\n") + "\n").encode("ascii"))


def run(port: str, baud: int, ping: bool, dump_raw: bool) -> None:
    fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    state = FixtureState()
    rx_buffer = bytearray()
    last_wait_report = time.monotonic()

    try:
        configure_serial(fd, baud)
        print(f"listening on {port} at {baud} baud", flush=True)
        if ping:
            send_command(fd, "PING")

        while True:
            readable, _, _ = select.select([fd], [], [], 1.0)
            if not readable:
                now = time.monotonic()
                if now - last_wait_report >= 3.0:
                    print("waiting for GD32 data...", flush=True)
                    last_wait_report = now
                continue

            chunk = os.read(fd, 256)
            if not chunk:
                continue

            if dump_raw:
                dump_chunk(chunk)

            rx_buffer.extend(chunk)
            while b"\n" in rx_buffer:
                raw_line, _, rest = rx_buffer.partition(b"\n")
                rx_buffer = bytearray(rest)
                line = raw_line.decode("ascii", errors="replace").strip()
                if line:
                    handle_line(state, line)
    finally:
        os.close(fd)


def main() -> int:
    parser = argparse.ArgumentParser(description="Read GD32 quality fixture UART.")
    parser.add_argument("--port", default="/dev/ttyS2")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--no-ping", action="store_true")
    parser.add_argument("--dump-raw", action="store_true")
    args = parser.parse_args()

    try:
        run(args.port, args.baud, ping=not args.no_ping, dump_raw=args.dump_raw)
        return 0
    except KeyboardInterrupt:
        print("\nstop")
        return 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
