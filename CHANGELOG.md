# Değişiklik günlüğü

## 2026-12-11 — Arduino Nano: tarayıcı LED'i, buzzer, sesli anlatım butonu (D29)

- `arduino/scanner/scanner.ino` (Nano: LED D3, aktif buzzer D9, buton D10) ve `arduino/README.md` (devre, protokol `R`/`S`/`E` → Nano, `BTN` → Pi). Nano bu bilgisayarda yüklendi; LED, buzzer ve buton (`BTN`) gerçek kartta denendi.
- `foodchain.ui.hardware`: Nano seri bağlantısı (pyserial'siz, termios + QSocketNotifier) ve `espeak-ng` ile Türkçe ürün özeti. Kiosk okuma/bekleme ekranında `R`, QR okununca `S`, geçersiz kodda `E` gönderir; butona basınca ürün özeti okunur, ürün yoksa kamera açılır. Nano veya espeak-ng yoksa kiosk eskisi gibi çalışır. pty ile birim testi var. 11 Aralık: Pi 3B'de kiosk + Nano denendi; QR okutunca LED/bi-bip çalıştı, sonradan takılan Nano'ya da bağlanıyor. Sesli okuma hoparlörsüz, **duyularak doğrulanmadı**.

## 2026-12-04 — Belge okuyucu (D28)

- Belgeler artık bantlara bölünmüyor: tam sayfa 150 dpi PNG (95 sayfa), kioskta kaydırma + çift dokunuş / −/+ ile yakınlaştırma. Testler geçiyor; **Pi dokunmatik ekranda denenmedi**.

## 2026-12-04 — Pi kurulum betikleri

- `pi/install.sh` (apt paketleri, masaüstü kısayolu, `~/.config/autostart` ile açılışta başlatma), `pi/kiosk.sh` (kısayol / `--loop` ile çökünce yeniden açma), `pi/stop.sh`. Döngü ve durdurma bu bilgisayarda sahte uygulamayla denendi; **Pi'de denenmedi**.

## 2026-12-04 — GraphRAG kararları, gerçekçi belgeler, yıldız graf (D27)

- `foodchain.rag.batch`: sağlayıcıdan bağımsız toplu iş (export → shard / `--provider` → import); karar, belge ve değerlendirme türleri.
- Kararlar (`decisions-v1`): 128 karar, Claude Opus 5.5 alt ajanları; 128/128 seviye kural motoruyla aynı, 1 karar bir kez yeniden üretildi. Kiosk profil kartı GraphRAG kararını ve kanıtlarını gösteriyor; geçersiz/eskimişse kural kartına dönüyor.
- Belgeler (`docs-v1`): 83 belge iskeleti (`foodchain.docgen.skeleton`, kuruluş başına antet), içerik denetimi (iskelette olmayan sayı/kod reddi), `data/shelf-documents.json`; PDF + kiosk PNG bantları (`python -m foodchain.docgen.pdf` → `data/docs/`, depoda).
- Yıldız graf (`foodchain.ui.star`): referans görseldeki 3×3 düzen, renk göstergesi; "Grafta göster" ile profilin kanıtları yanıyor.
- A/B/C (`eval-v1`): seviye doğruluğu 13/16, 13/16, **15/16**; aynı hat soruları 1/4, 1/4, **4/4** (docs/11).
- Sabit gösterim tarihi (`clock.today()`, `FOODCHAIN_TODAY`); doğrulayıcı düzeltmesi; Gemini sağlayıcısı.
- Doğrulama: `uv run pytest -q` 78 geçti 1 atlandı; `ui.crawl` 16 raf partisinde 0 hata; ekranlar 800×480. **Pi'de denenmedi** (Pi bu ağdan erişilemedi).

## 2026-12-04 — Gemini sağlayıcısı

- `foodchain.rag.providers.GeminiProvider` (`FOODCHAIN_LLM=gemini`, `GEMINI_API_KEY`, varsayılan `gemini-4-hydrogen`; REST generateContent, JSON modu, düşünce parçaları atlanır, anahtar URL'de değil başlıkta).
- Ağ sağlayıcıları ortak `complete(system, user)` yöntemine geçti; değerlendirme (`rag.evaluate`) sağlayıcıya özel HTTP kodu yerine bunu kullanıyor, böylece üç sağlayıcının hepsiyle çalışır.
- `tests/test_providers.py` sahte HTTP ile istek biçimini ve hata yollarını sınar. **Gerçek Gemini API'siyle denenmedi** (anahtar yok). `uv run pytest -q`: 52 geçti, 1 atlandı.

## 2026-12-04 — Pi masaüstü kısayolu

- Pi'de `~/foodchain/kiosk.sh` ve `~/Desktop/FoodChain.desktop`; güncel kod rsync ile gönderildi, kısayol betiği Pi ekranında açıldı (ekran görüntüsüyle doğrulandı) ve SSH'tan `pkill` ile kapatıldı. Simgeye çift tıklama Pi'de elle denenmedi.

## 2026-12-04 — Pi güç durumu

- Kullanıcı düşük voltajın çözüldüğünü bildirdi; SSH ölçümü (`li@192.168.0.195`) bunu doğrulamadı: `get_throttled=0x50005` (anlık düşük voltaj + kısma). docs/09 düzeltildi.

## 2026-12-03 — Gün sonu devir notu

- docs/09 devir notu olarak yeniden yazıldı: proje tanımı, mimari şema ve modül tablosu, karar özeti (D13–D26), tamamlananlar, Pi çalıştırma, bilinen sınırlar, öncelikli sıradaki adımlar.
- README başlığı güncel duruma çekildi; docs/02, D13 ve docs/10 durum notları güncellendi.

## 2026-12-03 — GraphRAG paketi ve değerlendirme düzeneği

- `foodchain.rag.context`: parti + profil için yukarı/aşağı/yanal graf yürüyüşü; numaralı olgular, graf kapsamlı belge parçaları, SHA-256 bağlam özeti.
- `foodchain.rag.communities`: Louvain topluluklar (market hariç) ve kayıtlardan topluluk raporları.
- `foodchain.rag.providers` (offline / OpenAI / Anthropic, anahtar yalnız ortam değişkeninde), `validate` (atıf, sayı, yasak ifade, seviye çelişkisi), `cache` (kiosk ağsız okur; kayıt değişince eski cevap gösterilmez), `evaluate` (A yalnız LLM / B klasik RAG / C GraphRAG).
- `data/eval/questions.json`: 16 alerjen + 4 helal sorusu, altın cevaplar senaryo tasarımından.
- Kanıta erişim ölçümü: 8/16, 9/16, 16/16; aynı hattan bulaşma sorularında 0/4, 0/4, 4/4.
- Kiosk profil kartı, geçerli ve güncel bir LLM cevabı varsa onu "Yapay zekâ graf kayıtlarından açıkladı" etiketiyle gösterir.
- docs/11 GraphRAG mimarisi; D26.

## 2026-12-03 — Analiz motoru, profil cevapları ve Kanıt Yeterlilik Endeksi

- `foodchain.analysis`: alerjen (beyan, izlenen hammadde, önlem beyanı, ortak hat + temizlik doğrulaması, tedarikçi tesis, doğrulanmamış "glutensiz" beyanı, analiz), helal, karbonhidrat ve genel bakış kararları; her karar kanıt listesiyle. "Güvenli" seviyesi yok; "bulgu yok" her zaman "içermediğinin kanıtı değildir" notuyla.
- Dijital Kanıt Yeterlilik Endeksi: hammadde 25, laboratuvar 30, sertifika 20, belge bütünlüğü 15, lojistik 10.
- Raf verisi: hat geçiş temizliği kayıtları, Velnora hatları, senaryo tarihleri (çikolata gofretten sonra, acı biberli cips buğday unlu çeşniyle mısır cipsinden önce).
- Kiosk: yeni ürün ekranı (alerjen bandı, 8 profil kutusu, helal, kanıt halkası), profil kartı (karar + açıklama + kanıt satırları, belgeye ve yola bağlantı), endeks ekranı, ayrı yolculuk ekranı.
- Tarayıcı bileşik düğmeleri (kutu, kanıt satırı) adıyla ayırt ediyor; 16 raf ürününde 0 hata. `tests/test_analysis.py` senaryo beklentilerini üreticinin tasarımından sınıyor.

## 2026-12-03 — Raf veri seti, helal sertifikası ve A4 QR sayfası

- `foodchain.shelf`: fiziksel raf için 16 ürün (13 yeni + 3 başlangıç bisküvisi), her biri tarladan markete izlenen hammadde partileri, tesis ve hat, üretim, sevkiyat ve belgelerle; bazı ürünlerde laboratuvar sonucu. Çıktı deterministik ve `data/shelf.json` olarak depoda.
- Helal sertifikası ürün kaydına bağlı yeni `certificates` kaydı; kiosk durumu bugünün tarihine göre hesaplar ve ayrıntı ekranında gösterir. Belge yoksa "helal değil" denmez, "doğrulanamadı" denir.
- Ürün ekranında "Eser miktarda … içerebilir" önlem beyanı ayrı turuncu rozetle gösteriliyor.
- `python -m foodchain.qr --sheet`: 4×4 A4 QR sayfası (300 dpi PDF + PNG), kesim çizgili; 16 kodun tamamı sayfadan geri okundu.

## 2026-12-03 — Menü çökmeleri ve geçişler

- Bazı menülerde (soru düğmeleri, kaynak belge) kiosk kapanıyordu: Qt'nin `clicked(bool)` sinyali düğme lambda'larının varsayılan argümanını `False` ile eziyordu; PyQt6 yakalanmamış istisnada süreci sonlandırır. Düzeltme tek yerde (`widgets.button`).
- `python -m foodchain.ui.crawl`: her ekrandaki her düğmeye ve graf kutusuna dokunup hataları toplar; demo ve geniş katalog uç senaryolarında (eksik belge, çelişen analiz, kökensiz girdi, +N kutusu) 0 hata, Pi'de de 0 hata. `tests/test_ui.py` bunu demo verisiyle çalıştırır.
- Ekran geçişleri: önceki ekranın görüntüsü kayarak çıkar (derine gidince sola, geri gelince sağa, 220 ms); `FOODCHAIN_UI_ANIM=0` ile kapatılır.

## 2026-12-03 — PyQt6 dokunmatik arayüz (`foodchain.ui`)

- Bekleme → okutma → ürün → adım / belge / soru / etiket-laboratuvar ekranları; 800×480 taban, ekrana göre ölçeklenir; hiçbir ekran kaymaz, uzun metin sayfalanır; 60 sn hareketsizlikte başa döner.
- Ürün özgeçmişi 5 aşamalı dokunulabilir graf olarak çiziliyor; tarla ve tedarikçi tesisi hammaddeye, fabrika ve hat üretim adımına katlanıyor; sığmayan kutular "+N daha" listesine gidiyor.
- Soru ekranı GraphRAG yolunu grafta vurguluyor; cevap LLM bağlanana kadar kayıtlardan kalıp cümleyle üretiliyor ve öyle etiketleniyor.
- Kamera ayrı iş parçacığında; QR çözme `QRWorker` ile.
- Pasaporta graf kenarları eklendi; demo verisinde tesis rolleri (`facility_role`) tanımlandı.
- `--shots` ile tüm ekranlar ekransız PNG olarak çizilebiliyor; `tests/test_ui.py` her ekranın 800×480'e sığdığını sınıyor.

## 2026-12-03 — Raspberry Pi 3B üzerinde ilk kiosk denemesi

- QR çözme `QRWorker` ile ayrı iş parçacığına alındı; arayüz yalnız en son kareyi teslim eder.
- `pyzbar` kuruluysa zbar çözücü kullanılır (Pi'de ≈100 ms, OpenCV ≈480 ms ve ekran QR'ında başarısız); yoksa OpenCV yedektir.
- labwc/XWayland'de tam ekran, pencere açıldıktan sonra yeniden isteniyor.
- README'ye apt tabanlı Pi kurulumu, docs/09'a Pi ölçümleri, docs/05'e D21 eklendi.

## 2026-11-30 — Manifest bütünlük kontrolü ve sağlayıcı sınırları

- Retrieval öncesi belge gövdesi SHA-256/byte uzunluğu ile, her parçanın kimliği ve içeriği de kaynak metinden tekrar hesaplanarak denetleniyor; uyuşmayan parçalar dışarıda bırakılıyor.
- Belge manifesti schema sürümü ve oluşturulma zamanıyla listeleniyor; sürüm ve parça tabloları SQLite trigger'larıyla güncelleme/silmeye kapatıldı.
- OpenAI cevap sağlayıcısı ve blockchain ankrajı için minimum asenkron protokoller ve yapısal istek/yanıt sözleşmeleri tanımlandı; dış çağrı veya zincir yazımı eklenmedi.
- Gerekli kullanıcı girdileri dokümante edildi: OpenAI proje anahtarı/model adı; blockchain motoru, RPC/chain, sözleşme ABI/adresi ve imzalayıcı kurum anahtarı.

## 2026-11-30 — Belge manifesti ve GraphRAG retrieval temeli

- Sentetik kanıt metinleri hash içerik adresli, append-only belge sürümleri ve deterministik parçalara ayrıldı.
- `/api/documents`, `/api/documents/{id}/manifest` ve `/api/documents/{id}/verify` eklendi; hash eşleşmesi zincir ankrajından ayrı raporlanıyor.
- `POST /api/retrieve` lot/soru türüne göre NetworkX yollarını seçip yalnız bu yolların kanıt belgelerindeki leksik parçaları getiriyor; serbest sorgu yürütmüyor ve LLM cevabı üretmiyor.
- LLM cevap ve blockchain ankrajı için sağlayıcı protokolü/veri sözleşmesi eklendi. Gerçek OpenAI anahtarı/modeli ve gerçek zincir ağı/anahtarı olmadan bu sağlayıcılar çağrılmıyor.
- PDF/görsel yükleme, OCR, vektör araması, OpenAI adaptörü ve Besu/Fabric istemcisi sonraki entegrasyonlardır.

## 2026-11-30 — RiskCase ve deterministik etki yayılımı

- `RiskCaseRecord`, `RiskImpactPath` ve `RiskImpactResponse` alan sözleşmeleri eklendi.
- Açıkça sentetik `DEMO-RISK-UN-01` vakası eklendi; hammadde lotundan etkilenen bitmiş lotlara ve market teslimlerine tam graf erişimi hesaplanıyor.
- `/api/risk-cases` ve `/api/risk-cases/{case_id}/impact` salt okunur uçları eklendi; kanıt referansları doğrulanıyor.
- Graf snapshot SHA-256'sı hesaplanıyor; bu zincir ankrajı olarak sunulmuyor.
- SQLite/JSON seed hâlâ başlangıçta sıfırlanıyor; kalıcı risk olayı yazma, dosya manifesti ve blockchain sonraki adımlardır.

## 2026-11-30 — FoodGraph teknik diyagram analizi

- Kullanıcının beş teknik görselini mevcut kodla karşılaştırdım; görseldeki iddia/etiketleri talimat veya uygulanmış yetenek olarak almadım.
- Hammadde risk vakası ve deterministik etkilenen parti yayılımı, zincir dışı dosya + SHA-256 manifest/ankraj sınırı, belge OCR inceleme hattı ve kanıt yeterlilik puanının gerektirdiği ölçümler belgelendi.
- Mevcut grafın risk/recall ve GraphRAG retrieval içermediği açıklandı; kod değişikliği yapılmadı.

## 2026-11-30 — Kiosk görsel referansı ve bilgi katmanları

- Kullanıcının akıllı kütüphane Python örneği tasarım referansı olarak incelendi; uygulama talimatları ve kütüphane donanım mantığı FoodChain'e taşınmadı.
- Kiosk açılışında koyu lacivert yüzey, merkezî tarama görevi ve büyük mavi dokunmatik kontroller kullanıldı.
- Ürün verisi üç sekmeye ayrıldı: özet, üretim/taşıma geçmişi ve kaynak kayıtları. Geçmiş teknik kimlikleri yerine açıklayıcı adım metinleri kullanır.
- FoodGraph ve veri sözleşmeleri korunmuştur. PySide6 kurulumu büyük ek paket indirmesinde DNS hatası verdiğinden mevcut yerel Tkinter GUI kullanıldı.

## 2026-11-30 — Yerel Python kiosk ve QR

- Tarayıcıdaki kiosk sayfası ve statik web dosyaları kaldırıldı; Tkinter ile tam ekran yerel uygulama eklendi.
- OpenCV webcam QR okuma, geçerli sentetik parti kimliğini çözme ve kameranın olmadığı durumda demo/elle giriş eklendi.
- Altı sentetik parti için QR PNG üretim komutu eklendi. QR içindeki veri URL veya GS1 kodu değil parti kimliğidir.
- Web kökü kaldırıldı; FastAPI gelecekteki mobil istemci için salt API olarak korundu.
- Yerel veri ve QR testleri ile pencere akışı doğrulandı; gerçek Raspberry Pi/webcam donanımı bu ortamda test edilmedi.

## 2026-11-30 — FoodGraph ve GraphRAG analizi

- Kullanıcının GraphRAG entegrasyonu gereksinimi kaydedildi; önceki sentetik demo, kiosk, Python önerisi ve blockchain kapsamı korundu.
- Paylaşımın erişilebilen kısmı ve sonradan verilen RAG/GraphRAG metni incelendi; tüm sohbetin okunduğu iddia edilmedi.
- FoodGraph şeması, kaynaklı retrieval, model/kural sınırı, indeks güncelliği, mahremiyet ve karşılaştırmalı deney önerileri belgelendi.
- Uygulama kodu, çalışan GraphRAG veya model/servis kurulumu yapılmadı.

## 2026-11-30 — Sentetik demo kapsamı ve dil değerlendirmesi

- Kullanıcının hayalî ürün/geçmiş ve çalışan gösterim kapsamı belgelere işlendi.
- Bisküvinin olumlu karşılandığı, kesin varyantların henüz seçilmediği kaydedildi.
- TypeScript yerine Python/FastAPI ve sade web arayüzü güncel öneri oldu; Rust karşılaştırıldı. Kullanıcının kesin dil seçimi olmadığı korundu.
- SQLite/yerel örnek belge önerisiyle kurulum sadeleştirildi; gerçek blockchain gereksinimi korundu.
- Uygulama kodu ve bağımlılık eklenmedi.

## 2026-11-27 — İlk veri analizi

- Gıda geçmişi için ayrıntılı veri alanları, erişim sınıfları, kaynak/kanıt/eksiklik modeli hazırlandı.
- TypeScript ana dil tercihi, kiosk/API/izinli blockchain mimarisi önerisi yazıldı.
- Proje kapsamı, deneyler, başarı ölçütleri ve main üzerinde GitHub çalışma düzeni belgelendi.
- Birincil kaynaklar araştırıldı; erişilemeyen rehber PDF'si ve henüz doğrulanmayan iddialar kaydedildi.
- Uygulama kodu, bağımlılık veya çalışan ağ oluşturulmadı. Çalıştırılabilir ürün testi bu aşamada uygulanamaz.

## 2026-11-30 — İlk çalışan kiosk ve FoodGraph çekirdeği

- Python/FastAPI, SQLite ve NetworkX ile üç sentetik bisküvi ve altı nihai parti için kod çözme ve izleme API'si eklendi.
- Türkçe kiosk ekranı, içerik uyarıları, parti geçmişi, taşıma ve örnek kaynak erişimi eklendi.
- GraphRAG/OpenAI ve blockchain sonraki aşama olarak belgelendi; arayüzde henüz entegre edilmedi durumu görünür.
- API ve graf davranışı pytest ile doğrulandı. Gerçek okuyucu donanımı, mobil cihaz ve blockchain ağı test edilmedi.

## 2026-11-30 — Kiosk giriş ekranı düzeltmesi

- Tanıtım tarzı giriş kaldırıldı; kiosk doğrudan okutma görevini gösteriyor.
- Webcam, Raspberry Pi ve dokunmatik ekran envanteri belgelendi; tarama yöntemi açık karar olarak tutuldu.
- Geçici örnek ürün ve elle giriş demo için bırakıldı.

## 2026-11-30 — Yerel EVM blockchain entegrasyonu

- Solidity EvidenceRegistry, yerel Ganache kurulum/derleme komutları ve kilitli npm bağımlılıkları eklendi.
- Python LocalEVMProvider, deploy/anchor/verify yönetim komutları ve SQLite makbuz kaydı eklendi; kiosk işlem imzalamaz.
- Belge doğrulama API'si canlı zincir durumunu döndürüyor; bağlantı hatası `unavailable` olarak ayrılıyor.
- EV-UN-01 özgün belgesi zincirde doğrulandı; farklı dosya `mismatch` verdi. Yetki ve üzerine yazma kontrolleri için canlı zincir testleri eklendi.
- Tek düğümlü geliştirme ağıdır; çok kurumlu izinli ağ ve kiosk ekran bağlantısı henüz tamamlanmadı.

## 2026-11-30 — Kurgusal markalar ve ürün kataloğu

- Mivora Luniva, Mivora Kavrino ve Tanelio Pofira ticari ürünleri; Velnora üretici, Hasvera/Tanevra/Rotiva/Rafelya kuruluşları eklendi.
- Ürünlerde marka/seri, ambalaj, besin beyanı; altı partide üretim tarihi, TETT, hat ve tesis parti kodu modellendi.
- Genel üretim/sevkiyat metinleri ürüne ve partiye özgü sentetik belgelerle değiştirildi; yeni belge sürümleri otomatik ankrajlanmaz.
- Marka/kuruluş API'leri ve lot detayları eklendi. Eksik alerjen ve kısmi izlenebilirlik durumu açıkça korundu.

## 2026-11-30 — Geniş sentetik veri aşaması ve sohbet devri

- Üç ürünün yeterli olmadığı kullanıcı gereksinimi kaydedildi; başlangıç kataloğu ile hedef veri seti ayrıldı.
- Güncel durum, teknik eksikler, kimlik/QR ölçek riskleri ve sonraki veri/analiz üretim paketi docs/09 belgesinde toplandı.
- 8 marka/60 ürün/300 parti asistan çalışma önerisi olarak işaretlendi; henüz üretilmiş veri veya kullanıcı tarafından belirlenmiş sayılar değildir.
- Veri analizi, proje kapsamı, karar kaydı, katalog ve README güncellendi. Sohbet devri OS geçici dizinindeki foodchain-handoff-2026-11-30.md dosyasına yazıldı.
- Yalnız dokümantasyon değişti; testler yeniden çalıştırılmadı. Diff boşluk ve yerel belge bağlantı kontrolü yapıldı.

## 2026-11-30 — Geniş sentetik katalog üreticisi ve kimlik ayrıştırması

- `catalog_gen.py`: sabit seed'li deterministik üretici (8 yeni marka, 7 aile, 60 ürün, 300 yeni parti; başlangıç fixture'ı aynen korunur). Manifestte generator/schema sürümü, parametreler, sayımlar ve içerik SHA-256'sı var. `validate()` referans, DAG, tarih, miktar ve analiz tutarlılığını denetler.
- Hammadde kaynağı → hammadde partisi → hat → üretim → bitmiş parti → bölünmüş sevkiyat → market ilişkileri; çoklu tedarikçi ve ortak hammadde. Analiz kayıtları (`quantified`/`not_detected`/`not_measured`, rapor yok, çelişen rapor); yasal eşik üretilmez.
- Referans senaryolar (ortak/tek lot risk, eksik köken, eksik kanıt, eksik alerjen beyanı, çelişen analiz, rapor yok); beklenen etki kümeleri üretim günlüğünden gelir.
- Ürün kimliği `product_id` alanından çözülüyor; QR biçimi genişletildi, eski `FC-BIS-*` kartları çalışıyor. `FOODCHAIN_DATASET` ile veri seti seçimi ve veri setine özgü SQLite.
- Retrieval: ata altgrafıyla sınırlı yol araması, yinelenen yol ayıklama, görünür kesilme, kökeni belgelenmemiş girdi notu, hat bazlı paylaşım sorgusu; tedarikçi tesisi "aynı fabrika" sayılmıyor.
- Kiosk: tek eksik kanıt belgesi partiyi "bulunamadı" yapmıyor, eksik olarak gösteriliyor; kısayollar en fazla 3; porsiyon metni ürünün `serving_g` değerini kullanıyor; yeni alerjen metinleri. Ürün API'sindeki eski "henüz entegre edilmedi" durum metinleri düzeltildi.
- `GET /api/lots/{id}/analyses`, `benchmark.py`; seed tek işlemde `executemany`, graf seed başına bir kez kurulup donduruluyor.
- Doğrulama: `uv run pytest -q` → 26 geçti, 1 canlı zincir testi atlandı. Geniş katalog benchmark'ı masaüstünde çalıştırıldı (sonuçlar docs/09). Gerçek kiosk penceresi, Raspberry Pi ve canlı zincir testi bu turda çalıştırılmadı. Değişiklikler `main`e işlendi.
