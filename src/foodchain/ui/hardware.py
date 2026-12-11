"""Arduino Nano over USB serial (scanner LED, buzzer, accessibility button) and espeak-ng speech.

Protocol (see arduino/README.md): kiosk sends b"R" ready, b"S" read, b"E" error; Nano sends "BTN\\n".
Both parts are optional: without a Nano or espeak-ng the kiosk runs exactly as before.
"""

from __future__ import annotations

import glob
import os
import shutil
import subprocess
import sys
import termios

from PyQt6.QtCore import QObject, QSocketNotifier, pyqtSignal


def find_port() -> str | None:
    """FOODCHAIN_NANO overrides; otherwise the first USB serial device (clone Nanos are ttyUSB, CH340)."""
    if "FOODCHAIN_NANO" in os.environ:
        return os.environ["FOODCHAIN_NANO"] or None  # empty value turns the Nano off
    ports = sorted(glob.glob("/dev/ttyUSB*")) + sorted(glob.glob("/dev/ttyACM*"))
    return ports[0] if ports else None


class Nano(QObject):
    button = pyqtSignal()

    def __init__(self, port: str | None, find=None):
        """`find` re-looks for the port on each send while disconnected, so a Nano plugged in
        (or re-plugged) after the kiosk started is picked up. Opening resets the Nano (~2 s boot)."""
        super().__init__()
        self.fd: int | None = None
        self._buf = b""
        self._find = find
        self._reported: set[str] = set()
        self._open(port)

    def _open(self, port: str | None) -> None:
        if not port:
            return
        try:
            fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            attrs = termios.tcgetattr(fd)
            attrs[0] = attrs[1] = attrs[3] = 0  # raw: no line editing, echo or newline translation
            attrs[2] |= termios.CLOCAL | termios.CREAD
            attrs[4] = attrs[5] = termios.B9600
            termios.tcsetattr(fd, termios.TCSANOW, attrs)
        except OSError as exc:  # missing device or no dialout permission: run without hardware
            if port not in self._reported:  # once per port, not on every send
                self._reported.add(port)
                print(f"Nano açılamadı ({port}): {exc}", file=sys.stderr)
            return
        print(f"Nano bağlandı: {port}", file=sys.stderr)
        self.fd = fd
        self._notifier = QSocketNotifier(fd, QSocketNotifier.Type.Read, self)
        self._notifier.activated.connect(self._read)

    def send(self, cmd: bytes) -> None:
        if self.fd is None and self._find:
            self._open(self._find())
        if self.fd is None:
            return
        try:
            os.write(self.fd, cmd)
        except OSError:  # unplugged
            self.close()

    def _read(self) -> None:
        try:
            data = os.read(self.fd, 256)
        except BlockingIOError:
            return
        except OSError:
            data = b""
        if not data:  # unplugged
            return self.close()
        self._buf += data
        *lines, self._buf = self._buf.split(b"\n")
        for line in lines:
            if line.strip() == b"BTN":
                self.button.emit()

    def close(self) -> None:
        if self.fd is not None:
            self._notifier.setEnabled(False)
            os.close(self.fd)
            self.fd = None


class Speaker:
    """One utterance at a time: a new one (another button press) cuts the previous one off."""

    def __init__(self):
        self.exe = shutil.which("espeak-ng")
        self._proc: subprocess.Popen | None = None

    def say(self, text: str) -> None:
        if not self.exe:
            print(f"espeak-ng yok; okunacaktı: {text}", file=sys.stderr)
            return
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()
        self._proc = subprocess.Popen([self.exe, "-v", "tr", "-s", "150", text],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def stop(self) -> None:
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()


def summary_text(product: dict, overview: dict[str, list[str]], names) -> str:
    """What the button reads aloud on a product page: a short summary, name and possible dangers."""
    parts = [product.get("name", "Ürün") + "."]
    for level, title in (("contains", "İçerir"), ("possible", "Bulaşma ihtimali"), ("unverified", "Doğrulanamadı")):
        if overview.get(level):
            parts.append(f"{title}: {', '.join(names(a) for a in overview[level])}.")
    if not any(overview.get(k) for k in ("contains", "possible", "unverified")):
        parts.append("Kayıtlarda alerjen bulgusu yok.")
    return " ".join(parts)


IDLE_TEXT = "Ürünün üzerindeki QR kodunu kameraya gösterin. Okununca ürün bilgisi için butona tekrar basın."
