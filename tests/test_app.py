from fastapi.testclient import TestClient
from foodchain.app import app

client = TestClient(app)

def test_products_and_trace():
    products = client.get('/api/products').json()
    assert len(products) == 3
    assert all(p['demo'] for p in products)
    lot = client.post('/api/resolve', json={'code': 'FC-BIS-001-A'}).json()['lot_id']
    detail = client.get(f'/api/lots/{lot}').json()
    assert detail['name'] == 'Sütlü Buğday Bisküvisi'
    assert 'gluten' in detail['warnings']
    trace = client.get(f'/api/lots/{lot}/trace?direction=backward').json()
    assert any(n['type'] == 'farm' for n in trace['nodes'])
    assert all(e['source_id'] for e in trace['edges'])

def test_unknown_and_lotless_code():
    assert client.post('/api/resolve', json={'code': 'unknown'}).status_code == 404
    r = client.post('/api/resolve', json={'code': 'FC-BIS-001'}).json()
    assert r['lot_id'] is None
    assert r['message'] == 'Ürün bulundu; parti bilgisi yok.'

def test_shared_input_forward_and_missing_warning():
    trace = client.get('/api/lots/UN-01/trace?direction=forward').json()
    finals = {n['id'] for n in trace['nodes'] if n['type'] == 'finished_lot'}
    assert {'BIS-001-A', 'BIS-002-A'} <= finals
    detail = client.get('/api/lots/BIS-003-A').json()
    assert 'bilgi_yetersiz' in detail['warnings']
    assert 'gluten' not in detail['warnings']

def test_evidence_and_kiosk():
    assert client.get('/api/evidence/EV-UN-01').status_code == 200
    assert client.get('/api/evidence/nope').status_code == 404
    page = client.get('/').text
    assert 'FoodChain' in page and 'Sentetik demo' in page
    assert 'Ürünü okutun' in page
    assert 'Bir bisküvinin' not in page

def test_trace_is_lot_specific_and_transport_visible():
    backward = client.get('/api/lots/BIS-001-A/trace?direction=backward').json()
    ids = {n['id'] for n in backward['nodes']}
    assert 'UN-01' in ids and 'SUT-01' in ids
    assert 'FINDIK-01' not in ids and 'MISIR-01' not in ids
    forward = client.get('/api/lots/BIS-001-A/trace?direction=forward').json()
    assert 'SEVK-BIS-001-A' in {n['id'] for n in forward['nodes']}

def test_every_trace_source_has_evidence():
    for direction in ('backward', 'forward'):
        trace = client.get(f'/api/lots/BIS-001-A/trace?direction={direction}').json()
        for edge in trace['edges']:
            assert client.get('/api/evidence/' + edge['source_id']).status_code == 200
