import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import networkx as nx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from foodchain.documents import latest_manifests, sync_evidence_documents, verify_document
from foodchain.domain import RetrievalRequest, RiskCaseRecord
from foodchain.graphrag import retrieve
from foodchain.risk import calculate_impact

ROOT = Path(__file__).resolve().parents[2]
SEED = json.loads((ROOT / 'data/demo.json').read_text(encoding='utf-8'))
DB_PATH = Path(os.environ.get('FOODCHAIN_DB', ROOT / 'data/demo.sqlite3'))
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
    with connect() as con:
        con.execute('DELETE FROM records')
        for kind in ('products', 'brands', 'organizations', 'nodes', 'evidence', 'risk_cases'):
            for item in SEED[kind]:
                con.execute('INSERT OR IGNORE INTO records VALUES (?,?,?)', (kind, item['id'], json.dumps(item, ensure_ascii=False)))
        for i, item in enumerate(SEED['edges']):
            con.execute('INSERT OR IGNORE INTO records VALUES (?,?,?)', ('edges', str(i), json.dumps(item, ensure_ascii=False)))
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
    g = nx.MultiDiGraph()
    for node in all_records('nodes'):
        g.add_node(node['id'], **node)
    for edge in all_records('edges'):
        if edge['from'] not in g or edge['to'] not in g or not edge.get('source_id'):
            raise ValueError('Geçersiz kaynak ilişkisi')
        g.add_edge(edge['from'], edge['to'], **edge)
    return g


class CodeInput(BaseModel):
    code: str


@app.get('/api/health')
def health():
    return {'status': 'ok', 'demo': True}


@app.get('/api/products')
def products():
    return [dict(p, demo=True, code=p['id'] + '-A') for p in all_records('products')]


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
    if one_record('nodes', code) and code.rsplit('-', 1)[0] in {p['id'] for p in all_records('products')}:
        return {'product_id': code.rsplit('-', 1)[0], 'lot_id': code, 'message': 'Parti bulundu.'}
    raise HTTPException(404, 'Kod bulunamadı')


@app.get('/api/lots/{lot_id}')
def lot(lot_id: str):
    node = one_record('nodes', lot_id)
    product = one_record('products', lot_id.rsplit('-', 1)[0])
    if not node or node['type'] != 'finished_lot' or not product:
        raise HTTPException(404, 'Parti bulunamadı')
    serving = product.get('serving_g', 30)
    return dict(product, lot_id=lot_id, demo=True,
                lot_details=node,
                carbs_per_serving_g=round(product['carbs_per_100g'] * serving / 100, 1),
                blockchain_status='henüz entegre edilmedi', graphrag_status='henüz entegre edilmedi')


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
