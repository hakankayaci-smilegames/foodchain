from foodchain.qr import decode_frame, make_qr_image


def test_demo_qr_round_trip():
    image = make_qr_image('FC-BIS-001-A')
    assert decode_frame(image) == 'FC-BIS-001-A'


def test_unrelated_qr_is_ignored():
    image = make_qr_image('https://example.com/FC-BIS-001-A')
    assert decode_frame(image) is None
