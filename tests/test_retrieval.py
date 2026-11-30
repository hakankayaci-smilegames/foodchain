"""GraphRAG retrieval boundary on the small starter fixture."""
from fastapi.testclient import TestClient

from foodchain.app import app

client = TestClient(app)


def _retrieve(lot_id, question_type, **extra):
    response = client.post('/api/retrieve', json={'lot_id': lot_id, 'question_type': question_type,
                                                   'question': 'Bu ürün nereden geliyor?', **extra})
    assert response.status_code == 200, response.text
    return response.json()


def test_origin_paths_stay_inside_the_lot_and_report_undocumented_origins():
    result = _retrieve('BIS-001-A', 'ingredient_origin')
    path_nodes = {node for path in result['graph_paths'] for node in path}
    assert 'TARLA-01' in path_nodes and 'SUT-01' in path_nodes
    assert not path_nodes & {'FINDIK-01', 'MISIR-01', 'BIS-002-A'}
    assert any('SUT-01' in note for note in result['missing'])
    assert result['generated_answer'] is None
    assert all(chunk['document_id'] in result['evidence_ids'] for chunk in result['chunks'])


def test_risk_impact_question_uses_declared_case():
    affected = _retrieve('BIS-002-A', 'risk_impact', case_id='DEMO-RISK-UN-01')
    assert affected['facts']['risk_case_id'] == 'DEMO-RISK-UN-01'
    unaffected = _retrieve('BIS-003-A', 'risk_impact', case_id='DEMO-RISK-UN-01')
    assert unaffected['status'] == 'insufficient_evidence'
    assert any('etkilemiyor' in note for note in unaffected['missing'])


def test_retrieve_rejects_non_finished_lot():
    response = client.post('/api/retrieve', json={'lot_id': 'UN-01', 'question_type': 'why_warning',
                                                  'question': 'neden uyarı var'})
    assert response.status_code == 422


def test_lot_without_analysis_is_no_report_not_safe():
    body = client.get('/api/lots/BIS-001-A/analyses').json()
    assert body['status'] == 'no_report' and body['analyses'] == []
