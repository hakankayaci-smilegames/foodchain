# Sunum: raftaki ürünler ve gösterecekleri durumlar

4 Aralık 2026. Tablo veri setinden ve kural motorundan üretildi; Bölüm 2'deki her kart sonucu kural motoruyla kontrol edildi (gösterim tarihi 3 Aralık 2026; `FOODCHAIN_TODAY` değişirse helal durumları değişebilir). Bütün ürünler, belgeler ve kuruluşlar **sentetiktir**. "Bulgu yok" hiçbir zaman "içermez" demek değildir.

## 1. Özet tablo

Kanıt endeksi 100 üzerinden: hammadde 25 · laboratuvar 30 · sertifika 20 · belge bütünlüğü 15 · lojistik 10. Bu bir güvenlik puanı değildir, kayıtların ne kadar eksiksiz olduğunu gösterir.

| Ürün (parti) | Kanıt endeksi | Helal belgesi | İçerir | Bulaşma ihtimali / doğrulanamadı | Öne çıkan durum |
|---|---|---|---|---|---|
| **Yelmira Tam Yağlı Süt** (SUT-001-A) | **100** · yeterli | geçerli | süt | — | Tam kanıt: kaynak, 2 lab parametresi, belge, sevkiyat eksiksiz |
| Kumbel Klasik Tuzlu (CPS-001-A) | 90 · yeterli | geçerli | — | — | Kayıtlarda alerjen bulgusu yok; lab raporu var |
| Nobira Fındıklı Gofret (GOF-001-A) | 90 · yeterli | geçerli | gluten, süt, fındık, soya | — | Bulaşma kaynağı olan ürün (aynı hatta çikolatadan önce üretildi) |
| Lorvena Petibör (BIS-004-A) | 70 | geçerli | gluten, süt | — | Sade örnek; aradaki hat temizliği swab testiyle doğrulanmış (belge olarak açılabilir) |
| Yelmira Ayran (AYR-001-A) | 70 | geçerli | süt | — | Sade örnek; lab raporu yok |
| Yelmira Süzme Yoğurt (YOG-001-A) | 70 | geçerli | süt | — | Sade örnek; lab raporu yok |
| Mivora Yulaflı (BIS-005-A) | 70 | geçerli | gluten, süt | fındık (önlem beyanı + aynı hat, **temizlik kaydı yok**) | Aynı hat, iki üretimde de temizlik kaydı yok |
| Lorvena Kakaolu Krem (KRM-001-A) | 70 | geçerli | gluten, süt, soya | fındık (önlem beyanı) | Etiketteki "eser miktarda içerebilir" |
| Tanelio Susamlı Çubuk (KRK-001-A) | 70 | geçerli | gluten, susam | süt (önlem beyanı) | Susam: profil kartı olmayan alerjen → Genel bakış |
| **Kumbel Peynirli Mısır** (CPS-002-A) | 70 | geçerli | süt | gluten — **"glutensiz" yazıyor ama analiz yok**, aynı hatta buğdaylı cips, temizlik kaydı yok | Paket beyanı ile kayıtlar çelişiyor |
| Mivora Luniva (BIS-001-A) | 57 | geçerli | gluten, süt | fındık (aynı gün aynı hat, **üretim sırası kayıtlı değil**) | Süt tozunun tarla kaydı yok |
| Mivora Kavrino (BIS-002-A) | 57 | geçerli | gluten, fındık | süt (aynı hat, temizlik kaydı yok) | Fındığın tarla kaydı yok |
| **Nobira Sütlü Tablet** (CIK-001-A) | 55 | **kapsam dışı** (belge yalnız tesisi kapsıyor) | süt, soya | fındık, gluten (bir gün önce fındıklı gofret; temizlik **yalnız gözle**) | GraphRAG'in ana örneği |
| **Kumbel Acı Biberli** (CPS-003-A) | 50 · yetersiz | **yok** | gluten | süt (önlem beyanı) | Helal belgesi hiç yok |
| **Tanelio Pofira** (BIS-003-A) | 45 · yetersiz | geçerli | — | gluten, susam (aynı hat, temizlik yalnız gözle) · **alerjen beyanı eksik** | Hiçbir hammaddenin kaynağı kayıtlı değil |
| **Yelmira Klasik Beyaz** (PNR-001-A) | **42** · yetersiz | **süresi dolmuş** | süt | — | En düşük endeks; peynir mayasının kaynağı yok |

## 2. Sunumda hangi durumu hangi ürünle gösterirsiniz?

| Göstermek istediğiniz | Okutulacak ürün | Kioskta ne görülür |
|---|---|---|
| **GraphRAG'in farkı** (cevap ürünün kendi belgesinde değil) | Nobira Sütlü Tablet → *Fındık* profili | "Fındık bulaşması": bir gün önce aynı hatta fındıklı gofret üretildi, temizlik yalnız gözle. Etikete bakan sistem bunu göremez (A/B/C: 4/4'e 1/4). "Grafta göster" ile gofret ve temizlik kaydı yanar |
| **Tam kanıt** | Yelmira Tam Yağlı Süt | Kanıt halkası 100; lab raporu belge olarak açılır |
| **Eksik kanıt** | Tanelio Pofira | Endeks 45; hammadde kaynağı yok, alerjen beyanı eksik → "Doğrulanamadı" |
| **Süresi geçmiş belge** | Yelmira Klasik Beyaz | Helal düğmesi "süresi dolmuş"; endeks 42 |
| **Belge kapsamı dışı** | Nobira Sütlü Tablet → Helal | Tesisin belgesi var ama bu ürün listede yok → "Doğrulanamadı" |
| **Hiç belge yok** | Kumbel Acı Biberli → Helal | "Helal belgesi bulunamadı"; "helal değil" denmez |
| **Paket beyanı doğrulanmamış** | Kumbel Peynirli Mısır → *Çölyak* | "Glutensiz" yazıyor ama analiz yok ve aynı hatta buğdaylı cips → "Bulaşma ihtimali" |
| **Bulgu yok ≠ içermez** | Kumbel Klasik Tuzlu → *Süt* | "Kayıtlarda bulgu yok" + "içermediğinin kanıtı değildir" notu; grafta kırmızı düğüm yok |
| **Gerçekçi belge** | Herhangi bir ürün → bir kanıt satırı | Antetli, kaşeli, QR'lı sentetik belge sayfası |

## 3. Önerilen sunum akışı (3–4 dakika)

1. **Sütlü Tablet** okut → yıldız graf (kırmızı: süt alerjeni, gluten bulaşması) → *Fındık / kabuklu* → kart ve kanıtlar → "Grafta göster" → temizlik kaydına dokun (belge sayfası).
2. **Tam Yağlı Süt** okut → kanıt halkası 100 → endeks ekranı.
3. **Klasik Beyaz Peynir** okut → helal "süresi dolmuş", endeks 42.
4. **Peynirli Mısır** okut → *Çölyak* → "glutensiz yazıyor ama…".
5. Kapanış: A/B/C tablosu (docs/11) — GraphRAG 15/16, etiket ve klasik RAG 13/16; aynı hat sorularında 4/4'e 1/4.
