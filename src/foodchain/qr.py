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


def decode_frame(frame: np.ndarray) -> str | None:
    text, _, _ = cv2.QRCodeDetector().detectAndDecode(frame)
    return normalize_qr_payload(text) if text else None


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
