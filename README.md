# FoodChain

Market kioskunda okutulan ürün kodundan parti bazlı gıda geçmişine, içerik uyarılarına ve kayıt bütünlüğü kanıtlarına ulaşmayı hedefleyen TÜBİTAK 2204 prototipi.

Durum: **araştırma ve mimari öneri**. Henüz uygulama, çalışan blockchain ağı, gerçek üretici entegrasyonu veya klinik doğrulama yoktur. İlk analiz tarihi: **27 Kasım 2026**. Son kapsam güncellemesi: **30 Kasım 2026**.

Ürünler ve üretim geçmişleri kullanıcı talebiyle hayalî/sentetik hazırlanacak; hedef çalışan bir kiosk demosudur. Bisküvi olumlu karşılanan örnek üründür. Güncel ana dil önerisi Python; TypeScript ilk öneri olarak geride bırakılmıştır. Dil henüz kullanıcı tarafından kesinleştirilmedi.

GraphRAG entegrasyonu kullanıcı gereksinimi olarak eklendi. FoodGraph, gıda bilgi grafı için önerilen bileşen adı; kaynaklı graf/belge erişimi LLM açıklamasını destekleyecek. Henüz uygulanmadı.

## Belgeler

- [Ayrıntılı veri analizi ve veri sözlüğü](docs/01-veri-analizi.md)
- [Yazılım mimarisi ve dil seçimi](docs/02-yazilim-mimarisi.md)
- [Proje mimarisi ve araştırma tasarımı](docs/03-proje-mimarisi.md)
- [Kaynaklar ve doğrulama sınırları](docs/04-kaynaklar.md)
- [Kararlar ve belge güncelleme düzeni](docs/05-kararlar-ve-calisma-duzeni.md)
- [FoodGraph ve GraphRAG entegrasyon analizi](docs/06-foodgraph-ve-graphrag.md)
- [Değişiklik günlüğü](CHANGELOG.md)

Çalışma kuralı: kullanıcının talebiyle yalnızca `main`; yeni dal/worktree oluşturulmaz. Küçük ve anlamlı commitler kullanılır. İlgili mimari/veri belgeleri davranış değişikliğiyle birlikte güncellenir. Sırlar, kişisel sağlık verileri ve gerçek ticari belgeler Git'e alınmaz.
