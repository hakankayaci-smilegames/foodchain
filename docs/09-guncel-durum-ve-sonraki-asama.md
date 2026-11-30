# Güncel durum ve sonraki geliştirme aşaması

Güncelleme: 30 Kasım 2026. Bu belge güncel uygulama durumunun ve bir sonraki iş paketinin başlangıç noktasıdır. Önceki belgelerdeki tarihli öneriler uygulanmış özellik sayılmaz.

## Sohbetten gelen son yönlendirme

Kullanıcı üç ürünün yeterli olmadığını ve çok sayıda sentetik ürün/veri gerektiğini açıkça belirtti. Marka ve ürün adları yaratıcı, ticari katalog hissi veren kurgusal adlar olacak; ürünler yalnız “sütlü bisküvi” gibi genel adlarla sunulmayacak. Mevcut üç ürün başlangıç örnekleridir. Şimdiki talep durum/sonraki aşama ve sohbet bağlamının devredilmesi, belgelerin güncellenmesi ve main'e commit/push yapılmasıdır; bu belge büyük katalog üretiminin tamamlandığı anlamına gelmez.

## Uygulanan durum

| Bileşen | Mevcut durum | Başvuru |
|---|---|---|
| Ürün kataloğu | 2 marka, 3 ürün, 6 bitmiş parti, 5 kuruluş; ürün/parti metadatası ve kaynak belgeleri | `data/demo.json`, [katalog](08-sentetik-urun-katalogu.md) |
| Yerel kiosk | Python/Tkinter, webcam QR, elle giriş ve demo ürün seçimi | `src/foodchain/kiosk.py`, `kiosk_core.py` |
| Veri/API | SQLite records seed, FastAPI okuma uçları, NetworkX türetilmiş graf | `src/foodchain/app.py` |
| Risk | Sentetik risk vakası, kaynak hammaddeden deterministik etki hesabı | `src/foodchain/risk.py` |
| Belgeler | SHA-256 manifest, append-only metin sürümleri ve deterministik parçalar | `src/foodchain/documents.py` |
| Retrieval | Kapalı soru türü → sınırlı graf yolları → kaynak kapsamlı leksik parça erişimi | `src/foodchain/graphrag.py` |
| Blockchain | Yerel EVM, değiştirilemez belge/sürüm özeti, yayıncı kontrolü, Python adaptörü, yönetim CLI ve API doğrulaması | [yerel zincir](07-yerel-blockchain.md) |
| Dış AI | AnswerProvider sözleşmesi var; OpenAI/embedding/LLM çağrısı yok | `src/foodchain/ports.py` |

Son kod teslimi `29239c2`; öncesi blockchain `f508bad`, belge/retrieval `086d0e0`, risk hesabı `b63715a`. Son katalog tesliminde 15 test geçti, 1 canlı zincir testi atlandı. Önceki blockchain tesliminde canlı kontroller dahil 14 test geçti. Bu dokümantasyon turunda kod davranışı değişmedi ve testler tekrar çalıştırılmadı.

## Tamamlanmamış ve dikkat gerektiren yerler

- Laboratuvar ölçümleri, numune zinciri, yöntem, ölçüm sınırı ve sonuç şeması yok. Mevcut besin değerleri sentetik etiket beyanıdır.
- Graf bazı ana girdileri kapsar; şeker, yağ ve kakao dahil tüm girdilerin tedarik geçmişi tamamlanmış değildir.
- Hat kimliği lot metadata'sında bulunur; ayrı hat düğümleri ve hat bazlı çapraz temas sorgusu uygulanmamıştır.
- Kiosk yeni marka adlarını okur; tüm besin/parti alanlarını, canlı zincir doğrulamasını ve retrieval paketini henüz göstermiyor. Ürün API'sindeki genel blockchain/GraphRAG durum metinleri eski kalmıştır; belgeye özgü doğrulama ucu gerçek durum kaynağıdır.
- Yerel EVM tek düğümlü geliştirme ağıdır. Ganache arşivlenmiş araçtır; çok kurumlu ağ veya üretim dağıtımı sayılmaz. Daha sonraki ağ tercihi yerel adaptörden ayrı karardır.
- PDF/görsel deposu, OCR, embedding ve kaynaklı LLM cevap doğrulaması yok.
- Katalog değişince belge gövdeleri yeni sürüme çıkar. Önceki sürümün ankrajı yeni sürüme aktarılmaz; toplu ankraj henüz yok.
- Kod çözücü, QR regex'i, ürün kimliğinin lot adından türetilmesi ve bazı testler BIS-* biçimine bağımlıdır. Geniş katalogdan önce bunlar incelenmelidir.
- Seed başlangıçta `records` tablosunu yeniler; gerçek yazılabilir kayıt yönetimi yoktur. Belge geçmişi ayrı tablolarda korunur.
- Gerçek Raspberry Pi/webcam/dokunmatik performansı sınanmadı. PySide6 konuşulmuştur, fakat uygulama hâlâ Tkinter'dır; geçiş yapılmış gibi sunulamaz.

## Sonraki aşama: geniş sentetik veri üretim hattı

Öncelik katalog ve analiz verisidir. Kiosk tasarımına veya ücretli AI entegrasyonuna geçmeden, sorguları gerçekten sınayabilecek ilişkili veri üretilecek.

**Asistanın önerdiği başlangıç ölçeği:** 8 kurgusal marka, 60 ürün, ürün başına en az 5 bitmiş parti (toplam en az 300). Bu sayılar kullanıcı tarafından verilmiş kesin sayılar değildir; uygulayıcının çalışma hedefidir. Bisküvi/kraker, gofret, bar, cips/ekstrüde atıştırmalık, kuruyemiş karışımı ve kek gibi en az 6 ürün ailesi düşünülür. Her ailenin uygun alanları ve senaryoları ayrıca tanımlanır.

### Uygulama sırası

1. **Kimlik ve şemayı genişlet.** Marka/ürün/reçete sürümü/parti/kuruluş/tesis/hat/olay/belge/numune/analiz ayrı kayıtlardır. BIS-* varsayımlarını kaldırıp açık `product_id` ilişkisi kullan; mevcut demo QR'larına geriye uyumluluğu koru. Yeni ailelerde QR taşıyıcısını değiştirme, kimlik biçimini genişlet.
2. **Tekrar üretilebilir üretici yaz.** Sabit seed ve yapılandırılabilir boyutlarla katalog/graf/belge üret; aynı ayar aynı içerik kimliklerini ve içerikleri üretmeli. Rastgele elle yazılmış büyük JSON yerine küçük okunabilir kurgu tanımları ve üretim komutu kullan. Katalog manifestinde generator/schema sürümü, seed ve sayımlar bulunsun. Çalışma anındaki timestamp deterministik içerik hash'ine karışmasın.
3. **İlişkileri tamamla.** Reçete girdisi → hammadde partisi → dönüşüm → ürün partisi → sevkiyat → teslimat bağlantıları; çoklu tedarikçi, ortak hammadde ve bölünmüş sevkiyat senaryoları üret. Her iddiayı ilgili belgeye bağla. Bilerek eksik kayıtlar hata senaryosu olarak etiketlensin.
4. **Sentetik analiz modelini ekle.** Numune/parti, laboratuvar, rapor, parametre, yöntem, değer, birim, ölçüm sınırı, tarih ve sentetik/provenans alanlarını ayır. Tespit edilmedi, ölçülmedi, rapor yok, uyuşmazlık ve sayısal sonuç farklı durumlar olsun. Eşik/sınır varsa demo senaryo eşiği veya doğrulanmış kaynak sürümü olarak açıkça tanımla; uydurma yasal sınır veya klinik uygunluk üretme.
5. **Referans senaryo seti üret.** Kaynaktan etkilenen partiler, ortak tesis/hat, eksik alerjen beyanı, eksik analiz, çelişen belge, değişmiş belge ve eski/yeni sürüm için beklenen lot/kanıt sonuçları tanımla. Yanlış ilişkili ürünleri negatif örnek olarak ekle. Risk yayılımının referansı LLM'den bağımsız olsun.
6. **Entegrasyonu ölçekle.** Seed/repository işlemlerini birim işlem içinde tut, belge parçalarını güncelle, lot kapsamlı retrieval'ı geniş veri üzerinde ölç. MAX_PATHS=24 / MAX_PATH_DEPTH=8 sınırlarında kesilmeyi görünür yap; sessiz eksiksizlik iddiasından kaçın. Küçük test fixture'ı ve büyük gösterim verisi ayrı seçilebilmeli; mevcut 3 ürün bekleyen testleri büyük katalog sayısına körlemesine değiştirme.
7. **Kioska bağla.** Yüzlerce ürün için tarama/arama akışını koru; katalogdaki her ürüne büyük düğme ekleme. Ürün özeti → parti geçmişi → analiz/kanıt ayrıntısı katmanlarını kullan. Veri eksikliği ve belge bazlı zincir durumu açık gösterilsin; işlemler UI'ı bekletmesin.

### Kabul ölçütleri

- Üretilen kimlikler benzersiz; bütün zorunlu referanslar çözülüyor; graf yönü ve miktar/tarih/birim tutarlılığı doğrulanıyor.
- En az 60 ürün/300 bitmiş parti çalışma hedefi sayım raporuyla gösteriliyor; her ürünün marka, üretici, açık tanım ve sentetik etiketi var.
- En az iki ürün ailesini etkileyen ortak hammadde vakası ve yalnız bir lotu etkileyen vaka var; beklenen etki kümesi hesapla eşleşiyor.
- Analiz sonuçları lota ve rapor sürümüne bağlanıyor; bilgi yokluğu “uygun/güvenli” olarak yorumlanmıyor.
- Sabit seed ile tekrar üretim deterministik; küçük fixture ile mevcut akış ve geriye uyumlu QR çalışıyor.
- Yanlış lot veya eski belge sürümü retrieval paketine karışmıyor. Kaynak yetersizliğinde açık sonuç dönüyor.
- Büyük veri için süre/bellek ölçümleri kaydediliyor; Raspberry Pi ölçümü yapılmadıysa masaüstü sonucu Pi sonucu gibi sunulmuyor.

## Sonraki entegrasyon sınırları

Veri ve kiosk entegrasyonundan sonra OpenAI adaptörü: API anahtarı depo dışı ortam değişkeni, model seçimi ve maliyet sınırı kullanıcıyla netleştirilecek. Kullanıcı blockchain bilmiyor; dışarıdan servis satın alması veya RPC/ABI hazırlaması beklenmeyecek. Yerel geliştirme ağı ücretsiz ve kendi bilgisayarında kuruluyor. Çok kurumlu ağ istenirse ayrı tasarlanacak. Kişisel sağlık filtreleri dış AI'ye gönderilmeyecek; uygunluk kuralları ve zincir doğrulaması deterministik katmanda kalacak.
