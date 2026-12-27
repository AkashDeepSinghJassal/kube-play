"""Minimal RFC 6455 WebSocket + PTY shell bridge (stdlib only) for the dashboard terminal."""
from __future__ import annotations

import base64
import fcntl
import hashlib
import json
import os
import select
import signal
import socket
import struct
import subprocess
import termios
import threading
import time
import uuid
from pathlib import Path

LINUX_SCRIPT = Path(__file__).resolve().parent.parent / "cluster" / "terminal.sh"
READY = b"\x1b]777;kp-ready\x07"   # printed when the Linux shell starts; terminals ignore it
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
MAX_MESSAGE = 1 << 20          # 1 MiB cap on a single client message
MAX_SESSIONS = 4
KILL_GRACE = 2.0               # seconds between SIGHUP and SIGKILL

OP_CONT, OP_TEXT, OP_BIN, OP_CLOSE, OP_PING, OP_PONG = 0x0, 0x1, 0x2, 0x8, 0x9, 0xA

_sessions = 0
_sessions_lock = threading.Lock()


def acquire_session() -> bool:
    global _sessions
    with _sessions_lock:
        if _sessions >= MAX_SESSIONS:
            return False
        _sessions += 1
        return True


def release_session() -> None:
    global _sessions
    with _sessions_lock:
        _sessions = max(0, _sessions - 1)


def accept_key(key: str) -> str:
    return base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()


class WebSocket:
    """Server side of a WebSocket over an already-upgraded socket (rfile is the buffered reader)."""

    def __init__(self, sock: socket.socket, rfile):
        self.sock, self.rfile = sock, rfile
        self._wlock = threading.Lock()
        self.closed = False

    # -- writing (server frames are never masked)
    def send_frame(self, opcode: int, payload: bytes = b"") -> None:
        n = len(payload)
        if n < 126:
            head = struct.pack("!BB", 0x80 | opcode, n)
        elif n < 1 << 16:
            head = struct.pack("!BBH", 0x80 | opcode, 126, n)
        else:
            head = struct.pack("!BBQ", 0x80 | opcode, 127, n)
        with self._wlock:
            if self.closed and opcode != OP_CLOSE:
                raise OSError("closed")
            self.sock.sendall(head + payload)

    def send_binary(self, data: bytes) -> None:
        self.send_frame(OP_BIN, data)

    def send_close(self, code: int = 1000) -> None:
        try:
            self.send_frame(OP_CLOSE, struct.pack("!H", code))
        except OSError:
            pass
        self.closed = True

    # -- reading
    def _read(self, n: int) -> bytes:
        buf = self.rfile.read(n)
        if buf is None or len(buf) < n:
            raise EOFError
        return buf

    def read_frame(self):
        b0, b1 = self._read(2)
        fin, opcode = bool(b0 & 0x80), b0 & 0x0F
        if b0 & 0x70:
            raise ValueError("reserved bits set")
        if not b1 & 0x80:
            raise ValueError("client frames must be masked")
        n = b1 & 0x7F
        if n == 126:
            n = struct.unpack("!H", self._read(2))[0]
        elif n == 127:
            n = struct.unpack("!Q", self._read(8))[0]
        if n > MAX_MESSAGE:
            raise ValueError("frame too large")
        mask = self._read(4)
        data = bytearray(self._read(n))
        if n:
            # XOR with repeating mask, done with big ints for speed
            full = (mask * (n // 4 + 1))[:n]
            data = bytearray((int.from_bytes(data, "big") ^ int.from_bytes(full, "big")).to_bytes(n, "big"))
        return fin, opcode, bytes(data)

    def messages(self):
        """Yield (opcode, payload) for complete text/binary messages; answers ping, stops on close."""
        buf, mop = b"", None
        while True:
            try:
                fin, op, data = self.read_frame()
            except (EOFError, OSError):
                return
            except (ValueError, struct.error):
                self.send_close(1002)
                return
            if op == OP_PING:
                try:
                    self.send_frame(OP_PONG, data[:125])
                except OSError:
                    return
            elif op == OP_PONG:
                pass
            elif op == OP_CLOSE:
                self.send_close(1000)
                return
            elif op in (OP_TEXT, OP_BIN):
                if mop is not None:
                    self.send_close(1002)
                    return
                if fin:
                    yield op, data
                else:
                    mop, buf = op, data
            elif op == OP_CONT:
                if mop is None:
                    self.send_close(1002)
                    return
                buf += data
                if len(buf) > MAX_MESSAGE:
                    self.send_close(1009)
                    return
                if fin:
                    yield mop, buf
                    mop, buf = None, b""
            else:
                self.send_close(1002)
                return


def set_winsize(fd: int, cols: int, rows: int) -> None:
    cols, rows = max(1, min(int(cols), 1000)), max(1, min(int(rows), 1000))
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))


def spawn_shell(cwd: str, container: str | None = None):
    """Start a shell on a fresh PTY in its own session. Returns (Popen, master_fd).
    With a container name it is the Linux terminal, otherwise the user's login shell."""
    shell = os.environ.get("SHELL") or "/bin/bash"
    if not os.path.isfile(shell) or not os.access(shell, os.X_OK):
        shell = "/bin/bash"
    env = dict(os.environ, TERM="xterm-256color")
    master, slave = os.openpty()
    try:
        set_winsize(slave, 80, 24)
        proc = subprocess.Popen(
            ["bash", str(LINUX_SCRIPT), container] if container else ["-" + os.path.basename(shell)],
            executable="/bin/bash" if container else shell, cwd=cwd, env=env,
            stdin=slave, stdout=slave, stderr=slave, close_fds=True, start_new_session=True,
            preexec_fn=lambda: fcntl.ioctl(0, termios.TIOCSCTTY, 0))
    except Exception:
        os.close(master)
        raise
    finally:
        os.close(slave)
    return proc, master


def kill_shell(proc: subprocess.Popen) -> None:
    """SIGHUP the shell's process group, SIGKILL after a grace period, and reap it."""
    try:
        os.killpg(proc.pid, signal.SIGHUP)
    except (ProcessLookupError, PermissionError):
        pass
    deadline = time.time() + KILL_GRACE
    while proc.poll() is None and time.time() < deadline:
        time.sleep(0.05)
    try:
        os.killpg(proc.pid, signal.SIGKILL)   # also catches stragglers in the group
    except (ProcessLookupError, PermissionError):
        pass
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass


def remove_leftovers(owner: str) -> None:
    """Remove terminal containers a crashed dashboard with the same owner id (its port) left behind."""
    os.environ["KP_TERM_OWNER"] = owner      # terminal.sh labels its containers with this
    try:
        ids = subprocess.run(["docker", "ps", "-aq", "--filter", f"label=kube-play-terminal={owner}"],
                             capture_output=True, text=True, timeout=10).stdout.split()
        if ids:
            subprocess.run(["docker", "rm", "-f", *ids], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        pass


def run_terminal(ws: WebSocket, cwd: str, linux: bool = False) -> None:
    """Bridge one WebSocket to one PTY shell until either side ends. Cleans up the shell."""
    container = f"kp-term-{uuid.uuid4().hex[:10]}" if linux else None
    proc, master = spawn_shell(cwd, container)
    stop = threading.Event()
    # docker discards what is typed before the container is attached, so hold it until the shell is up
    held: list[bytes] | None = [] if container else None
    hold_lock = threading.Lock()

    def type_in(data: bytes) -> None:
        with hold_lock:
            if held is not None and data != b"\x03":     # Ctrl+C may still stop a first-time image build
                held.append(data)
                return
        os.write(master, data)

    def pump():  # PTY -> socket
        nonlocal held
        seen = b""
        try:
            while not stop.is_set():
                r, _, _ = select.select([master], [], [], 0.5)
                if not r:
                    continue
                try:
                    data = os.read(master, 65536)
                except OSError:
                    break
                if not data:
                    break
                ws.send_binary(data)
                if held is not None:
                    seen = (seen + data)[-65536 - len(READY):]
                    if READY in seen:
                        with hold_lock:
                            early, held = b"".join(held), None
                            if early:
                                os.write(master, early)
        except OSError:
            pass
        finally:
            if not stop.is_set():          # shell exited on its own: tell the client, unblock the reader
                ws.send_close(1000)
                try:
                    ws.sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

    t = threading.Thread(target=pump, daemon=True)
    t.start()
    try:
        for op, data in ws.messages():       # socket -> PTY
            if op != OP_TEXT:
                continue
            try:
                m = json.loads(data.decode("utf-8"))
            except ValueError:
                continue
            if not isinstance(m, dict):
                continue
            if m.get("t") == "i" and isinstance(m.get("d"), str):
                type_in(m["d"].encode("utf-8"))
            elif m.get("t") == "r":
                try:
                    set_winsize(master, m["c"], m["r"])
                except (KeyError, TypeError, ValueError, OSError):
                    pass
    except OSError:
        pass
    finally:
        stop.set()
        t.join(timeout=2)
        try:
            os.close(master)      # hangs up the tty; also lets an exiting shell finish flushing output
        except OSError:
            pass
        kill_shell(proc)
        if container:   # the container outlives its docker client, so remove it explicitly
            try:
                subprocess.run(["docker", "rm", "-f", container], capture_output=True, timeout=30)
            except (OSError, subprocess.TimeoutExpired):
                pass
