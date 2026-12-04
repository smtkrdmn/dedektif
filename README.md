# Your Move, Detective — production repo

Render ve üretim kodu: karakter çizimleri, sahneler, ses ve montaj hattı.

## Klasörler

| Klasör | İçerik |
|---|---|
| `characters/src/` | Karakterlerin kaynak SVG dosyaları (düzenlenebilir) |
| `renders/characters/` | SVG'lerden üretilen PNG'ler |
| `characters/src/walt/` | Walt'un tek tek ifade ve poz SVG'leri + sheet'ler |
| `tools/` | Render ve otomasyon scriptleri |

## Render

```bash
tools/render_svg.sh characters/src/lineup_v1.svg renders/characters/lineup_v1.png 1800 900
```

Headless Google Chrome gerekir.

## Stil kuralları

- Büyük yuvarlak kafa, kalın koyu kontur (#2B1E16), düz renkli gövde bloğu, ince çubuk kol ve bacaklar.
- Walt Penny'nin renkleri ve oranları Character Bible'dan gelir: gri flat cap #6B6F75, hardal hırka #C8962E, kırmızı papyon #B8322C, ceviz baston #6E4426 (her zaman sağ elde), boynunda belirgin zincirli okuma gözlüğü. Rosie's kahve bardağı kalıcı bir aksesuar değil: sadece sahnenin gerektirdiği pozlarda (booth masası, sip) görünür.
- Başka hiçbir karakter baston, beyaz bıyık + kırmızı papyon ya da hardal hırka kullanmaz.

## Hareket ve tempo kuralları (onaylandı, 3 Aralık)

- Neredeyse her karede bir şey hareket eder. Tamamen ölü kare yok denecek kadar az olmalı (hedef: %5'in altında).
- Kamera hemen her zaman hareket eder (hedef: karelerin yaklaşık %80'i). Varsayılan hareket çok yavaş bir süzülmedir; büyük hareketler yalnızca hikâye gerektirdiğinde yapılır.
- Sert kesme yok. Kamera bir sahneden diğerine uçarak geçer.
- Görüntü yaklaşık her 2 saniyede değişir, yaklaşık her 1 saniyede yeni küçük bir olay başlar (bir nesne belirir, altyazı vurgulanır, Walt'un ifadesi değişir).
- Kamera yolu ve karakter konumları önce three.js ile tarayıcıda planlanır ve kaba bir hareketli taslak olarak onaya sunulur. Blender aynı planı (JSON) kare kare render eder.
- Render GitHub Actions'ta paralel işlere bölünerek yapılır.

## Hareketli çekim hattı (three.js planı, Blender render)

1. `planner/shots/<shot>.json`: kamera anahtar kareleri (segmentler), saat, kararmalar, altyazılar. Koordinatlar Blender'ınkiyle aynı (z yukarı, metre).
2. `node planner/bake.mjs planner/shots/<shot>.json out.frames.json`: her kare için kamera konumu, hedef, lens, saat.
3. Kaba taslak: `python3 tools/animatic.py <shot> renders/tests/<shot>_animatic.mp4` (three.js blokaj, saniyeler sürer). Tarayıcıda oynatmak için repo kökünü sunup `planner/index.html?shot=<shot>` aç.
4. Onaydan sonra Actions'ta "Render shot (parallel)" iş akışını çalıştır: plan 20 işe bölünür, Blender (cartoon mod, EEVEE) kareleri çizer, `tools/post_frames.py` kararma ve altyazıyı ekler, MP4 `renders/tests/<shot>.mp4` olarak repoya yazılır.
5. Setin yerleşimi değişirse planlayıcı için `planner/layout.json`'ı yenile: `python blender/diner.py --toon --studio --walt renders/characters/walt_layer_booth_seated.png --export-layout planner/layout.json`.

## Durum

- `lineup_v1`: Dead Air Part 1 karakterleri (Walt, Walt silueti, Cal, Nora, garson/Rosie, Dale silueti). Onaylandı. (Bu taslakta Walt'un elinde bardak var; kural sonradan değişti, Walt'un güncel hali `characters/src/walt/` altında.)
- `walt`: 8 ifade (`walt_exp_*`) ve 10 poz (`walt_pose_*`), `tools/walt.py` ile üretilir. Onaylandı (3 Aralık 2026).
- Görsel tarz (4 Aralık 2026, onaylandı): Blender cartoon modu (`--toon`, EEVEE), düz 3 kademeli gölgelendirme, koyu mürekkep dış çizgiler, gece havası (karanlık, soğuk gölgeler, az doygun renkler, kenar kararması), ışık kaynakları saf doygun renk. Karakterler 3D sette düz kart (`add_card`). Başlıklar Walt kırmızısı (#B8322C) zeminde. Referans: `renders/tests/p1_open10.mp4` (v2).

## Walt'u üretmek

```bash
python3 tools/walt.py
tools/render_svg.sh characters/src/walt/sheet_expressions.svg renders/characters/walt_expressions.png 1360 720
tools/render_svg.sh characters/src/walt/sheet_poses.svg renders/characters/walt_poses.png 1700 1060
```

## 3D setler (Blender)

Setler `blender/` altında Python scriptleri olarak durur ve Blender'ın Python modülü (`pip install bpy`) ile render edilir.

```bash
python blender/diner.py --out renders/sets/diner_booth4.png --samples 64
tools/composite_booth.sh renders/sets/diner_booth4.png renders/shots/p1_s03_booth.png
```

GitHub Actions (`.github/workflows/render.yml`) aynı adımları bulutta çalıştırır; sonuçlar run sayfasında `diner-renders` artifact'ı olarak indirilir.

> Repo public. Vaka çözümü ya da yayınlanmamış bölümlere ait spoiler içeren hiçbir dosya buraya eklenmez.
