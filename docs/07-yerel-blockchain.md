# Yerel blockchain entegrasyonu

30 Kasım 2026. Kullanıcının onayladığı hedef: belgeyi kaydet, zincire SHA-256 özetini yaz, özgün ve değiştirilmiş belgeyi karşılaştır. Mimari tercihi: mevcut Python sağlayıcı portunu kullanan yerel EVM. Docker gerektirmeyen Ganache 7.9.2 geliştirme düğümü, Solidity 0.8.30 ve web3.py 7 kullanıldı. Ganache arşivlenmiş bir geliştirme aracıdır; bu kurulumun çok kurumlu dağıtıma taşınması için Besu gibi desteklenen bir ağ ayrıca kurulmalıdır.

## Kurulum ve kullanım

Depo kökünden Python bağımlılıklarını `uv sync` ile kurun. Node yalnız geliştirme zinciri ve Solidity derleyicisi için kullanılır; kiosk Python olarak kalır.

Birinci terminal:

```sh
npm --prefix blockchain ci --ignore-scripts
npm --prefix blockchain run compile
npm --prefix blockchain start
```

İkinci terminal:

```sh
uv run python -m foodchain.chain_cli deploy
uv run python -m foodchain.chain_cli anchor --document EV-UN-01
uv run python -m foodchain.chain_cli verify --document EV-UN-01
uv run python -m foodchain.chain_cli verify --document EV-UN-01 --candidate-file /tam/yol/degistirilmis.txt
```

`--version N` belirli bir yerel belge sürümünü seçer. Aday dosya karşılaştırması dosyanın tam byte içeriğini kullanır; ilk kayıt sentetik `body.strip().encode('utf-8')` gövdesidir. Satır sonu farkı da hash değiştirir. Aday dosya yerel belgeyi veya zincir kaydını değiştirmez. Komut JSON içinde `confirmed`, `mismatch` veya `not_anchored` döndürür. Bağlantı/kurulum hataları sıfırdan farklı çıkış koduyla bildirilir.

API açıkken `GET /api/documents/EV-UN-01/verify` hem yerel bütünlüğü hem canlı zincir okumasını sunar. Zincire erişilemiyorsa `anchor_status=unavailable` olur. Yapılandırma yoksa `not_anchored` kalır. Bu uç işlem imzalamaz. Kiosk ekranının doğrulama durumlarına bağlanması sonraki UI entegrasyonudur; mevcut ürün alanındaki genel “henüz entegre edilmedi” metni bütün belgelerin durumu yerine kullanılamaz.

## Sözleşme ve güven sınırı

`EvidenceRegistry.sol` yalnız kurucu yayıncının yazmasına izin verir. `(documentId, version)` anahtarı Solidity ABI kodlamasından keccak256 ile üretilir. Değer SHA-256 belge özeti ve blok numarasıdır; `Anchored` olayı belge kimliğini, sürümü ve özeti taşır. Aynı anahtar üzerine yazılamaz. Düzeltme yeni belge sürümü olarak eklenir. Belge metni, kişisel sağlık bilgileri ve görseller zincire yazılmaz. Schema sürümü henüz zincir kaydının parçası değildir.

Python adaptörü doğru chain ID, sözleşme kod özeti ve yayıncı adresini kontrol eder; doğrulamada mapping ve olaydan işlem kimliğini yeniden okur. Tekrar ankraj aynı kayıt varsa aynı makbuzu döndürür; farklı hash varsa reddeder. Zincir yazılmış fakat SQLite yazımı kesilmişse komutu tekrar çalıştırmak makbuzu geri getirir. Ağ çağrısı bekleme sınırına ulaşırsa işlem daha sonra tamamlanmış olabilir; tekrar denemeden önce zincir okunur. SQLite `anchor_receipts` yalnız önbellek/audit kolaylığıdır; doğrulamanın otoritesi canlı zincir okumasıdır.

`data/local-chain/` zincir verisini, `data/local-chain-deployment.json` bağlantı/sözleşme bilgisini tutar; Git'e girmez. Derlenmiş artifact ve kaynak Git'tedir. Zincir `127.0.0.1:8545` üzerinde, chain ID 1337 ile açılır. Geliştirme hesapları düğümde açıktır; yalnız yerel gösterimde kullanılır. Kiosk veya gerçek ağ için özel anahtar gömülmemiştir. Ganache bazı Node sürümlerinde native µWS yerine JavaScript uygulamasına düşebilir; bu bir performans uyarısıdır.

Düğümü kapatıp aynı komutla açmak aynı veri dizinini kullanır. Zinciri sıfırlamak için önce düğümü kapatmak, sonra **hem** zincir dizinini **hem** deployment JSON dosyasını silmek gerekir; eski makbuzlar yeni ağda geçerli olmaz. Bu işlem geçmişi siler; normal kullanımda yapılmaz.

Bu tek düğümlü ağ EVM işlemleri ve sözleşme kısıtlarını gösterir; bağımsız kurumlar arasında dağıtık güven veya gerçek laboratuvar doğruluğu kanıtı sağlamaz. Çok kurumlu aşamada kurum kimliği/rolleri, güvenli imzalama, konsensüs, yedekleme ve dağıtım ayrı iş kalemleridir. Ücretli API veya gerçek para gerekmez.

## Kontrol

```sh
uv run pytest -q
FOODCHAIN_TEST_CHAIN=1 uv run pytest -q tests/test_blockchain.py
```

Canlı test yeni `TEST-*` kimlikleriyle yalnız geliştirme zincirine kayıt ekler. İdempotency, değişiklik tespiti, doğrudan sözleşme üzerine yazma girişimi ve yetkisiz yayıncı sınanır. Normal testler ağ gerektirmez; canlı test açıkça etkinleştirilmezse atlanır. API bağlantı hatası ayrıca sınanır.

Teknik kaynaklar: [Ganache CLI seçenekleri](https://archive.trufflesuite.com/docs/ganache/reference/cli-options/), [web3.py sözleşme işlemleri](https://web3py.readthedocs.io/en/stable/web3.contract.html).
