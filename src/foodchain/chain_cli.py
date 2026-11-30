"""Explicit local-chain administration; the kiosk never signs transactions."""
import argparse
import hashlib
import json
from pathlib import Path

from web3 import Web3
from foodchain.blockchain import ARTIFACT, CONFIG, LocalChainError, LocalEVMProvider, save_receipt
from foodchain.domain import AnchorRequest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['deploy', 'anchor', 'verify'])
    parser.add_argument('--document', default='EV-UN-01')
    parser.add_argument('--version', type=int)
    parser.add_argument('--candidate-file', type=Path, help='Compare exact file bytes with the on-chain SHA-256')
    args = parser.parse_args()
    try:
        if args.action == 'deploy':
            if CONFIG.exists():
                LocalEVMProvider()._connect()
                print('Sözleşme zaten kurulu: ' + str(CONFIG))
                return
            artifact = json.loads(ARTIFACT.read_text())
            w3 = Web3(Web3.HTTPProvider('http://127.0.0.1:8545', request_kwargs={'timeout': 5}))
            if not w3.is_connected() or w3.eth.chain_id != 1337:
                raise LocalChainError('127.0.0.1:8545 üzerinde chain ID 1337 bekleniyor.')
            issuer = w3.eth.accounts[0]
            factory = w3.eth.contract(abi=artifact['abi'], bytecode=artifact['bytecode'])
            receipt = w3.eth.wait_for_transaction_receipt(factory.constructor().transact({'from': issuer}), timeout=30)
            if receipt.status != 1:
                raise LocalChainError('Sözleşme kurulamadı.')
            config = {'rpc_url': 'http://127.0.0.1:8545', 'chain_id': 1337, 'address': receipt.contractAddress,
                      'issuer': issuer, 'deployment_transaction': Web3.to_hex(receipt.transactionHash),
                      'code_sha256': hashlib.sha256(bytes(w3.eth.get_code(receipt.contractAddress))).hexdigest()}
            CONFIG.parent.mkdir(parents=True, exist_ok=True)
            CONFIG.write_text(json.dumps(config, indent=2) + '\n')
            print(json.dumps(config, indent=2))
            return
        from foodchain.app import connect
        from foodchain.documents import verify_document
        manifest = verify_document(connect, args.document, args.version)
        if manifest is None:
            raise LocalChainError('Belge sürümü bulunamadı.')
        if manifest['integrity_status'] != 'matches_manifest':
            raise LocalChainError('Yerel belge bütünlüğü bozuk; ankraj engellendi.')
        if args.candidate_file and args.action != 'verify':
            raise LocalChainError('candidate-file yalnız verify ile kullanılabilir.')
        digest = (hashlib.sha256(args.candidate_file.read_bytes()).hexdigest() if args.candidate_file
                  else manifest['computed_sha256'])
        provider = LocalEVMProvider()
        request = AnchorRequest(document_id=args.document, version=manifest['version'], sha256=digest,
                                issuer_key_id=provider.config['issuer'])
        receipt = provider.submit(request) if args.action == 'anchor' else provider.read(request)
        if not args.candidate_file:
            save_receipt(connect, receipt, provider.config)
        print(receipt.model_dump_json(indent=2))
    except Exception as exc:
        parser.exit(1, f'Zincir işlemi tamamlanamadı: {exc}\n')


if __name__ == '__main__':
    main()
