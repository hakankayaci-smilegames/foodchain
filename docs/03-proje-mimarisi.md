# Proje mimarisi ve araştırma tasarımı

Tarih: 30 Kasım 2026 — sürüm 0.3 — araştırma önerisi.

## Amaç ve araştırma problemi

Tüketici ambalajlı bir gıdanın hangi partilerden üretildiğini, hangi kuruluşlardan geçtiğini, içerik bakımından hangi uyarıları taşıdığını ve gördüğü kaydın bütünlüğünü kiosk üzerinden anlayabilmelidir. Üretici/denetçi de kaynak ve etkilenen partileri bulabilmelidir.

Araştırma sorusu önerisi: **Parti bazlı olay grafı, açıklanabilir içerik uyarıları ve izinli blockchain kanıtları birlikte kullanıldığında, ürün geçmişini bulma ve kayıtlardaki değişiklikleri fark etme başarısı nasıl değişir?**

“Blockchain kullanıyoruz” tek başına bilimsel katkı veya özgünlük kanıtı değildir. Literatür/önceki proje taraması ayrıca yapılmalı; olası katkı iddiası çoktan çoğa parti geçmişi, kaynak/kanıt ayrımı, bilinmeyen veri gösterimi ve kiosk üzerinden açıklanabilir uyarıların birlikte değerlendirilmesidir. Dünyada ilk olduğu iddia edilmez.

## Kapsam

Kullanıcının netleştirdiği kapsam: ürünler ve üretim geçmişleri hayalî/sentetik olacak; başarı hedefi çalışan bir gösterim. Gerçek üretici, tarla, sensör veya laboratuvar entegrasyonu ön koşul değil. Bisküvi başlangıç örneğidir; üç hayalî varyant uygulandı ancak kullanıcı bu sayıyı yetersiz buldu. Sonraki paket birden çok ürün ailesi ve geniş ilişkili sentetik veri setidir. İlk hedef Raspberry Pi ve dokunmatik ekranda yerel Python GUI'dir.

İlk prototip önerisi: bir ana ürün ailesi, sentetik ama tutarlı parti grafı, sınırlı yetkili kurum rolleri, ürün/lot QR okuma, içerik ve besin bilgisi, gerekçeli alerjen/gluten uyarısı, geri çağırma sorgusu, gerçek izinli ağda özet kaydı ve kurcalama deneyi. Soğuk zincir için küçük ikinci senaryo eklenebilir.

İlk sürüm bütün Türkiye tedarik zincirini, bütün hastalıkları, klinik uygunluk kararlarını veya her üretici ERP entegrasyonunu kapsamaz. Sistem açıkça sentetik veri prototipi olarak raporlanır. Hayalî veriyle fiziksel ürün geçmişinin doğruluğu ölçülmez; yazılım akışı, sorgu doğruluğu ve kayıt bütünlüğü gösterilir.

GraphRAG entegrasyonu yeni kullanıcı gereksinimidir. Ek araştırma sorusu: aynı model ve veriyle, graf + belge erişimi yalnız belge RAG yaklaşımına göre çok adımlı kaynak sorgularında doğruluk ve kanıt desteğini nasıl değiştirir? [FoodGraph analizi](06-foodgraph-ve-graphrag.md) seçenekleri ve deneyleri tanımlar.

## Çalışma paketleri

| Paket | Çıktı | Tamamlanma ölçütü |
|---|---|---|
| WP1 Gereksinim ve kaynak | örnek bisküvi varyantları, hayalî kurumlar, literatür ve kaynak matrisi | sentetik senaryo ve araştırma kapsamı belli |
| WP2 Veri modeli | alan sözlüğü, parti/olay ilişkileri, sentetik senaryo seti | girdiden çıktıya ve geriye sorgu tutarlı |
| WP3 Çekirdek prototip | yetkili veri girişi, okuma API'si, kayıt sürümleri | temel senaryolar uçtan uca çalışıyor |
| WP4 Blockchain | izinli ağ, kayıt adaptörü, kanıt doğrulama | bekleyen/kesinleşen/değişmiş durumları ayrılıyor |
| WP5 Kiosk ve uyarı | okuma, katmanlı geçmiş, açıklanabilir kurallar | kritik uyarı ve veri eksikleri anlaşılabiliyor |
| WP5b FoodGraph/GraphRAG | graf ilişkileri, belge indeksi, kaynaklı cevap, hata durumları | cevapta doğru lot/sürüm, kanıt yolu ve bilgi eksikliği bulunur |
| WP6 Deneyler | karşılaştırmalar, saldırı/arıza testleri, ölçümler | tekrar üretilebilir ham sonuç ve analiz mevcut |
| WP7 Rapor ve sergi | yöntem, sınırlılıklar, sonuçlar, sunum | iddialar ölçüm ve kaynaklara bağlı |

Takvim henüz verilmez: okul düzeyi, hedef dönem, ekip ve donanım bilinmiyor. 2204-A resmî sayfasında 2026–2027 dönemi çağrısı bulunmaktadır; Kullanıcı 3 Aralık'ta çalışmanın 2204-A olduğunu netleştirdi (D19). Başvuru koşulları ve öğrenci özgün katkısı güncel rehberle ayrıca kontrol edilir. [S11]

## Ölçülebilir hipotezler ve deneyler

| Hipotez / soru | Deney | Ölçüm |
|---|---|---|
| GraphRAG katkısı ölçülebilir | şablonlu graf sorgusu, belge RAG ve graf+belge RAG aynı sorularla kıyaslanır | doğru kaynak yolu, desteklenen iddia, eksikte kaçınma, gecikme/maliyet |
| Parti grafı kaynak/etkilenen ürün bulmayı destekler | elle hazırlanmış referans grafla ileri/geri sorguları karşılaştır | precision, recall, yanlış/eksik bağlantılar |
| Zincire sabitlenmiş özet değişikliği ortaya çıkarır | aynı kaydı sonradan DB'de değiştir; değiştirilmemiş kontrolle kıyasla | tespit edilen değişiklik, yanlış alarm, doğrulama süresi |
| Blockchain'in ek maliyeti ölçülebilir | aynı veri ve donanımda DB günlük ve zincirli kayıt | yazma/okuma p50-p95, kesinleşme süresi, kaynak tüketimi |
| Belirsizlik gösterimi yanlış güveni azaltır | eksik/çelişkili veri senaryoları ve beklenen çıktılar | yanlış güvenli sonucu sayısı, açıklama doğruluğu |
| Kiosk bilgisi bulunabilir | izinler tamamlanırsa kontrollü görev çalışması | görev süresi, doğruluk, kritik uyarıyı fark etme |
| Sistem kısmi arızada doğru durum bildirir | düğüm/bağlantı kapatma, outbox tekrar denemesi | veri kaybı, mükerrer olay, bekleme ve toparlanma süresi |

Önerilen başlangıç veri büyüklüğü: 3–5 ürün sürümü, 20–30 lot, 100–200 olay; birleşme, bölünme, düzeltme, eksik kayıt ve geri çağırma alt kümeleri. Bunlar hedef veri miktarlarıdır; deney sonucu değildir. Daha büyük yük testleri ayrı veri setiyle yürütülür.

Her deneyde veri seti sürümü, tohum, donanım, yazılım sürümü, ağ düğümleri, yük, tekrar sayısı ve hata koşulu kaydedilir. Aynı deney koşulları karşılaştırmalarda korunur. Ortalama yanında dağılım ve başarısız denemeler raporlanır. Örneklem büyüklüğü kesinleşmeden istatistiksel anlamlılık iddiası yapılmaz.

Sağlık kurallarının testi için beklenen sonuçlar geliştirme kodundan bağımsız hazırlanır; kaynak ve mümkünse uzman incelemesiyle sabitlenir. Kendi yazdığımız motorun ürettiğini referans doğru cevap kabul etmek döngüsel doğrulama olur. Bu testler klinik etkinlik veya hasta güvenliği çalışması değildir.

## İnsan katılımcı ve veri edinimi

İlk teknik deneylerde gerçek hasta verisi ve sağlık teşhisi toplanmaz. Kullanılabilirlik araştırması yapılacaksa yaş grubu, okul/kurum izinleri, bilgilendirme/onam ve gereken veli izni güncel yarışma kuralları ve ilgili süreçle belirlenir; veri toplamadan önce tamamlanır. Sentetik kullanıcı profilleriyle işlev denemesi bu araştırmadan ayrı tutulur.

Üreticiden veri alınacaksa hangi alanların gerçek, beyan, gözlem veya belgeyle destekli olduğu kaydedilir. Ticari sırlar ve kişisel veriler rapora/depo geçmişine taşınmaz. Kuruluş izni, laboratuvar raporu ve belge yayımlama izni birbirinin yerine geçmez.

## Riskler ve kapsam yönetimi

| Risk | Etki | Yanıt |
|---|---|---|
| Sentetik verinin gerçek sanılması | fiziksel zincir doğruluğuna ilişkin yanlış iddia | demo ibaresi; kurgu kuruluşlar ve örnek raporlar; teknik ölçüm kapsamını açıkla |
| Kapsamın büyümesi | bitmeyen prototip | P0 alan ve tek ana ürünle başla |
| Blockchain'in yanlış yorumlanması | yanıltıcı güvenlik iddiası | beyan, bütünlük ve fiziksel doğruluğu ayrı göster |
| Tıbbi aşırı iddia | yanlış kullanıcı kararı | açıklanabilir içerik uyarısı, uzman incelemesi, belirsizlik |
| Tek makinede çok düğüm | bağımsızlık iddiası zayıf | demo ve saha dağıtımını ayır |
| QR/lot eksikliği | yanlış parti geçmişi | lot bilinmiyor çıktısı ve doğrulanmış elle giriş |
| Ekip öğrenme yükü | teslim gecikmesi | ortak dil, az servis, küçük sözleşme |

## Başarı tanımı

Koddan doğru ürün/lotu bulmak; kaynak ve etkilenen partileri referans senaryolara göre doğru sorgulamak; uyarıyı kaynağıyla açıklamak; eksik bilgiyi saklamamak; sonradan veri değişimini tespit etmek; yetkili düzeltmeyi geçmişi koruyarak sunmak; ölçüm sonuçlarını tekrar üretilebilir biçimde raporlamak. Başarı “gıdanın güvenli olduğunu blockchain ile kanıtlamak” olarak tanımlanmaz.

## İlk teslim durumu — 30 Kasım 2026

WP2'nin sentetik parti grafı ve WP3/WP5'in okuma/kiosk kısmı ilk çalışan sürümde yer alır: üç hayalî bisküvi, altı nihai parti, içerik ve basit kaynak/taşıma geçmişi. 30 Kasım düzeltmesinde web arayüzü yerel Tkinter ile değiştirildi; QR kodları üretildi ve OpenCV ile görüntüden çözüldü. Bu sürüm bilimsel deney sonuçları üretmez. WP4 blockchain, WP5b GraphRAG ve deneyler sonraki teslimlerdir. Raspberry Pi webcam ve saha kullanımı doğrulanmadı.

## Güncel çalışma önceliği

Önce geniş ve tekrar üretilebilir sentetik veri/analiz senaryoları, ardından kiosk veri entegrasyonu ve kaynaklı AI açıklaması. İş paketi ve kabul ölçütleri [güncel durum belgesinde](09-guncel-durum-ve-sonraki-asama.md). Çok sayıda kopya ürün bilimsel katkı sayılmaz; farklı ilişki/eksik bilgi/risk senaryoları ve referans cevaplar gereklidir.
