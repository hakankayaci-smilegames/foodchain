"""Camera capture on a background thread; the GUI only ever reads the latest frame."""

from __future__ import annotations

import threading

import cv2
import numpy as np


class CameraSource:
    def __init__(self, index: int = 0, width: int = 640, height: int = 480):
        self.index, self.width, self.height = index, width, height
        self._lock = threading.Lock()
        self._frame: np.ndarray | None = None
        self._seq = 0
        self._running = False
        self._thread: threading.Thread | None = None
        self.failed = False

    def start(self) -> bool:
        if self._running:
            return True
        cap = cv2.VideoCapture(self.index)
        if not cap.isOpened():
            cap.release()
            self.failed = True
            return False
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.failed = False
        self._running = True
        self._thread = threading.Thread(target=self._loop, args=(cap,), name="camera", daemon=True)
        self._thread.start()
        return True

    def _loop(self, cap) -> None:
        misses = 0
        while self._running:
            ok, frame = cap.read()
            if not ok:
                misses += 1
                if misses > 30:
                    self.failed = True
                    break
                continue
            misses = 0
            with self._lock:
                self._frame = frame
                self._seq += 1
        cap.release()

    def latest(self) -> tuple[int, np.ndarray | None]:
        with self._lock:
            return self._seq, self._frame

    def stop(self) -> None:
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None
        with self._lock:
            self._frame = None
