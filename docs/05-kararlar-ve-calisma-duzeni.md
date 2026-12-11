# Kararlar ve çalışma düzeni

Tarih: 30 Kasım 2026. Bu kayıt bundan sonraki geliştirmelerde güncellenecektir.

## Kullanıcının verdiği gereksinimler

| ID | Gereksinim | Durum |
|---|---|---|
| R01 | TÜBİTAK 2204 için prototip | kabul edilmiş amaç; A/B ve dönem netleşecek |
| R02 | İlk hedef market kiosku, sonra mobil | kullanıcı talebi |
| R03 | Kod/göstergeyle gıda geçmişini sunma | kullanıcı talebi |
| R04 | Tarladan fabrikaya, taşıma ve aracılara kadar ayrıntı | kullanıcı talebi |
| R05 | Çölyak, diyabet vb. için uyarı bilgisi | kullanıcı talebi; klinik kapsam ayrıca belirlenir |
| R06 | Blockchain temel özellik | yerel EVM uygulandı; çok kurumlu ağ motoru henüz seçilmedi |
| R07 | Yazılım ve proje mimari belgeleri güncel kalacak | sürekli çalışma kuralı |
| R08 | GitHub sık ve düzenli kullanılacak, yalnız main | sürekli çalışma kuralı; dal/worktree açılmaz |
| R09 | İlk aşamada ayrıntılı veri analizi, yazılım daha sonra | ilk analiz ve çekirdek uygulama tamamlandı; geniş veri aşaması sırada |
| R10 | Ürünler ve geçmişler hayalî/sentetik, çalışan gösterim yeterli | kullanıcı netleştirmesi, 30 Kasım 2026 |
| R11 | TypeScript karmaşıklığı nedeniyle Python/Rust değerlendirilsin | Python seçildi ve uygulandı; Rust geçişi planlanmadı |
| R12 | Mevcut kapsam korunarak GraphRAG entegrasyonu | kullanıcı gereksinimi, 30 Kasım 2026 |
| R13 | Ekip sohbetinin RAG/GraphRAG açıklaması incelensin | kullanıcının yapıştırdığı ilgili metin okundu; bağlantıdaki tüm asistan yanıtlarına erişilemedi |
| R14 | Kiosk yerel Python GUI olacak; tarayıcı ekranı kullanılmayacak | kullanıcı düzeltmesi, 30 Kasım 2026; Tkinter uygulandı |
| R15 | QR veya özel kod sistemi arasında tarama kararı | kullanıcı talebi, 30 Kasım 2026; demo için QR seçildi |

## Teknik karar önerileri

| ID | Öneri | Gerekçe | Durum |
|---|---|---|---|
| D01 | Ana dil TypeScript | kiosk/API/mobilde ortak alan modeli | 30 Kasım: ilk öneri geri çekildi; yerine D08 önerildi |
| D02 | Parti/olay grafı | karışım, bölünme ve geri çağırma | mimari öneri |
| D03 | Tam veri zincir dışında, hash/kanıt zincirde | erişim, hacim ve düzeltme gereksinimleri | mimari öneri |
| D04 | Besu QBFT, dört demo doğrulayıcı | gerçek izinli ağla ölçülebilir prototip | kullanıcı değerlendirmesine sunulan öneri |
| D05 | Sağlık filtresi yalnız oturumda | ortak cihazda gereksiz sağlık verisi toplamamak | mimari öneri |
| D06 | Bir ana ürün ve küçük ikinci senaryo | tamamlanabilir prototip kapsamı | başlangıç kapsamıydı; çok ürünlü geniş sentetik katalog talebiyle aşıldı |
| D07 | Deterministik açıklanabilir kurallar | neden/kaynak gösterimi ve tekrar üretilebilirlik | mimari öneri |
| D08 | Python + FastAPI + HTML/CSS/az JavaScript | ilk sentetik demo yaklaşımı | yerel GUI isteğiyle D13 tarafından değiştirildi |
| D09 | Tek makine demosunda SQLite ve yerel örnek belgeler | dış hizmet ve kurulum yükünü azaltmak | 30 Kasım asistan önerisi; blockchain ayrı bileşen kalır |
| D10 | FoodGraph: kaynaklı gıda bilgi grafı | ürün/parti/olay/hat/alerjen/belge ilişkileri | asistan bileşen adı önerisi; dış FoodGraph aracı henüz tanımlanmadı |
| D11 | Graf + belge erişimi + LLM açıklaması | çok adımlı ve kanıtlı soru-cevap | GraphRAG gereksinimi kabul; yöntem/model henüz seçilmedi |
| D12 | Uyarı ve bütünlük sonuçları LLM dışında hesaplanır | kaynak, kural ve blockchain sorumluluklarını korumak | mimari öneri |
| D13 | Yerel Tkinter kiosk | Raspberry Pi ve dokunmatik ekranla Python uygulaması | uygulandı; eski HTML/CSS/JS kiosk kaldırıldı. 3 Aralık: arayüz D22 ile PyQt6'ya geçti, yerel uygulama kararı sürüyor |
| D14 | Webcam + QR, içerikte sentetik parti kimliği | kamera ile okunabilir ve parti çözümlemesine doğrudan bağlanır | uygulandı; gerçek Pi/webcam denemesi bekliyor |
| D15 | Risk vakası ayrı kayıttır; etki alanı lot grafından deterministik hesaplanır | kaynağı ve etkilenen partileri denetlenebilir tutar | `DEMO-RISK-UN-01` ve salt okunur API uygulandı; gerçek vaka yönetimi değil |
| D16 | Geniş katalog elle yazılmış JSON değil, sabit seed'li Python üreticisidir; referans cevaplar üretim günlüğünden gelir | tekrar üretilebilirlik ve döngüsel doğrulamadan kaçınma | 30 Kasım uygulandı (`catalog_gen.py`) |
| D17 | Küçük fixture varsayılan kalır; geniş veri `FOODCHAIN_DATASET` ile seçilir ve kendi SQLite dosyasını kullanır | testlerin kararlılığı; append-only belge geçmişinin veri setleri arasında karışmaması | 30 Kasım uygulandı |
| D18 | Ürün kimliği lot metninden türetilmez; `finished_lot.product_id` otoritedir | çok aileli kimlik biçimi ve geriye uyumlu QR | 30 Kasım uygulandı |
| D19 | Çalışma TÜBİTAK 2204-A (lise) projesidir | kullanıcı 3 Aralık'ta netleştirdi | kayıt |
| D20 | Sunum prototipinde fiziksel market rafına markası kapatılmış gerçek gıdalar konur; her pakete sentetik ürün/parti kaydına bağlı QR etiketi yapıştırılır. Üretim geçmişi, belgeler ve analizler sentetik kalır | gerçek görünümlü sergi, gerçek firma verisi veya iddiası olmadan | 3 Aralık kararı; ürün eşlemesi henüz yapılmadı |
| D21 | QR çözücü: `pyzbar` (zbar) varsa o, yoksa OpenCV; çözme ayrı iş parçacığında | Pi 3B'de OpenCV ekrandan gösterilen QR'ı ≈480 ms/karede çözemedi, zbar aynı kareyi ≈100 ms'de çözdü; ana döngüde çözme önizlemeyi donduruyordu | 3 Aralık uygulandı ve Pi'de denendi |
| D22 | Kiosk arayüzü PyQt6 (Qt Widgets + QPainter) ile yeniden yazıldı; ekranlar kaymaz, uzun içerik sayfalanır; ürün özgeçmişi 5 aşamalı dokunulabilir graf (Hammadde → Üretim → Bu paket → Taşıma → Market) olarak önde gösterilir, ham kayıtlar adım adım ayrıntıda gezilir | Tkinter ile okunabilir graf ve kiosk düzeni zordu; 7" dokunmatik ekran (800×480 tasarım tabanı, ölçeklenir); D13'teki tarayıcısız yerel uygulama kararı korunur | 3 Aralık uygulandı (`foodchain.ui`), Pi 3B'de açıldı; Tkinter kiosk geçiş süresince duruyor |
| D23 | LLM cevapları prototipte önceden üretilip önbelleğe alınır: her (parti, soru türü) için kanıt paketi özetiyle saklanır, kiosk ağsız çalışır; canlı çağrı isteğe bağlıdır. Kioskta serbest metin sorusu yoktur, sabit soru düğmeleri vardır | okul ağı TLS'i araya girerek açıyor, sergi ağı belirsiz, Pi 3'te yerel LLM gerçekçi değil; sabit sorular konu dışı cevabı önler | 3 Aralık kararı; uygulanmadı (LLM bağlanana kadar kayıtlardan kalıp cevap gösteriliyor ve öyle etiketleniyor) |
| D24 | Raf gösterimi için 16 ürünlük ayrı veri seti (`data/shelf.json`, `foodchain.shelf`): bisküvi, kraker, gofret, çikolata, cips ve süt ürünleri; ürün türü, içindekiler, besin değeri ve gramaj sıradan market ürünlerinden esinlenir, marka/kuruluş/belge adları tamamen hayalîdir; gerçek markayı çağrıştıran parodi adlar kullanılmaz. Her ürünün kendi helal sertifikası kaydı vardır (belge no, kuruluş, kapsam, geçerlilik, son denetim, kritik kontrol noktaları); durum geçerli / yakında bitiyor / süresi dolmuş / kapsam dışı / yok olarak hesaplanır | veride geri çağırma, süresi dolmuş belge ve bulaşma riski gibi olumsuz kayıtlar var; gerçek markaya benzeyen adla bu kayıtlar o firmaya dair iddia gibi okunur | 3 Aralık uygulandı; A4 QR sayfası `python -m foodchain.qr --sheet`; Pi'de `FOODCHAIN_DATASET=data/shelf.json` |
| D25 | Kioskun merkezi yolculuk değil kanıta dayalı yorumdur: `foodchain.analysis` kural motoru her profil (Çölyak/gluten, süt, fındık/kabuklu, yer fıstığı, yumurta, helal, diyabet, genel bakış) için seviye + kanıt listesi üretir. Seviyeler yalnız İçerir / Bulaşma ihtimali / Doğrulanamadı / Kayıtlarda bulgu yok (helal için Belgeli); "güvenli" seviyesi yoktur. Kurallar: etiket beyanı ve izlenen hammadde, önlem beyanı, aynı hatta 14 gün içinde alerjenli üretim ve aradaki temizliğin doğrulanıp doğrulanmadığı, tedarikçi tesiste alerjenli hammadde, analizle doğrulanmamış "glutensiz" beyanı, eksik alerjen beyanı, helal belge durumu. Dijital Kanıt Yeterlilik Endeksi 25/30/20/15/10 ağırlıklıdır ve güvenlik puanı değildir. LLM ileride yalnız açıklamayı yeniden yazar, seviyeyi ve kanıtları değiştiremez | kullanıcı GraphRAG'in asıl işinin ürün verisini analiz edip bağlam kurmak ve yorumlamak olduğunu netleştirdi; kioskta serbest metin yerine profil düğmeleri | 3 Aralık uygulandı; ürün ekranı, profil kartı, endeks ve yolculuk ekranları |
| D26 | GraphRAG `foodchain.rag` paketi: yanal graf yürüyüşüyle numaralı olgular (aynı hat, temizlik, tedarikçi tesis, sertifika, yokluk olguları), Louvain topluluk raporları, F/C/R atıflı LLM cevabı, kural tabanlı doğrulayıcı, bağlam özetli önbellek ve yalnız LLM / klasik RAG / GraphRAG karşılaştırma düzeneği. Kural motoru seviyeyi belirler; LLM yalnız açıklar | kullanıcı GraphRAG'i raporun en güçlü kısmı olarak istedi; ölçülebilir katkı gerekir | 3 Aralık uygulandı; LLM sağlayıcısı/anahtar bekleniyor. Kanıta erişim: 8/16, 9/16, 16/16 (docs/11) |
| D27 | Kioskta profil kararını GraphRAG (LLM) verir, kural motoru denetler: model kural motoru kararını görmeden seviye + başlık + kaynaklı cümleler + kanıt listesi üretir; seviye kural motoruyla aynı değilse ya da doğrulayıcıdan geçmezse kioskta gösterilmez (kural motoru kartına dönülür). Üretim API'siz, sağlayıcıdan bağımsız toplu iş dosyalarıyla (`foodchain.rag.batch`) bir kez yapılır; bu turda üretici Claude Opus 5.5 (Claude Code alt ajanları). Belgeler sabit iskeletten (kayıt gerçekleri + deterministik ayrıntılar) LLM'e yazdırılır, iskelette olmayan sayı/kod reddedilir; PDF ve kiosk PNG'leri kodla çizilir, her sayfada "SENTETİK ÖRNEK BELGE" altbilgisi. Gösterim tarihi `dataset.reference_date` = 2026-12-03 | kullanıcı GraphRAG'in karar motorunun yerine geçmesini ve gerçekçi belgeler istedi; Gemini ücretsiz katmanı yetmedi, API'siz üretim seçildi (4 Aralık) | 4 Aralık uygulandı: 128/128 karar kural motoruyla aynı seviye; 83 belge; tasarım `docs/superpowers/specs/2026-12-04-graphrag-karar-ve-belge-uretimi-tasarimi.md`. D25'teki "LLM seviyeyi değiştiremez" kuralı D27 ile denetimli üretime dönüştü |
| D28 | Belge ekranı **tek kaydırılabilir ekrandır**: kaynak belge tam A4 sayfa olarak (150 dpi PNG, `data/docs/<id>/pNN.png`) belge okuyucuda gösterilir; sayfa genişliğe sığar, parmakla sürükleyerek kaydırılır, çift dokunuş ve −/+ ile 1–3 kat yakınlaştırılır, çok sayfalı belgede sayfa düğmeleri. Diğer ekranlarda D22 (kaydırma yok) sürer | sayfayı 3 banda bölmek okunurluğu ve belge bütünlüğünü bozuyordu; kullanıcı tam belge ve yakınlaştırma istedi (4 Aralık) | 4 Aralık uygulandı (`ui.screens.PageReader`); iki parmakla yakınlaştırma eklenmedi (Pi dokunmatikte doğrulanmadı) |
| D29 | Tarayıcı LED'i, buzzer ve sesli anlatım butonu ayrı bir **Arduino Nano**'da; Pi ile USB seri (9600, tek karakter komutlar). Buton görme engelliler için ürün özetini `espeak-ng` ile okur | Pi'nin GPIO pinlerini korur, zamanlama Nano'da; ek Python bağımlılığı yok (termios). Ayrıntı `arduino/README.md` | 11 Aralık: Pi 3B'de kiosk + Nano çalıştı (QR → LED/bi-bip); sesli okuma hoparlör bekliyor |
Karar değişirse eski satır silinmez; neden ve yerine geçen karar tarihli eklenir. “Önerildi”, “kullanıcı kabul etti”, “uygulandı”, “doğrulandı” ayrı durumlardır.

## Belgeleri güncel tutma kuralı

- Varlık/alan/ilişki değişirse `01-veri-analizi.md` güncellenir.
- Bileşen, API sınırı, veri akışı veya güven modeli değişirse `02-yazilim-mimarisi.md` güncellenir.
- Amaç, deney, kapsam, ürün veya başarı ölçütü değişirse `03-proje-mimarisi.md` güncellenir.
- Kaynak ve sağlık kuralı değişirse kaynak tarihi ve kapsamı `04-kaynaklar.md` içinde yenilenir.
- FoodGraph şeması, retrieval, LLM veya değerlendirme değişirse `06-foodgraph-ve-graphrag.md` güncellenir.
- Teknik karar ve kullanıcı gereksinimi değişirse bu kayıt güncellenir.
- Her anlamlı teslimde `CHANGELOG.md` içine gerçekte yapılan ve yapılmayan doğrulamalar yazılır.

## GitHub düzeni

Depo: `https://github.com/hakankayaci-smilegames/foodchain`.

1. Başlangıçta dal, çalışma ağacı ve uzak depo farkı okunur; kullanıcı değişiklikleri korunur.
2. Yalnız `main` üzerinde küçük, tek amaçlı değişiklikler yapılır. Her dosya kaydına değil anlamlı tamamlanmış parçaya commit atılır.
3. Committen önce diff ve ilgili kontrol çıktıları incelenir; değişen davranışın belgesi aynı committe yer alır.
4. Commitler düzenli olarak `origin/main`'e gönderilir. Uzakta yeni commit varsa geçmişi ezmeden uzlaştırılır.
5. Force push, geçmişi yeniden yazma ve ilgisiz dosyaları silme bu yetkinin parçası değildir.
6. Sırlar/anahtarlar/özel sağlık veya ticari veriler Git'e alınmaz. Gerçek yerine açıkça işaretli sentetik örnekler kullanılır.
7. Başarısız push, eksik kontrol ve yapılmamış test açıkça raporlanır.

## Şimdiki açık sorular

Ürünler sentetiktir, bisküvi demo ürünüdür. Python ve yerel GUI uygulandı. Açık konular çok kurumlu blockchain motoru, A/B düzeyi, ekip deneyimi, süre, gerçek Raspberry Pi kamera denemesi ve ileride gerçek ürün için GS1 kimlik stratejisidir. Gerçek veri ortağı demo ön koşulu değildir.

## Uygulama kararı — 30 Kasım 2026

Kullanıcı uygulama planının yürütülmesini istedi. Python seçimi ve ilk teslimin kiosk + FoodGraph olması kullanıcı yanıtıyla kesinleşti. OpenAI API ve hazır soru düğmeleri sonraki GraphRAG aşaması için kullanıcı tercihidir. İlk çalışan sürümde SQLite, FastAPI, NetworkX ve basit web arayüzü uygulandı; Besu/GraphRAG seçimleri uygulanmış karar değildir.

## Donanım netleştirmesi — 30 Kasım 2026

Kullanıcının elinde Raspberry Pi, webcam ve dokunmatik ekran vardır. Kullanıcı tarayıcı tabanlı kiosk yaklaşımını reddetti. Yerel Python/Tkinter kiosk ve webcam ile QR okuma uygulandı; özel bir görsel kod biçimi geliştirilmez. QR içinde sentetik parti kimliği bulunur. Demo düğmeleri ve elle giriş, kamera çalışmazsa yedektir. Gerçek Pi donanımıyla performans doğrulaması bekliyor.

## Veri/mimari geliştirmesi — 30 Kasım 2026

Kullanıcı sonraki geliştirmede veri ve teknik mimariye öncelik verdi; görsel tasarım için dış katkıya açık olduğunu belirtti. Uygulanan dilimler: Pydantic risk sözleşmesi/etki hesabı, kanıt metinleri için append-only belge sürümü + SHA-256 manifesti, kanıt kapsamlı graf+leksik retrieval, LLM ve blockchain sağlayıcı portları. Kullanıcı gerçek API/zincir bağlantısı gereken noktaların önceden bildirilmesini istedi. LLM adımında gizli `OPENAI_API_KEY` ve model seçimi gerekir. Zincir adımında Besu/Fabric tercihi, RPC/chain, contract ABI/adresi ve işlem imzalayıcı anahtarı gerekir.

Yerel blockchain için dış kurum bilgisi gerektirmeyen Ganache/EVM geliştirme ağı kuruldu. RPC, chain ID, sözleşme ve yayıncı hesabı yerel kurulumdan elde edildi. Bu kullanıcıya blockchain hesabı edinme yükümlülüğü getirmez; çok kurumlu ağ kararı ileride verilecek.

## Geniş katalog ve devir — 30 Kasım 2026

Kullanıcı üç ürünün yetmediğini, çok sayıda yaratıcı kurgusal marka/ürün ve ilişkili sentetik veri gerektiğini belirtti. Yeni öncelik büyük sentetik katalog, üretim/tedarik grafı ve lot bazlı analiz senaryolarıdır; yalnız üç adı değiştirmek yeterli teslim değildir. Mevcut ve sonraki aşamanın güncel kaydı [09-guncel-durum-ve-sonraki-asama.md](09-guncel-durum-ve-sonraki-asama.md) belgesidir. Asistanın ölçek önerisi 8 marka/60 ürün/en az 300 bitmiş partidir; kullanıcı bu sayıları belirlememiştir. Bu tur belge/devir çalışmasıdır, veri üretimi sonraki uygulama paketidir.

Tasarımda büyük veri hacminin okunaklı sunulması önceliklidir; dış tasarım katkısı kabul edilebilir. Kullanıcının örnek gösterdiği akıllı kütüphane Python dosyası ve paylaştığı FoodGraph mimari görselleri önceki sohbet bağlamıdır. Görsellerdeki hedeflerin tamamı uygulanmış kabul edilmez. Kullanıcı teknik kararları öğrenebilir fakat blockchain erişim bilgilerini önceden bilmesi beklenmez; gerekli yerel kurulumları geliştirici yapar.

## Geniş veri dilimi — 30 Kasım 2026 (devam)

docs/09'daki iş paketinin 1–6. adımları büyük ölçüde, 7. adım kısmen uygulandı (D16–D18). 8 marka/60 ürün/300+ parti asistanın çalışma hedefiydi; üretici bu boyutu varsayılan olarak üretir ve parametreyle değiştirilebilir. Kullanıcı kesin sayı vermemiştir. Değişiklikler kullanıcının isteğiyle doğrudan `main`e işlendi.
