"""QR carrier for local demo lot IDs."""

import argparse
from pathlib import Path

import cv2
import numpy as np
import qrcode

from foodchain.kiosk_core import normalize_qr_payload


def make_qr_image(payload: str) -> np.ndarray:
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=4)
    qr.add_data(payload)
    qr.make(fit=True)
    return cv2.cvtColor(np.array(qr.make_image(fill_color="black", back_color="white").convert("RGB")), cv2.COLOR_RGB2BGR)


try:  # zbar: on a Pi 3 it read a glare-heavy screen QR in ~0.1 s where OpenCV failed after ~0.5 s
    from pyzbar.pyzbar import ZBarSymbol
    from pyzbar.pyzbar import decode as _zbar_decode
except ImportError:  # pyzbar or the libzbar shared library is missing
    _zbar_decode = None


def decode_frame(frame: np.ndarray, detector: cv2.QRCodeDetector | None = None) -> str | None:
    """Return the normalised lot code in ``frame``; any non-demo QR content is ignored."""
    if _zbar_decode is not None:
        gray = frame if frame.ndim == 2 else cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        for symbol in _zbar_decode(gray, symbols=[ZBarSymbol.QRCODE]):
            code = normalize_qr_payload(symbol.data.decode("utf-8", "replace"))
            if code:
                return code
        return None
    text, _, _ = (detector or cv2.QRCodeDetector()).detectAndDecode(frame)
    return normalize_qr_payload(text) if text else None


class QRWorker:
    """Decodes the most recent camera frame off the GUI thread.

    On a Raspberry Pi 3 one decode takes ~0.3-0.5 s, so running it in the Tk loop froze the
    preview. The GUI hands over frames with ``submit`` (older unprocessed frames are dropped)
    and polls ``take_result``.
    """

    def __init__(self, max_width: int = 640):
        import threading

        self.max_width = max_width
        self._detector = cv2.QRCodeDetector()
        self._cond = threading.Condition()
        self._frame: np.ndarray | None = None
        self._result: str | None = None
        self._running = True
        self.last_decode_ms: float | None = None
        self._thread = threading.Thread(target=self._run, name="qr-decode", daemon=True)
        self._thread.start()

    def submit(self, frame: np.ndarray) -> None:
        with self._cond:
            self._frame = frame
            self._cond.notify()

    def take_result(self) -> str | None:
        with self._cond:
            result, self._result = self._result, None
            return result

    def clear(self) -> None:
        with self._cond:
            self._frame = None
            self._result = None

    def stop(self) -> None:
        with self._cond:
            self._running = False
            self._cond.notify()
        self._thread.join(timeout=2)

    def _run(self) -> None:
        import time

        while True:
            with self._cond:
                while self._running and self._frame is None:
                    self._cond.wait()
                if not self._running:
                    return
                frame, self._frame = self._frame, None
            if frame.shape[1] > self.max_width:
                scale = self.max_width / frame.shape[1]
                frame = cv2.resize(frame, (self.max_width, int(frame.shape[0] * scale)))
            started = time.perf_counter()
            code = decode_frame(frame, self._detector)
            self.last_decode_ms = (time.perf_counter() - started) * 1000
            if code:
                with self._cond:
                    self._result = code


def main() -> None:
    parser = argparse.ArgumentParser(description="Sentetik parti QR kartları üretir")
    parser.add_argument("--output", type=Path, default=Path("demo_qr"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    from foodchain.app import all_records

    for node in all_records("nodes"):
        if node["type"] == "finished_lot":
            code = f"FC-{node['id']}"
            path = args.output / f"{code}.png"
            cv2.imwrite(str(path), make_qr_image(code))
            print(path)


if __name__ == "__main__":
    main()
