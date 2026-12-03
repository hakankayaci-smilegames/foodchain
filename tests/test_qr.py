from foodchain.qr import decode_frame, make_qr_image


def test_demo_qr_round_trip():
    image = make_qr_image('FC-BIS-001-A')
    assert decode_frame(image) == 'FC-BIS-001-A'


def test_unrelated_qr_is_ignored():
    image = make_qr_image('https://example.com/FC-BIS-001-A')
    assert decode_frame(image) is None


def test_worker_decodes_latest_frame_off_thread_and_downscales():
    import time

    import cv2
    import numpy as np

    from foodchain.qr import QRWorker, make_qr_image

    worker = QRWorker(max_width=640)
    try:
        blank = np.full((960, 1280, 3), 255, dtype=np.uint8)
        qr = cv2.resize(make_qr_image("FC-BIS-002-A"), (400, 400), interpolation=cv2.INTER_NEAREST)
        blank[280:680, 440:840] = qr
        worker.submit(blank)
        deadline = time.time() + 10
        result = None
        while result is None and time.time() < deadline:
            result = worker.take_result()
            time.sleep(0.02)
        assert result == "FC-BIS-002-A"
        assert worker.take_result() is None
        worker.submit(blank)
        worker.clear()
        time.sleep(0.5)
        worker.clear()
        assert worker.take_result() is None
    finally:
        worker.stop()
