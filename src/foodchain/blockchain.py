"""Loopback-only EVM development adapter. No production signing keys."""
import asyncio
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse

from web3 import Web3

from foodchain.domain import AnchorReceipt, AnchorRequest

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / 'data/local-chain-deployment.json'
ARTIFACT = ROOT / 'blockchain/artifacts/EvidenceRegistry.json'


class LocalChainError(RuntimeError):
    pass


class LocalEVMProvider:
    def __init__(self, config_path: Path = CONFIG):
        if not config_path.exists():
            raise LocalChainError('Yerel sözleşme kurulmadı; önce deploy komutunu çalıştırın.')
        self.config = json.loads(config_path.read_text())
        url = urlparse(self.config['rpc_url'])
        if url.scheme != 'http' or url.hostname not in {'127.0.0.1', 'localhost'}:
            raise LocalChainError('Geliştirme sağlayıcısı yalnız loopback RPC kabul eder.')
        self.web3 = Web3(Web3.HTTPProvider(self.config['rpc_url'], request_kwargs={'timeout': 5}))
        self.artifact = json.loads(ARTIFACT.read_text())

    def _connect(self):
        w3 = self.web3
        if not w3.is_connected():
            raise LocalChainError('Yerel zincire ulaşılamıyor; npm start ile başlatın.')
        if w3.eth.chain_id != self.config['chain_id']:
            raise LocalChainError('Zincir kimliği uyuşmuyor.')
        code = bytes(w3.eth.get_code(self.config['address']))
        if not code or hashlib.sha256(code).hexdigest() != self.config['code_sha256']:
            raise LocalChainError('Sözleşme bulunamadı veya bytecode değişti; zincir sıfırlanmış olabilir.')
        contract = w3.eth.contract(address=self.config['address'], abi=self.artifact['abi'])
        if contract.functions.issuer().call() != self.config['issuer']:
            raise LocalChainError('Sözleşme yayıncısı uyuşmuyor.')
        return contract

    @staticmethod
    def _validate(request):
        if request.version < 1 or len(request.sha256) != 64:
            raise LocalChainError('Geçersiz belge sürümü veya SHA-256.')
        try:
            return bytes.fromhex(request.sha256)
        except ValueError as exc:
            raise LocalChainError('SHA-256 hex biçiminde olmalı.') from exc

    def read(self, request: AnchorRequest) -> AnchorReceipt:
        digest = self._validate(request)
        contract = self._connect()
        key = Web3.keccak(self.web3.codec.encode(['string', 'uint256'], [request.document_id, request.version]))
        stored, block = contract.functions.commitments(key).call()
        tx_hash = None
        if block:
            logs = contract.events.Anchored().get_logs(from_block=block, to_block=block,
                                                       argument_filters={'key': key})
            if len(logs) != 1:
                raise LocalChainError('Zincir kaydının işlem kanıtı bulunamadı.')
            tx_hash = Web3.to_hex(logs[0]['transactionHash'])
        return AnchorReceipt(provider='local_evm', status=('not_anchored' if not block else
                             'confirmed' if bytes(stored) == digest else 'mismatch'),
                             document_id=request.document_id, version=request.version, sha256=request.sha256,
                             chain_id=str(self.config['chain_id']), transaction_hash=tx_hash,
                             block_number=block or None)

    def submit(self, request: AnchorRequest) -> AnchorReceipt:
        if request.issuer_key_id != self.config['issuer']:
            raise LocalChainError('Yayıncı hesabı yapılandırmayla uyuşmuyor.')
        current = self.read(request)
        if current.status == 'mismatch':
            raise LocalChainError('Bu belge sürümü farklı bir özetle zaten kaydedilmiş.')
        if current.status == 'confirmed':
            return current
        contract = self._connect()
        tx = contract.functions.anchor(request.document_id, request.version, self._validate(request)).transact(
            {'from': self.config['issuer']})
        receipt = self.web3.eth.wait_for_transaction_receipt(tx, timeout=30)
        if receipt.status != 1:
            raise LocalChainError('Zincir işlemi başarısız.')
        return self.read(request)

    async def anchor(self, request: AnchorRequest) -> AnchorReceipt:
        return await asyncio.to_thread(self.submit, request)

    async def verify(self, request: AnchorRequest, receipt: AnchorReceipt) -> AnchorReceipt:
        if (receipt.document_id, receipt.version, receipt.sha256) != (request.document_id, request.version, request.sha256):
            raise LocalChainError('Makbuz istekle uyuşmuyor.')
        return await asyncio.to_thread(self.read, request)


def save_receipt(connect, receipt: AnchorReceipt, config: dict):
    with connect() as con:
        con.execute('''CREATE TABLE IF NOT EXISTS anchor_receipts (
            chain_id TEXT, contract_address TEXT, document_id TEXT, version INTEGER,
            payload TEXT NOT NULL, PRIMARY KEY(chain_id, contract_address, document_id, version))''')
        con.execute('INSERT OR REPLACE INTO anchor_receipts VALUES (?,?,?,?,?)',
                    (receipt.chain_id, config['address'], receipt.document_id, receipt.version, receipt.model_dump_json()))
