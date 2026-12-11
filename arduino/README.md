# Arduino Nano: tarayıcı LED'i, buzzer ve sesli anlatım butonu

Kod: `scanner/scanner.ino` (Arduino IDE ile Nano'ya yükleyin).

## Bağlantı

| Parça | Nano pini | Not |
|---|---|---|
| LED + (uzun bacak) | D3 | araya **220 Ω** direnç seri |
| LED − (kısa bacak) | GND | |
| Buzzer + | D9 | |
| Buzzer − | GND | |
| Buton bacak 1 | D10 | dahili pull-up, direnç gerekmez |
| Buton bacak 2 | GND | çapraz bacakları kullanın (4 bacaklı butonda) |

Nano, Pi'ye USB ile bağlanır; güç ve veri bu kablodan gelir.

## Pi ile protokol (9600 baud)

| Yön | Mesaj | Anlamı |
|---|---|---|
| Pi → Nano | `R` | Okuma ekranı: LED sürekli yanar (açılışta da böyle) |
| Pi → Nano | `S` | QR okundu: yanıp sönme + "bi-bip", sonra LED söner (rapor ekranı) |
| Pi → Nano | `E` | Hata: uzun bip, LED yeniden yanar |
| Nano → Pi | `BTN\n` | Butona basıldı: sesli anlatımı başlat |

## Test (Pi olmadan)

1. Yükleyince LED sürekli yanmalı (okumaya hazır).
2. Arduino IDE → Seri Port Ekranı, 9600 baud, satır sonu "Yok": `S`, `E` veya `R` yazıp gönderin.
3. Butona basın: ekranda `BTN` görünmeli (bir basış = bir satır).

## Buzzer

Koddaki buzzer **aktif** tiptir (kendi osilatörü var, `HIGH` = ses). `tone()` ile sürülünce siren gibi ses çıkarır; kullanılmaz.
