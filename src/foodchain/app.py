import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import networkx as nx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from foodchain.docgen.text import content_text, documents_path
from foodchain.documents import latest_manifests, sync_evidence_documents, verify_document
from foodchain.domain import RetrievalRequest, RiskCaseRecord
from foodchain.graphrag import retrieve
from foodchain.risk import calculate_impact

ROOT = Path(__file__).resolve().parents[2]
# FOODCHAIN_DATASET selects the seed file; the small hand-written fixture stays the default.
SEED_PATH = Path(os.environ.get('FOODCHAIN_DATASET', ROOT / 'data/demo.json'))
if not SEED_PATH.exists():
    raise SystemExit(f'Veri seti bulunamadı: {SEED_PATH}. Geniş katalog için önce '
                     '`uv run python -m foodchain.catalog_gen` çalıştırın.')
SEED = json.loads(SEED_PATH.read_text(encoding='utf-8'))


def _merge_documents(seed: dict) -> None:
    """Swap evidence bodies for their generated realistic text; the record text stays in source_body."""
    path = documents_path(SEED_PATH)
    if not path.exists():
        return
    documents = json.loads(path.read_text(encoding='utf-8')).get('documents', {})
    for evidence in seed.get('evidence', []):
        doc = documents.get(evidence['id'])
        if doc and doc.get('content'):
            evidence['source_body'] = evidence['body']
            evidence['body'] = content_text(doc['content'])
            evidence['doc_kind'] = (doc.get('skeleton') or {}).get('kind')
            evidence['has_content'] = True


_merge_documents(SEED)
# Each dataset gets its own DB so append-only document history never mixes datasets.
DB_PATH = Path(os.environ.get('FOODCHAIN_DB', SEED_PATH.with_suffix('.sqlite3')))
RECORD_KINDS = ('products', 'brands', 'organizations', 'nodes', 'evidence', 'risk_cases', 'analyses',
                'certificates', 'cleanings')
_GRAPH_CACHE: nx.MultiDiGraph | None = None
app = FastAPI(title='FoodChain Demo')


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA foreign_keys = ON')
    con.execute('CREATE TABLE IF NOT EXISTS records (kind TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(kind,id))')
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def seed():
    global _GRAPH_CACHE
    _GRAPH_CACHE = None
    with connect() as con:
        con.execute('DELETE FROM records')
        for kind in RECORD_KINDS:
            con.executemany('INSERT INTO records VALUES (?,?,?)',
                            [(kind, item['id'], json.dumps(item, ensure_ascii=False)) for item in SEED.get(kind, [])])
        con.executemany('INSERT INTO records VALUES (?,?,?)',
                        [('edges', str(i), json.dumps(item, ensure_ascii=False)) for i, item in enumerate(SEED['edges'])])
    sync_evidence_documents(connect, SEED['evidence'])


def all_records(kind):
    with connect() as con:
        return [json.loads(row['payload']) for row in con.execute('SELECT payload FROM records WHERE kind=?', (kind,))]


def one_record(kind, id):
    with connect() as con:
        row = con.execute('SELECT payload FROM records WHERE kind=? AND id=?', (kind, id)).fetchone()
        return json.loads(row['payload']) if row else None


seed()


def graph():
    """Records are read-only after seed(), so the derived graph is built once per seed.

    Callers must treat the returned graph as immutable.
    """
    global _GRAPH_CACHE
    if _GRAPH_CACHE is not None:
        return _GRAPH_CACHE
    g = nx.MultiDiGraph()
    for node in all_records('nodes'):
        g.add_node(node['id'], **node)
    for edge in all_records('edges'):
        if edge['from'] not in g or edge['to'] not in g or not edge.get('source_id'):
            raise ValueError('Geçersiz kaynak ilişkisi')
        g.add_edge(edge['from'], edge['to'], **edge)
    nx.freeze(g)
    _GRAPH_CACHE = g
    return g


def finished_lot(lot_id: str) -> tuple[dict, dict] | None:
    """Resolve a finished lot and its product through the explicit product_id field."""
    node = one_record('nodes', lot_id)
    if not node or node.get('type') != 'finished_lot':
        return None
    product = one_record('products', node.get('product_id', ''))
    return (node, product) if product else None


def first_lot_codes() -> dict[str, str]:
    """Product id -> scannable code of its earliest finished lot."""
    codes: dict[str, str] = {}
    for node in sorted(all_records('nodes'), key=lambda n: n['id']):
        if node.get('type') == 'finished_lot' and node.get('product_id'):
            codes.setdefault(node['product_id'], 'FC-' + node['id'])
    return codes


class CodeInput(BaseModel):
    code: str


@app.get('/api/health')
def health():
    return {'status': 'ok', 'demo': True}


@app.get('/api/products')
def products():
    codes = first_lot_codes()
    return [dict(p, demo=True, code=codes.get(p['id'])) for p in all_records('products')]


@app.get('/api/brands')
def brands():
    return all_records('brands')


@app.get('/api/organizations')
def organizations():
    return all_records('organizations')


@app.post('/api/resolve')
def resolve(payload: CodeInput):
    code = payload.code.strip().upper().removeprefix('FC-')
    if one_record('products', code):
        return {'product_id': code, 'lot_id': None, 'message': 'Ürün bulundu; parti bilgisi yok.'}
    match = finished_lot(code)
    if match:
        return {'product_id': match[1]['id'], 'lot_id': code, 'message': 'Parti bulundu.'}
    raise HTTPException(404, 'Kod bulunamadı')


@app.get('/api/lots/{lot_id}')
def lot(lot_id: str):
    match = finished_lot(lot_id)
    if not match:
        raise HTTPException(404, 'Parti bulunamadı')
    node, product = match
    serving = product.get('serving_g', 30)
    return dict(product, lot_id=lot_id, demo=True,
                lot_details=node,
                carbs_per_serving_g=round(product['carbs_per_100g'] * serving / 100, 1),
                # Anchoring is per document version: see /api/documents/{id}/verify.
                blockchain_status='belge bazlı; kaynak kaydı doğrulamasına bakın',
                graphrag_status='yalnız kanıt erişimi; LLM cevabı yok')


@app.get('/api/lots/{lot_id}/analyses')
def lot_analyses(lot_id: str):
    """Synthetic lab results for a lot. An empty list means no report, never 'safe'."""
    if not finished_lot(lot_id):
        raise HTTPException(404, 'Parti bulunamadı')
    results = sorted((a for a in all_records('analyses') if a['lot_id'] == lot_id), key=lambda a: a['id'])
    by_parameter: dict[str, set[str]] = {}
    for item in results:
        by_parameter.setdefault(item['parameter'], set()).add(item['result_status'])
    # Reports that disagree (one quantified, one not detected) are surfaced, never resolved silently.
    summary = {parameter: ('conflicting' if {'quantified', 'not_detected'} <= statuses
                           else 'quantified' if 'quantified' in statuses
                           else 'not_detected' if 'not_detected' in statuses else 'not_measured')
               for parameter, statuses in sorted(by_parameter.items())}
    return {'lot_id': lot_id, 'analyses': results, 'parameter_summary': summary,
            'status': 'reported' if results else 'no_report', 'demo': True}


@app.get('/api/lots/{lot_id}/trace')
def trace(lot_id: str, direction: str = 'backward'):
    g = graph()
    if lot_id not in g or direction not in {'backward', 'forward'}:
        raise HTTPException(404, 'İz bulunamadı')
    linked = nx.ancestors(g, lot_id) if direction == 'backward' else nx.descendants(g, lot_id)
    linked.add(lot_id)
    nodes = [g.nodes[n] for n in sorted(linked)]
    edges = [data for a, b, data in g.edges(data=True) if a in linked and b in linked]
    return {'nodes': nodes, 'edges': edges, 'demo': True}


@app.get('/api/evidence/{evidence_id}')
def evidence(evidence_id: str):
    item = one_record('evidence', evidence_id)
    if not item:
        raise HTTPException(404, 'Belge bulunamadı')
    return dict(item, demo=True)


@app.get('/api/documents/{document_id}/manifest')
def document_manifest(document_id: str):
    manifests = latest_manifests(connect, document_id)
    if not manifests:
        raise HTTPException(404, 'Belge manifesti bulunamadı')
    return manifests[0]


@app.get('/api/documents')
def documents():
    return latest_manifests(connect)


@app.get('/api/documents/{document_id}/verify')
def document_integrity(document_id: str, version: int | None = None):
    result = verify_document(connect, document_id, version)
    if result is None:
        raise HTTPException(404, 'Belge sürümü bulunamadı')
    from foodchain.blockchain import CONFIG, LocalEVMProvider
    from foodchain.domain import AnchorRequest
    if CONFIG.exists():
        try:
            provider = LocalEVMProvider()
            receipt = provider.read(AnchorRequest(
                document_id=document_id, version=result['version'],
                sha256=result['computed_sha256'], issuer_key_id=provider.config['issuer']))
            result['anchor_status'] = receipt.status
            result['chain_receipt'] = receipt.model_dump(mode='json')
        except Exception:
            result['anchor_status'] = 'unavailable'
            result['chain_error'] = 'Yerel zincir doğrulanamadı; bağlantıyı ve sözleşme kurulumunu kontrol edin.'
    return result


@app.post('/api/retrieve')
def retrieve_evidence(payload: RetrievalRequest):
    try:
        result = retrieve(payload, graph(), all_records('products'), all_records('evidence'),
                          all_records('risk_cases'), connect)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return result.model_dump(mode='json')


@app.get('/api/risk-cases')
def risk_cases():
    return [RiskCaseRecord.model_validate(item).model_dump(mode='json') for item in all_records('risk_cases')]


@app.get('/api/risk-cases/{case_id}/impact')
def risk_case_impact(case_id: str):
    raw_case = one_record('risk_cases', case_id)
    if not raw_case:
        raise HTTPException(404, 'Risk kaydı bulunamadı')
    try:
        case = RiskCaseRecord.model_validate(raw_case)
        g = graph()
        subject = g.nodes.get(case.subject_lot_id)
        if not subject or subject.get('type') not in {'ingredient_lot', 'finished_lot'}:
            raise ValueError('Risk kaydının özne kimliği bir hammadde/ürün partisi değil')
        if any(one_record('evidence', evidence_id) is None for evidence_id in case.source_evidence_ids):
            raise ValueError('Risk kaynağı kanıt kaydına bağlanmıyor')
        result = calculate_impact(case, g, all_records('products'))
    except (ValueError, KeyError) as exc:
        raise HTTPException(422, f'Risk kaydı doğrulanamadı: {exc}') from exc
    return result.model_dump(mode='json')
