import pytest

from foodchain.kiosk_core import load_passport, normalize_qr_payload


def test_qr_payload_accepts_only_demo_lot_identifiers():
    assert normalize_qr_payload('  FC-BIS-001-A\n') == 'FC-BIS-001-A'
    assert normalize_qr_payload('https://example.com/FC-BIS-001-A') is None
    assert normalize_qr_payload('FC-BIS-001') is None
    assert normalize_qr_payload('FC-BIS-999-A') is None


def test_native_passport_uses_existing_lot_graph_and_sources():
    passport = load_passport('FC-BIS-001-A')
    assert passport['product']['name'] == 'Sütlü Buğday Bisküvisi'
    assert passport['lot_id'] == 'BIS-001-A'
    assert 'UN-01' in {node['id'] for node in passport['history']}
    assert 'SEVK-BIS-001-A' in {node['id'] for node in passport['history']}
    assert passport['evidence']
    order = [node['id'] for node in passport['history']]
    assert order.index('TARLA-01') < order.index('UN-01') < order.index('BIS-001-A') < order.index('SEVK-BIS-001-A') < order.index('MARKET-01')


def test_native_passport_rejects_product_without_lot():
    with pytest.raises(ValueError, match='parti'):
        load_passport('FC-BIS-001')
