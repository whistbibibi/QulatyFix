#!/usr/bin/env python3
"""Simple CAN host GUI for the GD32F503 USB CDC firmware."""

from __future__ import annotations

import errno
import glob
import os
import queue
import re
import threading
import time
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk
import termios


CAN_LINE_RE = re.compile(
    r"^CAN\s+"
    r"(?P<frame_type>std|ext)\s+"
    r"id=0x(?P<can_id>[0-9A-Fa-f]+)\s+"
    r"len=(?P<length>\d+)\s+"
    r"data=(?P<data>[0-9A-Fa-f ]*)"
    r"(?:\s+remote)?\s+"
    r"count=(?P<count>\d+)"
)

TX_LINE_RE = re.compile(
    r"^TX\s+ok\s+"
    r"(?P<frame_type>std|ext)\s+"
    r"id=0x(?P<can_id>[0-9A-Fa-f]+)\s+"
    r"len=(?P<length>\d+)\s+"
    r"data=(?P<data>[0-9A-Fa-f ]*)"
    r"\s+mailbox=(?P<mailbox>\d+)"
)


@dataclass
class HostEvent:
    kind: str
    text: str


class PosixSerialPort:
    BAUD_MAP = {
        9600: termios.B9600,
        19200: termios.B19200,
        38400: termios.B38400,
        57600: termios.B57600,
        115200: termios.B115200,
        230400: termios.B230400,
    }

    def __init__(self, port: str, baudrate: int):
        if baudrate not in self.BAUD_MAP:
            raise OSError(f"暂不支持波特率: {baudrate}")

        self.fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        attrs = termios.tcgetattr(self.fd)
        attrs[0] = 0
        attrs[1] = 0
        attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
        attrs[3] = 0
        attrs[4] = self.BAUD_MAP[baudrate]
        attrs[5] = self.BAUD_MAP[baudrate]
        attrs[6][termios.VMIN] = 0
        attrs[6][termios.VTIME] = 1
        termios.tcsetattr(self.fd, termios.TCSANOW, attrs)
        termios.tcflush(self.fd, termios.TCIOFLUSH)

    def read(self, size: int) -> bytes:
        try:
            return os.read(self.fd, size)
        except BlockingIOError:
            return b""
        except OSError as exc:
            if exc.errno in (errno.EAGAIN, errno.EWOULDBLOCK):
                return b""
            raise

    def write(self, data: bytes) -> None:
        view = memoryview(data)
        while view:
            written = os.write(self.fd, view)
            view = view[written:]

    def close(self) -> None:
        os.close(self.fd)


class SerialWorker(threading.Thread):
    def __init__(self, port: str, baudrate: int, event_queue: queue.Queue[HostEvent]):
        super().__init__(daemon=True)
        self._port = port
        self._baudrate = baudrate
        self._event_queue = event_queue
        self._stop_event = threading.Event()
        self._write_queue: queue.Queue[str] = queue.Queue()
        self._serial: PosixSerialPort | None = None

    def run(self) -> None:
        try:
            self._serial = PosixSerialPort(self._port, self._baudrate)
        except OSError as exc:
            self._event_queue.put(HostEvent("status", f"连接失败: {exc}"))
            return

        self._event_queue.put(HostEvent("status", f"已连接 {self._port}"))
        buffer = bytearray()

        try:
            while not self._stop_event.is_set():
                self._flush_writes()
                chunk = self._serial.read(256)
                if not chunk:
                    time.sleep(0.01)
                    continue

                buffer.extend(chunk)
                while b"\n" in buffer:
                    line_bytes, _, rest = buffer.partition(b"\n")
                    buffer = bytearray(rest)
                    line = line_bytes.decode("utf-8", errors="replace").strip("\r")
                    if line:
                        self._event_queue.put(HostEvent("line", line))
        except OSError as exc:
            self._event_queue.put(HostEvent("status", f"串口异常: {exc}"))
        finally:
            if self._serial is not None:
                self._serial.close()
            self._event_queue.put(HostEvent("status", "串口已断开"))

    def _flush_writes(self) -> None:
        if self._serial is None:
            return

        while True:
            try:
                payload = self._write_queue.get_nowait()
            except queue.Empty:
                return
            self._serial.write(payload.encode("utf-8"))

    def send_line(self, line: str) -> None:
        self._write_queue.put(line.rstrip("\n") + "\n")

    def stop(self) -> None:
        self._stop_event.set()


class CanHostApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("GD32F503 CAN 上位机")
        self.root.geometry("1180x760")

        self.event_queue: queue.Queue[HostEvent] = queue.Queue()
        self.worker: SerialWorker | None = None

        self.port_var = tk.StringVar()
        self.baudrate_var = tk.StringVar(value="115200")
        self.frame_type_var = tk.StringVar(value="STD")
        self.can_id_var = tk.StringVar(value="100")
        self.dlc_var = tk.StringVar(value="8")
        self.data_var = tk.StringVar(value="00 11 22 33 44 55 66 77")
        self.status_var = tk.StringVar(value="未连接")
        self.rx_count_var = tk.StringVar(value="0")
        self.tx_count_var = tk.StringVar(value="0")
        self.raw_cmd_var = tk.StringVar(value="PING")

        self.rx_count = 0
        self.tx_count = 0

        self._build_ui()
        self.refresh_ports()
        self.root.after(100, self.process_events)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(2, weight=1)

        conn = ttk.LabelFrame(self.root, text="连接")
        conn.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 6))
        for idx in range(8):
            conn.columnconfigure(idx, weight=0)
        conn.columnconfigure(7, weight=1)

        ttk.Label(conn, text="串口").grid(row=0, column=0, padx=8, pady=10)
        self.port_combo = ttk.Combobox(conn, textvariable=self.port_var, width=28, state="readonly")
        self.port_combo.grid(row=0, column=1, padx=8, pady=10)
        ttk.Button(conn, text="刷新", command=self.refresh_ports).grid(row=0, column=2, padx=8, pady=10)

        ttk.Label(conn, text="波特率").grid(row=0, column=3, padx=8, pady=10)
        ttk.Entry(conn, textvariable=self.baudrate_var, width=10).grid(row=0, column=4, padx=8, pady=10)
        ttk.Button(conn, text="连接", command=self.connect).grid(row=0, column=5, padx=8, pady=10)
        ttk.Button(conn, text="断开", command=self.disconnect).grid(row=0, column=6, padx=8, pady=10)
        ttk.Label(conn, textvariable=self.status_var).grid(row=0, column=7, padx=8, pady=10, sticky="w")

        send = ttk.LabelFrame(self.root, text="发送 CAN")
        send.grid(row=1, column=0, sticky="ew", padx=12, pady=6)
        for idx in range(11):
            send.columnconfigure(idx, weight=0)
        send.columnconfigure(8, weight=1)

        ttk.Label(send, text="帧类型").grid(row=0, column=0, padx=8, pady=10)
        ttk.Combobox(send, textvariable=self.frame_type_var, values=["STD", "EXT"], width=8, state="readonly").grid(row=0, column=1, padx=8, pady=10)
        ttk.Label(send, text="CAN ID(HEX)").grid(row=0, column=2, padx=8, pady=10)
        ttk.Entry(send, textvariable=self.can_id_var, width=14).grid(row=0, column=3, padx=8, pady=10)
        ttk.Label(send, text="DLC").grid(row=0, column=4, padx=8, pady=10)
        ttk.Spinbox(send, from_=0, to=8, textvariable=self.dlc_var, width=5).grid(row=0, column=5, padx=8, pady=10)
        ttk.Label(send, text="Data(HEX)").grid(row=0, column=6, padx=8, pady=10)
        ttk.Entry(send, textvariable=self.data_var, width=40).grid(row=0, column=7, padx=8, pady=10, sticky="ew")
        ttk.Button(send, text="发送", command=self.send_can).grid(row=0, column=8, padx=8, pady=10)
        ttk.Button(send, text="清空日志", command=self.clear_log).grid(row=0, column=9, padx=8, pady=10)

        ttk.Label(send, text="原始命令").grid(row=1, column=0, padx=8, pady=(0, 10))
        ttk.Entry(send, textvariable=self.raw_cmd_var, width=40).grid(row=1, column=1, columnspan=4, padx=8, pady=(0, 10), sticky="ew")
        ttk.Button(send, text="发送原始命令", command=self.send_raw_command).grid(row=1, column=5, columnspan=2, padx=8, pady=(0, 10))
        ttk.Button(send, text="发送 HELP", command=lambda: self.send_predefined("HELP")).grid(row=1, column=7, padx=8, pady=(0, 10))
        ttk.Button(send, text="发送 PING", command=lambda: self.send_predefined("PING")).grid(row=1, column=8, padx=8, pady=(0, 10))

        log_frame = ttk.LabelFrame(self.root, text="报文与日志")
        log_frame.grid(row=2, column=0, sticky="nsew", padx=12, pady=(6, 12))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(1, weight=1)

        counters = ttk.Frame(log_frame)
        counters.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        ttk.Label(counters, text="RX 计数:").pack(side="left")
        ttk.Label(counters, textvariable=self.rx_count_var, width=8).pack(side="left")
        ttk.Label(counters, text="TX 计数:").pack(side="left")
        ttk.Label(counters, textvariable=self.tx_count_var, width=8).pack(side="left")

        self.log_text = tk.Text(log_frame, wrap="none", font=("Menlo", 11))
        self.log_text.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)
        self.log_text.configure(state="disabled")

        scroll_y = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        scroll_y.grid(row=1, column=1, sticky="ns", pady=8)
        self.log_text.configure(yscrollcommand=scroll_y.set)

    def refresh_ports(self) -> None:
        ports = sorted(set(glob.glob("/dev/cu.*") + glob.glob("/dev/tty.*")))
        self.port_combo["values"] = ports
        if ports and not self.port_var.get():
            self.port_var.set(ports[0])

    def connect(self) -> None:
        if self.worker is not None:
            messagebox.showinfo("提示", "串口已经连接。")
            return

        port = self.port_var.get().strip()
        if not port:
            messagebox.showerror("错误", "请先选择串口。")
            return

        try:
            baudrate = int(self.baudrate_var.get().strip())
        except ValueError:
            messagebox.showerror("错误", "波特率必须是整数。")
            return

        self.worker = SerialWorker(port, baudrate, self.event_queue)
        self.worker.start()
        self.status_var.set(f"连接中: {port}")

    def disconnect(self) -> None:
        if self.worker is None:
            return
        self.worker.stop()
        self.worker = None
        self.status_var.set("已请求断开")

    def send_predefined(self, command: str) -> None:
        self.raw_cmd_var.set(command)
        self.send_raw_command()

    def send_raw_command(self) -> None:
        if self.worker is None:
            messagebox.showerror("错误", "请先连接串口。")
            return

        command = self.raw_cmd_var.get().strip()
        if not command:
            return

        self.worker.send_line(command)
        self.append_log(f">>> {command}")

    def send_can(self) -> None:
        if self.worker is None:
            messagebox.showerror("错误", "请先连接串口。")
            return

        frame_type = self.frame_type_var.get().strip().upper()
        can_id = self.can_id_var.get().strip()

        try:
            dlc = int(self.dlc_var.get().strip())
        except ValueError:
            messagebox.showerror("错误", "DLC 必须是 0 到 8 的整数。")
            return

        if dlc < 0 or dlc > 8:
            messagebox.showerror("错误", "DLC 必须在 0 到 8 之间。")
            return

        data_tokens = [token for token in self.data_var.get().strip().split() if token]
        if len(data_tokens) != dlc:
            messagebox.showerror("错误", f"当前 DLC={dlc}，Data 里需要正好 {dlc} 个字节。")
            return

        for token in data_tokens:
            if not re.fullmatch(r"[0-9A-Fa-f]{1,2}", token):
                messagebox.showerror("错误", f"非法字节: {token}")
                return

        command = f"TX {frame_type} {can_id} {dlc}"
        if data_tokens:
            command += " " + " ".join(token.upper().zfill(2) for token in data_tokens)

        self.worker.send_line(command)
        self.append_log(f">>> {command}")

    def process_events(self) -> None:
        try:
            while True:
                event = self.event_queue.get_nowait()
                if event.kind == "status":
                    self.status_var.set(event.text)
                    if "已断开" in event.text or "连接失败" in event.text:
                        self.worker = None
                    self.append_log(f"[STATUS] {event.text}")
                else:
                    self.handle_line(event.text)
        except queue.Empty:
            pass

        self.root.after(100, self.process_events)

    def handle_line(self, line: str) -> None:
        if CAN_LINE_RE.match(line):
            self.rx_count += 1
            self.rx_count_var.set(str(self.rx_count))
            self.append_log(f"[RX] {line}")
            return

        if TX_LINE_RE.match(line):
            self.tx_count += 1
            self.tx_count_var.set(str(self.tx_count))
            self.append_log(f"[TX] {line}")
            return

        if line.startswith("ERR "):
            self.append_log(f"[ERR] {line}")
            return

        self.append_log(line)

    def clear_log(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state="disabled")
        self.rx_count = 0
        self.tx_count = 0
        self.rx_count_var.set("0")
        self.tx_count_var.set("0")

    def append_log(self, line: str) -> None:
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert(tk.END, f"{timestamp} {line}\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state="disabled")

    def on_close(self) -> None:
        if self.worker is not None:
            self.worker.stop()
        self.root.destroy()


def main() -> int:
    root = tk.Tk()
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    CanHostApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
