"""Run live checks only with FOODCHAIN_TEST_CHAIN=1 and a deployed local chain."""
import os
from uuid import uuid4

import pytest
from pydantic import ValidationError

from foodchain.domain import AnchorRequest


def test_manifest_rejects_invalid_digest_and_version():
    for changes in ({'version': 0}, {'sha256': 'not-a-hash'}, {'sha256': ' ' * 64}):
        values = dict(document_id='test', version=1, sha256='a' * 64, issuer_key_id='test')
        values.update(changes)
        with pytest.raises(ValidationError):
            AnchorRequest(**values)


@pytest.mark.skipif(os.environ.get('FOODCHAIN_TEST_CHAIN') != '1', reason='Requires explicit local EVM')
def test_real_chain_immutable_authorized_and_idempotent():
    from foodchain.blockchain import LocalEVMProvider, LocalChainError
    provider = LocalEVMProvider()
    request = AnchorRequest(document_id='TEST-' + uuid4().hex, version=1,
                            sha256='a' * 64, issuer_key_id=provider.config['issuer'])
    assert provider.read(request).status == 'not_anchored'
    receipt = provider.submit(request)
    assert receipt.status == 'confirmed' and receipt.transaction_hash
    assert provider.submit(request).transaction_hash == receipt.transaction_hash
    changed = request.model_copy(update={'sha256': 'b' * 64})
    assert provider.read(changed).status == 'mismatch'
    with pytest.raises(LocalChainError, match='zaten'):
        provider.submit(changed)
    contract = provider._connect()
    # Direct chain writes must also reject replacement, bypassing the Python guard.
    with pytest.raises(Exception, match='already anchored'):
        contract.functions.anchor(request.document_id, 1, bytes.fromhex('b' * 64)).transact(
            {'from': provider.config['issuer']})
    with pytest.raises(Exception, match='unauthorized issuer'):
        contract.functions.anchor(request.document_id, 2, bytes.fromhex('a' * 64)).transact(
            {'from': provider.web3.eth.accounts[1]})
    assert provider.read(request).status == 'confirmed'


def test_api_reports_chain_failure_without_confirming(monkeypatch):
    from foodchain import app as store
    from foodchain import blockchain
    class BrokenProvider:
        def __init__(self):
            raise RuntimeError('offline')
    monkeypatch.setattr(blockchain, 'LocalEVMProvider', BrokenProvider)
    # Force the configured branch without depending on a real deployment.
    class Configured:
        def exists(self):
            return True
    monkeypatch.setattr(blockchain, 'CONFIG', Configured())
    result = store.document_integrity('EV-UN-01')
    assert result['integrity_status'] == 'matches_manifest'
    assert result['anchor_status'] == 'unavailable'
    assert 'chain_receipt' not in result
