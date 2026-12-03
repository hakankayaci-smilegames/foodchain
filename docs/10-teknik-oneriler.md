# Teknik iyileştirme önerileri

30 Kasım 2026. Bu belge kod incelemesinden çıkan **öneri** listesidir; buradaki maddeler uygulanmış özellik sayılmaz. **3 Aralık durumu:** madde 3 (iddia–kaynak doğrulayıcı) `foodchain.rag.validate` ile uygulandı; madde 4'ten ortak hat ve temizlik senaryoları raf verisine eklendi; madde 9 (kamera ve QR ayrı iş parçacığında, zbar) uygulandı; madde 10 PyQt6 kioskla farklı biçimde karşılandı (profil kutuları, analiz ve endeks ekranları). Madde 1, 2, 5–8 ve 11 açık. Öncelik: P1 yakında doğruluk/güveni etkiler, P2 ölçek ve bakım, P3 iyileştirme. Her maddede doğrulanmış gözlem ile öneri ayrı yazılmıştır.

## P1 — Doğruluk ve güven

### 1. Belge sürüm numarası veritabanı geçmişine bağlı (zincir doğrulamasını bozabilir)

**Gözlem:** `documents.sync_evidence_documents` sürümü `MAX(version)+1` ile verir. Aynı içerik, geçmişi olan bir veritabanında 2. sürüm, boş bir veritabanında 1. sürüm olur. Zincir anahtarı `(documentId, version)` olduğundan, başka bir bilgisayarda (veya `demo.sqlite3` silinince) aynı belge farklı sürüm numarasıyla doğrulanır. Katalog tesliminde başlangıç belgelerinin metni değiştiği için bu durum bugün `EV-UN-01` dışındaki belgelerde zaten oluşabilir.

**Öneri:** Sürüm kimliğini içerikten türetin ya da sürüm geçmişini veri setinin parçası yapın:
- Seçenek A (önerilen): zincire `(documentId, sha256)` yazılsın; doğrulama "bu özet bu belge için yayımlandı mı" sorusunu sorsun. Sözleşmede `mapping(bytes32 => mapping(bytes32 => uint256)) anchoredAt` gibi bir yapı yeterlidir. Sıra numarası yerelde görüntüleme amaçlı kalır.
- Seçenek B: `evidence` kayıtlarına `version` alanı eklenip üretici/fixture tarafından verilsin; SQLite yalnız bu değeri doğrulasın.
- Her iki durumda `created_at` (duvar saati) manifest özetine girmemeli; şu an girmiyor, bu korunmalı.

### 2. Türkçe büyük `İ` harfi leksik aramada eşleşmiyor

**Gözlem:** Python'da `'İçerik'.casefold()` sonucu `'i̇çerik'` (i + birleşik nokta U+0307) olur; `'içerik'` ile eşleşmez. `search_chunks` hem sorguyu hem parçayı `casefold` ile karşılaştırdığından, büyük harfle başlayan Türkçe kelimeler (İçindekiler, İthal, İşleme) skor almaz.

**Öneri:** Tek bir normalizasyon fonksiyonu: önce `İ→i`, `I→ı` dönüşümü, sonra `lower()`; ardından `unicodedata.normalize("NFC")`. Daha kalıcı çözüm SQLite FTS5 (`tokenize="unicode61 remove_diacritics 2"`) ve `bm25()` sıralamasıdır; kanıt kapsamı filtresi (`document_id IN (...)`) korunur. Normalizasyon için Türkçe test cümleleri eklenmeli.

### 3. Kanıt paketinde iddia–kaynak doğrulaması (LLM adaptöründen önce)

**Gözlem:** `GeneratedAnswer.claims` alanı var ama doğrulayıcı yok.

**Öneri:** LLM sağlayıcısı (kullanıcı tercihi OpenAI) bağlanmadan önce sağlayıcıdan bağımsız bir `validate_answer(packet, answer)` yazılsın: her iddianın `support_chunk_ids` değerleri paketteki parçalarda, `support_path_indexes` değerleri `graph_paths` aralığında olmalı; desteksiz iddia varsa cevap reddedilip `abstained=True` dönülmeli. Alerjen/uyarı cümleleri LLM'den değil `facts` alanından kalıpla üretilmeli. Bu, docs/06 ve D12 kararının kodda zorlanmasıdır ve sahte bir sağlayıcıyla (ücretsiz) test edilebilir.

### 4. Eksik senaryolar

Üreticiye eklenmesi önerilenler: (a) değişmiş belge — v1 ankrajlı, v2 değişmiş; beklenen `mismatch`/`not_anchored`; (b) reçete sürümü değişimi — aynı üründe R1→R2, eski partiler eski reçeteye bağlı; (c) geri çağırma — bölünmüş sevkiyatta etkilenen market listesi; (d) çelişen belge — üretim kaydı ile sevkiyat miktarı uyuşmuyor. Her biri için beklenen sonuç üretim günlüğünden yazılmalı.

## P2 — Mimari, ölçek, bakım

### 5. `app.py` içe aktarılırken veri yükleniyor

**Gözlem:** `import foodchain.app` veri setini okur, SQLite'ı sıfırlar ve belge senkronu yapar. Bu yüzden aynı süreçte iki veri seti test edilemiyor (geniş katalog testi alt süreç kullanmak zorunda kaldı), kiosk ve API aynı dosyayı paylaşınca seed yarışı olabilir.

**Öneri:** `Store(dataset_path, db_path)` sınıfı + FastAPI `lifespan` içinde kurulum; kiosk aynı sınıfı doğrudan oluştursun. `connect()` her çağrıda yeni bağlantı açıyor ve `CREATE TABLE` çalıştırıyor; süreç başına tek bağlantı (WAL kipi) ve şema oluşturmanın tek seferde yapılması yeterli.

### 6. Genel `records(kind,id,payload)` tablosu yerine tipli şema

**Gözlem:** Yalnız `RiskCaseRecord` ve retrieval sözleşmeleri Pydantic ile tipli; ürün, düğüm, kenar ve analiz kayıtları serbest sözlük. `pydantic` doğrudan bağımlılık olarak yazılmamış, FastAPI üzerinden geliyor.

**Öneri:** `Product`, `FinishedLot`, `IngredientLot`, `Edge`, `AnalysisResult` Pydantic modelleri; seed sırasında `model_validate`. Sorgu yükü artarsa `nodes`, `edges(from_id, to_id, kind, source_id)` tabloları ve indeksler; NetworkX türetilmiş görünüm olarak kalır. `pyproject.toml` içine `pydantic>=2,<3` ve `[project.scripts]` (`foodchain-kiosk`, `foodchain-catalog`) eklenmeli.

### 7. Toplu (Merkle) ankraj

**Gözlem:** Her belge ayrı işlem; geniş katalogda 1.022 belge = 1.022 işlem. Docs/09 "toplu ankraj yok" diyor.

**Öneri:** Veri seti sürümü başına belge özetlerinin sıralı Merkle kökü tek işlemde yazılsın (`anchorBatch(datasetId, root, leafCount)`); tek belge doğrulaması Merkle kanıtıyla yapılsın (kanıt SQLite'ta saklanır). Mevcut tekil `anchor` fonksiyonu korunabilir. Ganache arşivlendiği için yerel geliştirme düğümü olarak Anvil (Foundry) veya Hardhat Network değerlendirilmeli; çok kurumlu aşama ayrı karar (Besu QBFT) olarak kalır.

### 8. Sürekli entegrasyon

**Gözlem:** Depoda CI yok.

**Öneri:** GitHub Actions: `uv sync --frozen`, `uv run pytest -q`, `uv run python -m foodchain.catalog_gen --output /tmp/c.json` ve üretilen `content_sha256` değerinin depodaki beklenen değerle karşılaştırılması (üretici çıktısı değişince bilinçli güncelleme gerektirir). İsteğe bağlı `ruff check`. Canlı zincir testi CI'da çalışmaz, bilinçli olarak atlanır.

## P3 — Kiosk ve Raspberry Pi

### 9. Kamera ve veri işleri arayüz iş parçacığında

**Gözlem:** `_camera_tick` her karede `cv2.QRCodeDetector().detectAndDecode` çalıştırıyor ve pasaport yüklemesi Tk ana döngüsünde. Masaüstünde pasaport ≈8 ms, ancak Pi'de QR çözme kare başına onlarca–yüzlerce ms olabilir (ölçülmedi).

**Öneri:** Çözmeyi bir işçi iş parçacığına alın (`queue.Queue`, en son kare), kareyi 640 px genişliğe küçültün, çözmeyi saniyede ~5 kez ile sınırlayın; dedektörü tek sefer oluşturun. Zincir doğrulaması da işçi iş parçacığında yapılsın, arayüz "doğrulanıyor…" göstersin. Pi'de `benchmark.py` ile aynı ölçüm tekrarlanmalı.

### 10. Geniş katalog için kiosk akışı

Öneri: tarama ana yol kalır; yedek olarak marka → ürün → parti seçen üç adımlı, sayfalı arama ekranı ve ekran klavyesi. Yeni "Analiz" sekmesi: `parameter_summary` değerlerini "ölçüldü / tespit edilmedi (LOQ) / ölçülmedi / raporlar çelişiyor / rapor yok" metinleriyle gösterir; hiçbir durum "güvenli" diye etiketlenmez. "Kaynak kayıtları" sekmesinde belge başına zincir durumu rozeti.

### 11. Dağıtım

Pi için `systemd --user` servisi veya masaüstü autostart girdisi, çökme sonrası yeniden başlatma, ekran koruyucu kapatma ve `FOODCHAIN_DATASET` ortam değişkeni. Kurulum adımları gerçek cihazda denenince docs/02'ye işlenmeli.
