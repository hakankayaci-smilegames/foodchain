# Kararlar ve çalışma düzeni

Tarih: 27 Kasım 2026. Bu kayıt bundan sonraki geliştirmelerde güncellenecektir.

## Kullanıcının verdiği gereksinimler

| ID | Gereksinim | Durum |
|---|---|---|
| R01 | TÜBİTAK 2204 için prototip | kabul edilmiş amaç; A/B ve dönem netleşecek |
| R02 | İlk hedef market kiosku, sonra mobil | kullanıcı talebi |
| R03 | Kod/göstergeyle gıda geçmişini sunma | kullanıcı talebi |
| R04 | Tarladan fabrikaya, taşıma ve aracılara kadar ayrıntı | kullanıcı talebi |
| R05 | Çölyak, diyabet vb. için uyarı bilgisi | kullanıcı talebi; klinik kapsam ayrıca belirlenir |
| R06 | Blockchain temel özellik | kullanıcı talebi; motor henüz seçilmedi |
| R07 | Yazılım ve proje mimari belgeleri güncel kalacak | sürekli çalışma kuralı |
| R08 | GitHub sık ve düzenli kullanılacak, yalnız main | sürekli çalışma kuralı; dal/worktree açılmaz |
| R09 | Bu aşamada ayrıntılı veri analizi, yazılım daha sonra | bu turun kapsamı |

## Teknik karar önerileri

| ID | Öneri | Gerekçe | Durum |
|---|---|---|---|
| D01 | Ana dil TypeScript | kiosk/API/mobilde ortak alan modeli | asistan seçimi; henüz uygulanmadı |
| D02 | Parti/olay grafı | karışım, bölünme ve geri çağırma | mimari öneri |
| D03 | Tam veri zincir dışında, hash/kanıt zincirde | erişim, hacim ve düzeltme gereksinimleri | mimari öneri |
| D04 | Besu QBFT, dört demo doğrulayıcı | gerçek izinli ağla ölçülebilir prototip | kullanıcı değerlendirmesine sunulan öneri |
| D05 | Sağlık filtresi yalnız oturumda | ortak cihazda gereksiz sağlık verisi toplamamak | mimari öneri |
| D06 | Bir ana ürün ve küçük ikinci senaryo | tamamlanabilir prototip kapsamı | kullanıcı ürünü henüz seçmedi |
| D07 | Deterministik açıklanabilir kurallar | neden/kaynak gösterimi ve tekrar üretilebilirlik | mimari öneri |

Karar değişirse eski satır silinmez; neden ve yerine geçen karar tarihli eklenir. “Önerildi”, “kullanıcı kabul etti”, “uygulandı”, “doğrulandı” ayrı durumlardır.

## Belgeleri güncel tutma kuralı

- Varlık/alan/ilişki değişirse `01-veri-analizi.md` güncellenir.
- Bileşen, API sınırı, veri akışı veya güven modeli değişirse `02-yazilim-mimarisi.md` güncellenir.
- Amaç, deney, kapsam, ürün veya başarı ölçütü değişirse `03-proje-mimarisi.md` güncellenir.
- Kaynak ve sağlık kuralı değişirse kaynak tarihi ve kapsamı `04-kaynaklar.md` içinde yenilenir.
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

En etkili ilk karar pilot üründür; veri toplama ve tüm senaryoları belirler. Sonraki kararlar A/B düzeyi, ekip deneyimi, süre, kiosk donanımı ve gerçek veri ortağıdır. Bunlar cevaplanana kadar belge önerileri kesin kullanıcı kararı sayılmaz.
