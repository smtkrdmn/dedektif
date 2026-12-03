# Your Move, Detective — production repo

Render ve üretim kodu: karakter çizimleri, sahneler, ses ve montaj hattı.

## Klasörler

| Klasör | İçerik |
|---|---|
| `characters/src/` | Karakterlerin kaynak SVG dosyaları (düzenlenebilir) |
| `renders/characters/` | SVG'lerden üretilen PNG'ler |
| `tools/` | Render ve otomasyon scriptleri |

## Render

```bash
tools/render_svg.sh characters/src/lineup_v1.svg renders/characters/lineup_v1.png 1800 900
```

Headless Google Chrome gerekir.

## Stil kuralları

- Büyük yuvarlak kafa, kalın koyu kontur (#2B1E16), düz renkli gövde bloğu, ince çubuk kol ve bacaklar.
- Walt Penny'nin renkleri ve oranları Character Bible'dan gelir: gri flat cap #6B6F75, hardal hırka #C8962E, kırmızı papyon #B8322C, ceviz baston #6E4426 (her zaman sağ elde), Rosie's kahve bardağı (sol elde).
- Başka hiçbir karakter baston, beyaz bıyık + kırmızı papyon ya da hardal hırka kullanmaz.

## Durum

- `lineup_v1`: Dead Air Part 1 karakterlerinin ilk taslağı (Walt, Walt silueti, Cal, Nora, garson/Rosie, Dale silueti). Onay bekliyor.
