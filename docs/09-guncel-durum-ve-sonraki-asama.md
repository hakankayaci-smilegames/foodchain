# Güncel durum ve devir notu

Güncelleme: **4 Aralık 2026** (önce §0'ı okuyun; §1–8 3 Aralık devridir ve hâlâ geçerlidir). Bu belge yarın çalışmaya buradan devam edilsin diye yazıldı: proje ne, ne yapıldı, hangi kararlar alındı, mimari nasıl, sırada ne var. Ayrıntılı kararlar [05](05-kararlar-ve-calisma-duzeni.md), GraphRAG [11](11-graphrag-mimarisi.md), değişiklikler [CHANGELOG](../CHANGELOG.md) içindedir. Eski (30 Kasım) durum notunun tamamı git geçmişindedir (`5f34fa1`).

## 0. 4 Aralık gün sonu devri (en güncel — önce bunu okuyun)

§1–8 3 Aralık devridir; mimari ve eski kararlar için hâlâ geçerlidir. Bugünkü değişiklikler aşağıda.

### Bugün yapılanlar
| Konu | Durum | Nerede |
|---|---|---|
| **GraphRAG karar verir, kural motoru denetler (D27)** | 128 karar (16 parti × 8 profil), API'siz Claude Opus 5.5 alt ajanlarıyla bir kez üretildi; 128/128 kural motoruyla aynı seviye | `foodchain.rag.batch`, `data/answers/`, `data/batch/decisions-v1*/` |
| **Gerçekçi belgeler** | 83 belge: sabit iskelet (kayıt gerçekleri + kodla üretilen ayrıntılar) → LLM metni → PDF + 150 dpi sayfa PNG; her sayfada "SENTETİK ÖRNEK BELGE" | `foodchain.docgen`, `data/shelf-documents.json`, `data/docs/` (depoda) |
| **Belge okuyucu (D28)** | Tam A4 sayfa, sürükleyerek kaydırma, çift dokunuş / −/+ ile 1–3× yakınlaştırma; tek kayan ekran | `ui.screens.PageReader` |
| **Yıldız graf → ağ** | Referans görseldeki 3×3 düzen; QR'dan hemen sonra en önemli 1–2 sağlık riski kırmızı düğüm; düğümler birbirine bağlı: mavi = üretim akışı, kırmızı kesik = risk yolu (risk → aynı hattaki ürün → hat / temizlik kaydı); profil kartındaki "Grafta göster" kanıtları yakar | `ui.star` |
| **A/B/C değerlendirmesi** | Seviye doğruluğu: yalnız LLM 13/16, klasik RAG 13/16, **GraphRAG 15/16**; aynı hat soruları 1/4, 1/4, **4/4** | docs/11, `data/eval/results-eval-v1.json` |
| **Sabit gösterim tarihi** | `dataset.reference_date` = 2026-12-03 (`FOODCHAIN_TODAY` ile değişir) | `foodchain.clock` |
| **Pi kurulum betikleri** | `pi/install.sh` (paketler, masaüstü kısayolu, açılışta otomatik başlatma), `pi/kiosk.sh` (çökünce yeniden açar), `pi/stop.sh` | README "Raspberry Pi'ye sıfırdan kurulum" |
| **Sunum tablosu** | Hangi ürün hangi durumu gösterir (tam/eksik kanıt, süresi dolmuş/kapsam dışı/yok belge, glutensiz beyanı) + 3–4 dk akış; yazdırıldı | docs/12 |
| Gemini sağlayıcısı | Yazıldı; ücretsiz katman yetersiz (günde 20 istek, sık 503) | `rag.providers.GeminiProvider` |
| Son inceleme | Bağımsız inceleme; önemli bulgular (başlıkta yasak ifade, bozuk çıktıda çökme, belge biçim/ifade denetimi) ve küçük bulgular kapatıldı | git geçmişi |

Testler: `uv run pytest -q` → 90 geçti, 1 atlandı (`FOODCHAIN_DATASET` ortam değişkeni **ayarlı değilken** çalıştırın). `ui.crawl` 16 raf partisinde 0 hata.

### Pi'de yapılacak (Pi'de henüz denenmedi)
```bash
git config --global credential.helper store          # bir kez; token ~/.git-credentials'a düz metin kaydedilir
cd ~/Desktop && git clone https://github.com/hakankayaci-smilegames/foodchain.git   # depo özel: kullanıcı adı + token
bash foodchain/pi/install.sh                          # sonunda "128 / 128 GraphRAG kararı güncel" görülmeli
```
Güncelleme: `cd ~/Desktop/foodchain && git pull`, sonra masaüstündeki **FoodChain Kiosk**. Kapatma: `~/Desktop/foodchain/pi/stop.sh`. Kayıt: `~/.cache/foodchain-kiosk.log`. Okul ağı GitHub'ı engelleyebilir → hotspot. Pi düşük voltajda (`0x50005`); kullanıcı mevcut adaptörle devam kararı verdi.

Denenecekler: QR → yıldız ağ, kırmızı risk yolları, profil kartı → "Grafta göster", belge okuyucuda sürükleme ve çift dokunuş (7" dokunmatik), otomatik başlatma ve `stop.sh`. "128/128" çıkmazsa `data/shelf-documents.json` eksik ya da veritabanı eski demektir.

### Bilinen sınırlar
- GraphRAG Q03'te aşırı temkinli (doğrulanmış temizliğe rağmen "bulaşma ihtimali"); doğrulayıcı çekimli Türkçe kaynak sözcüklerini ("kaydı") tanımıyor (docs/11).
- Kanıt satırlarında belge parçası başlıkları ham kod içerebiliyor ("LRV-HAT-2 … · 2026-11-06").
- "Doğrulanmış temizlik" senaryosu hiçbir üründe kioskta görünmüyor (docs/12'de not).
- Varsayılan yıldız görünümde risk kaynakları öne alındığı için market ve bazı hammaddeler "+N" içinde.
- Veri, belge veya ürün değişirse kararların özeti eskir → `python -m foodchain.rag.batch export/shard/import` ile yalnız eksik işler yeniden üretilir; belgeler değişirse önce belgeler, sonra kararlar, sonra `python -m foodchain.docgen.pdf`.
- İki parmakla yakınlaştırma yok (Pi dokunmatikte doğrulanmadığı için).

### Sıradaki adımlar (öncelik)
1. Pi'ye kurulum ve 7" ekranda deneme (yukarıdaki liste).
2. Rafa konacak gerçek ürünlerle QR eşlemesi; değişen ürünler için belge + karar yeniden üretimi.
3. Rapor taslağı: yöntem (graf, GraphRAG, toplu üretim, kural motoru denetimi), bulgular (docs/11 tablosu), sınırlılıklar, etik (sentetik veri, "güvenli" demeyen tasarım).
4. Küresel GraphRAG ("Raf geneli" ekranı).
5. Temizlik: eski Tkinter kioskunu (`foodchain/kiosk.py`) kaldırma; docs/02'yi sadeleştirme.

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
