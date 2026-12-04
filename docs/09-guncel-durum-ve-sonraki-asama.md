# Güncel durum ve devir notu

Güncelleme: **4 Aralık 2026** (önce §0'ı okuyun; §1–8 3 Aralık devridir ve hâlâ geçerlidir). Bu belge yarın çalışmaya buradan devam edilsin diye yazıldı: proje ne, ne yapıldı, hangi kararlar alındı, mimari nasıl, sırada ne var. Ayrıntılı kararlar [05](05-kararlar-ve-calisma-duzeni.md), GraphRAG [11](11-graphrag-mimarisi.md), değişiklikler [CHANGELOG](../CHANGELOG.md) içindedir. Eski (30 Kasım) durum notunun tamamı git geçmişindedir (`5f34fa1`).

## 0. 4 Aralık devri (en güncel)

**Yapılanlar (D27).** Kioskta profil kararını artık GraphRAG veriyor: 128 karar (16 parti × 8 profil) Claude Opus 5.5 alt ajanlarıyla API'siz, bir kez üretildi ve kural motoruyla denetlendi (128/128 aynı seviye). 83 sentetik belge gerçekçi metin + PDF + kiosk PNG'si oldu. Ürün ekranında referans görseldeki yıldız graf var; profil kartındaki "Grafta göster" kanıtları grafta yakıyor. A/B/C: seviye doğruluğu 13/16, 13/16, **15/16**; aynı hat soruları 1/4, 1/4, **4/4** (docs/11). Tasarım ve plan: `docs/superpowers/specs/2026-12-04-…`, `docs/superpowers/plans/2026-12-04-…`.

**Pi'ye kopyalama (bu turda yapılamadı — Pi bu ağdan erişilemedi).** Bu bilgisayar Pi ile aynı ağdayken:
```bash
uv run python -m foodchain.docgen.pdf     # yalnız belge içeriği değiştiyse (PDF + PNG depoda)
rsync -az --delete src tests li@192.168.0.195:foodchain/
rsync -az data/shelf.json data/shelf-documents.json data/answers li@192.168.0.195:foodchain/data/
rsync -az --delete --exclude '*.pdf' data/docs li@192.168.0.195:foodchain/data/
```
Sonra Pi masaüstündeki kısayolla aç; QR → yıldız graf, profil kartı, belge sayfaları denenmeli.

**Dikkat:** `data/shelf-documents.json` Pi'ye kopyalanmazsa kararların özeti tutmaz ve kiosk sessizce yalnız kural motoru kartlarını gösterir.

**Bilinen sınırlar (yeni).** Q03'te GraphRAG aşırı temkinli (doğrulanmış temizliğe rağmen "bulaşma ihtimali"). Doğrulayıcı Türkçe çekimli kaynak sözcüklerini ("kaydı") tanımıyor. Kanıt satırlarında belge parçası başlıkları ham kod içerebiliyor ("LRV-HAT-2 … · 2026-11-06"). Son incelemenin küçük bulguları kapatıldı (karar gösterilirken seviye yeniden denetleniyor, yıldız graf dokunuşları, her sayfa bandında sentetik ibare, eski sayfaların temizlenmesi, hatalı FOODCHAIN_TODAY). Belge içeriği değişirse kararların özeti değişir → `batch export/shard/import` yeniden çalıştırılmalı (yalnız eksik/eskimiş işler).

**Sıradaki adımlar.** 1) Pi'ye kopyala ve dene (7" ekran dahil). 2) Gerçek raf ürünleriyle QR eşlemesi — değişen ürünler için belge + karar yeniden üretimi. 3) Küresel GraphRAG ("Raf geneli" ekranı). 4) Rapor: docs/11'deki tablo ve sınırlılıklar. 5) Otomatik başlatma; Tkinter kioskunu kaldırma.

## 1. Proje bir cümlede

**TÜBİTAK 2204-A (lise)** projesi: market rafındaki bir ürünün QR'ı Raspberry Pi kioskunda okutulunca, ürünün tarladan rafa bütün özgeçmişi bir bilgi grafında izlenir; **GraphRAG + kural motoru** bu veriyi analiz edip kullanıcının profiline (Çölyak, süt/fındık alerjisi, helal, diyabet…) göre kanıtlı bir yorum üretir; belgelerin değişmediği blockchain özetleriyle doğrulanabilir.

Sunum düzeni (D20): fiziksel market rafına **markaları kapatılmış gerçek gıdalar** konur, üzerlerine sentetik kayda bağlı QR etiketleri yapıştırılır. Bütün üretim geçmişi, belge, sertifika ve analizler **sentetiktir**; marka/kuruluş adları tamamen hayalîdir, gerçek markayı çağrıştıran parodi ad kullanılmaz (D24).

## 2. Mimari (şu anki hâl)

```
QR etiketi ──► Pi 3B + USB webcam ──► PyQt6 kiosk (foodchain.ui)
                  zbar QR (ayrı iş parçacığı)        │
                                                     ▼
          data/shelf.json ─► SQLite records ─► NetworkX FoodGraph (parti/hat/tesis/tedarikçi/tarla/sevkiyat)
                                                     │
            ┌────────────────────────────────────────┼─────────────────────────────┐
            ▼                                        ▼                             ▼
  Kural motoru (analysis)               GraphRAG (rag)                     Belge katmanı (documents)
  profil kararı: İçerir / Bulaşma       yanal graf araması → numaralı      SHA-256 sürümlü belgeler;
  ihtimali / Doğrulanamadı / Bulgu      olgular F*, topluluk raporları R*, yerel EVM'e ankraj (blockchain,
  yok; Kanıt Yeterlilik Endeksi         belge parçaları C* → LLM → doğru-  kioskta gösterilmiyor)
                                        layıcı → önbellek (ağsız kiosk)
```

| Modül | Görev |
|---|---|
| `foodchain/app.py` | veri seti yükleme (`FOODCHAIN_DATASET`), SQLite, graf, FastAPI uçları |
| `foodchain/shelf.py` | 16 ürünlük raf veri seti üreticisi (deterministik) → `data/shelf.json` |
| `foodchain/catalog_gen.py` | 63 ürün / 306 partilik geniş sentetik katalog (ölçek testi) |
| `foodchain/analysis.py` | kural motoru: alerjen, helal, karbonhidrat, genel bakış kararları + kanıtlar; Kanıt Yeterlilik Endeksi |
| `foodchain/rag/` | GraphRAG: `context`, `communities`, `providers`, `validate`, `cache`, `evaluate` |
| `foodchain/ui/` | PyQt6 kiosk: `main` (gezinme), `verdicts` (ürün/profil/endeks/yolculuk), `screens`, `lineage` (graf çizimi), `crawl` (tüm düğmelere dokunan test aracı) |
| `foodchain/qr.py` | QR üretimi/çözümü (zbar → OpenCV yedek), `QRWorker`, A4 QR sayfası |
| `foodchain/documents.py`, `blockchain.py` | belge sürümleri ve yerel EVM ankrajı |
| `foodchain/kiosk.py` | eski Tkinter kiosk (yerine `foodchain.ui`; kaldırılacak) |

## 3. Alınan kararlar (özet)

| No | Karar |
|---|---|
| D13 → D22 | Tarayıcı yok, yerel uygulama. Tkinter yerine **PyQt6**; ekranlar 800×480 tabanlı ve ölçeklenir, **hiçbir ekran kaymaz**, uzun metin sayfalanır |
| D19 | Proje **2204-A** |
| D20 | Gerçek ürünler (markası kapalı) + sentetik kayıt + QR |
| D21 | QR çözücü **zbar**, ayrı iş parçacığında (Pi'de OpenCV ≈480 ms ve ekran QR'ında başarısız; zbar ≈100 ms) |
| D23 | LLM cevapları **önceden üretilip önbelleğe** alınır; kiosk ağsız çalışır; kioskta serbest metin yok, profil düğmeleri var |
| D24 | 16 ürünlük raf veri seti; her ürünün kendi **helal sertifikası** kaydı; parodi marka yok |
| D25 | Kioskun merkezi **kanıta dayalı yorum**; seviyelerde "güvenli" yoktur; "bulgu yok" her zaman "içermediğinin kanıtı değildir" notuyla; **Kanıt Yeterlilik Endeksi** 25/30/20/15/10 (güvenlik puanı değildir) |
| D26 | **GraphRAG**: yanal graf araması + Louvain topluluk raporları + atıflı LLM cevabı + doğrulayıcı + A/B/C karşılaştırması; seviyeyi kural motoru verir, LLM yalnız açıklar |
| — | Blockchain altyapısı yerinde ama **kioskta gösterilmiyor** (kullanıcı: sunum prototipinde gerek yok) |
| — | Depo kuralı: doğrudan `main`; kullanıcı PR istemedi |

## 4. Tamamlananlar (3 Aralık)

**Donanım (Pi 3B, 1 GB, Raspberry Pi OS 13 32 bit, labwc/Wayland, HDMI 1280×720, USB UVC webcam)**
- Bağımlılıklar `apt` ile (OpenCV, PyQt6, pyzbar, fonts-inter…); depo SSH/rsync ile kopyalanır (okul ağı HTTPS'i `MEB-CERT-TTVPN` ile araya girerek açıyor, Pi GitHub'a TLS ile bağlanamıyor).
- Kiosk Pi'de tam ekran çalışıyor, QR okuma "iyi hızda". Zincir dışı testler Pi'de geçiyor.

**Kiosk arayüzü (PyQt6)**
- Bekleme ekranı (nabız atan QR simgesi + "Okutmak için basın") → dokun → kamera → QR / örnek ürün.
- Ürün ekranı: ad, tarihler, helal düğmesi, **Kanıt halkası**; alerjen bandı (**İçerir / Bulaşma ihtimali / Doğrulanamadı**); 8 profil kutusu (her biri sonucunu renkle gösterir) + Yolculuk + Etiket/lab.
- Profil kartı: büyük karar başlığı + açıklama + **"Cevabın dayandığı kanıtlar"** satırları (belgeye/yola bağlantı).
- Endeks, helal sertifikası, yolculuk grafı (5 aşama), adım ayrıntısı, belge, etiket/laboratuvar ekranları; kayan geçişler; 60 sn hareketsizlikte başa dönüş.
- Çökme düzeltmeleri: `clicked(bool)` argümanının lambda varsayılanlarını ezmesi; tarama ekranı kısayol hatası. `ui.crawl` her düğmeye/kutuya dokunur: demo, geniş katalog uç senaryoları ve 16 raf ürününde **0 hata**.

**Veri**
- `data/shelf.json`: Mivora, Tanelio, Lorvena, Nobira, Kumbel, Yelmira markalarıyla 16 ürün (bisküvi, kraker, gofret, çikolata, 3 cips, süt, ayran, yoğurt, peynir); tarla → tedarikçi tesis → hammadde → hat → üretim → sevkiyat → market; belgeler, bazı analizler, **hat geçiş temizliği kayıtları** (doğrulanmış / yalnız gözle / kayıt yok), **helal sertifikaları**.
- Senaryolar: "glutensiz" mısır cipsi buğdaylı çeşninin üretildiği hatta temizlik kaydı olmadan; çikolata fındıklı gofretten sonra yalnız gözle temizlenmiş hatta; peynirin helal belgesi süresi dolmuş; çikolata belgesi yalnız tesisi kapsıyor; acı biberli cipste belge yok; Pofira'da alerjen beyanı eksik.
- **A4 QR sayfası** (`demo_qr/raf-qr-a4.pdf`, 4×4, kesim çizgili; 16 kodun hepsi sayfadan geri okundu).

**Analiz ve GraphRAG**
- Kural motoru ve Kanıt Yeterlilik Endeksi; Pi'de QR sonrası analiz ≈0,5 s.
- GraphRAG paketi; **LLM'siz ölçülen kanıta erişim**: yalnız LLM 8/16, klasik RAG 9/16, **GraphRAG 16/16**; aynı hattan bulaşma sorularında **0/4, 0/4, 4/4** (raporun ana bulgusu adayı; sınırlılıklar docs/11'de).

**Testler**: `uv run pytest -q` → 49 geçti, 1 canlı zincir testi atlandı.

## 5. Kioskun Pi'de çalıştırılması

```bash
# bu bilgisayardan Pi'ye kod + veri (Pi: kullanıcı li, aynı yerel ağ, SSH anahtarı kurulu)
rsync -az src tests li@<pi-ip>:foodchain/ && rsync -az data/shelf.json li@<pi-ip>:foodchain/data/
# Pi'de (SSH üzerinden masaüstüne açmak için DISPLAY=:0)
cd foodchain && DISPLAY=:0 PYTHONPATH=src FOODCHAIN_DATASET=data/shelf.json python3 -m foodchain.ui
```

**Masaüstü kısayolu (4 Aralık):** Pi masaüstündeki *FoodChain Kiosk* simgesi `~/foodchain/kiosk.sh` betiğini çalıştırır (önceki örneği kapatır, raf verisiyle tam ekran açar, çıktı `~/foodchain/kiosk.log`; açılış ≈20 sn). Güncel kodu göndermek: `rsync -az --delete src tests li@192.168.0.195:foodchain/ && rsync -az data/shelf.json li@192.168.0.195:foodchain/data/`. Uzaktan kapatmak: `ssh li@192.168.0.195 'pkill -f "[p]ython3 -m foodchain.ui"'`.

Pi'de Qt'nin Wayland eklentisi yok; XWayland (xcb) kullanılır. `FOODCHAIN_UI_ANIM=0` geçişleri kapatır. Ekran görüntüsü: `grim` (Wayland).

## 6. Bilinen sınırlar ve dikkat

- **LLM bağlanmadı**: sağlayıcı (Claude / OpenAI) ve anahtar kullanıcıdan bekleniyor. Profil kartındaki açıklamalar şimdilik kalıp cümle ("Kayıtlardan otomatik değerlendirme" etiketiyle).
- **Pi düşük voltaj sürüyor**: 4 Aralık'ta kullanıcı çözüldüğünü bildirdi, ancak SSH ile ölçümde (çalışma süresi 54 dk) `get_throttled=0x50005` üç kez okundu: şu an düşük voltaj ve kısma var. Resmî 5,1 V / 2,5 A adaptör ve kısa, kalın USB kablosu gerekli; çözüldü sayılması için `0x0` görülmeli. Kullanıcı kararı (4 Aralık): eldeki en iyi adaptörle devam ediliyor; kısma nedeniyle Pi'de süreler biraz uzayabilir, ani kapanmaya karşı kioskun otomatik yeniden başlatılması (adım 5) önem kazanır.
- **7" dokunmatik ekran** henüz takılıp denenmedi (şu an HDMI 1280×720 + fare). Tasarım 800×480 tabanlı.
- Otomatik başlatma (açılışta kiosk) yok.
- Eski Tkinter kiosk (`foodchain/kiosk.py`) depoda duruyor.
- Klasik RAG ve GraphRAG belge araması sözcük eşleşmesine dayanıyor; Türkçe büyük "İ" sorunu açık (docs/10 madde 2).
- Belge sürüm numarası veritabanı geçmişine bağlı (docs/10 madde 1) — blockchain doğrulamasını etkileyebilir; kioskta zincir gösterilmediği için şimdilik acil değil.
- Veri sentetik; sonuçlar gerçek tedarik zincirine genellenemez.

## 7. Sıradaki adımlar (öncelik sırasıyla)

1. **LLM'i bağla** (kullanıcı sağlayıcı seçip anahtarı kendi terminalinde ortam değişkenine yazar):
   `FOODCHAIN_DATASET=data/shelf.json FOODCHAIN_LLM=<anthropic|openai> uv run python -m foodchain.rag.cache build` → `data/answers/foodatlas-shelf-v1.json` → Pi'ye kopyala; kartlar "Yapay zekâ graf kayıtlarından açıkladı" etiketiyle görünür.
2. **A/B/C değerlendirmesini çalıştır**: `uv run python -m foodchain.rag.evaluate` → `data/eval/results-*.json`; sonuç tablosunu docs/11'e ve rapora işle (seviye doğruluğu, kanıt geri çağırma, doğrulayıcıdan geçme, yasak ifade).
3. **Küresel GraphRAG**: topluluk raporları üzerinden raf geneli sorular ("Bu rafta hangi ürünlerde fındık bulaşma ihtimali var?"); kioskta "Raf geneli" ekranı.
4. **7" dokunmatik ekran** denemesi; dokunma hedefleri ve yazı boyutları gerçek ekranda ; Pi güç kaynağı (4 Aralık ölçümü: düşük voltaj sürüyor).
5. **Otomatik başlatma** (`systemd --user` veya labwc autostart) ve çökme sonrası yeniden başlatma.
6. Rafa konacak gerçek ürünlerle QR eşlemesi (gerekirse `shelf.py` ürünlerini rafa göre değiştir, A4'ü yeniden üret).
7. Temizlik: Tkinter kioskunu kaldır; README ve docs/02'yi tek kiosk üzerinden sadeleştir.
8. Rapor taslağı: yöntem (graf, kural motoru, GraphRAG, doğrulayıcı), bulgular (A/B/C), sınırlılıklar, etik (sentetik veri, "güvenli" demeyen tasarım).

## 8. Commit zinciri (bugün)

`0750068` geniş katalog → `d3d6c48` Pi + zbar → `72989c3` PyQt6 kiosk → `332882c`/`7763656` çökme düzeltmeleri ve geçişler → `e0bae22` raf verisi, helal, A4 QR → `4391e20` analiz motoru ve endeks → `21a3385` GraphRAG paketi ve değerlendirme.
