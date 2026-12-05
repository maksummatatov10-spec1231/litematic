# ◈ LiteMatic — мега красивые структуры для Minecraft

Пайплайн на Python, который генерирует структуры через [`litemapy`](https://pypi.org/project/litemapy/),
сохраняет их в `.litematic`, рендерит красивые превью на чистом PIL и собирает
интерактивную 3D-галерею на WebGL — без единой сторонней JS-библиотеки.

## Что внутри

| Структура | Размер | Блоков | Файл (26.3) |
| --- | --- | --- | --- |
| 🏡 **Cottage in a Valley** — тёмный дуб + deepslate, светящиеся окна, крыльцо, дымоход, сад, пруд, колодец, тропинка | 76 × 32 × 76 | 32 077 | [`structures/cottage_in_a_valley.litematic`](structures/cottage_in_a_valley.litematic) |
| 🗼 **Twilight Watchtower** — трёхэтажная башня из deepslate с винтовой лестницей, арками-окнами, шпилем с маяком и двором с баннерами | 54 × 32 × 54 | 16 438 | [`structures/twilight_watchtower.litematic`](structures/twilight_watchtower.litematic) |
| 🚀 **Orbital Launch Complex** — ракета (44 блока) с медным двигательным отсеком, обтекателем, четырьмя соплами и ферменной башней-гантри с фермами, заправочной мачтой, баками, бункером управления и взлётным столом с газоотводом | 62 × 68 × 62 | 23 436 | [`structures/orbital_launch_complex.litematic`](structures/orbital_launch_complex.litematic) |
| 🌸 **Moonlit Shrine Garden** — парящий каменный остров, кварцевые террасы, ворота-тории, обелиски с фонарями, цветущая сакура | 39 × 21 × 39 | 4 695 | [`structures/moonlit_shrine_garden.litematic`](structures/moonlit_shrine_garden.litematic) |

![Все структуры](preview/all-structures.png)

## Превью

| Cottage in a Valley | Twilight Watchtower | Moonlit Shrine Garden | Orbital Launch Complex |
| --- | --- | --- | --- |
| ![](preview/cottage-in-a-valley.png) | ![](preview/twilight-watchtower.png) | ![](preview/moonlit-shrine-garden.png) | ![](preview/orbital-launch-complex.png) |

## 3D-галерея

`web/index.html` — интерактивный просмотрщик:

- вращение ЛКМ, зум колесом, панорама ПКМ, `R` — сброс камеры, авто-вращение;
- локальный WebGL2-меш с отсечением скрытых граней, ambient occlusion и тёплым свечением фонарей;
- кнопка скачивания `.litematic` прямо из галереи.

Запустить локально:

```bash
cd web && python3 -m http.server 8090
# открыть http://localhost:8090
```

## Совместимость с Minecraft 26.3

С 2026 года Mojang перешёл на нумерацию **год.дроп**: `26.1` Tiny Takeover (март),
`26.2` Chaos Cubed (июнь), `26.3` Wilderness Bound (15 сентября 2026) — теперь
это **актуальная стабильная версия** (старая линейка закончилась на `1.21.11`).

Что это значит для схем:

| Что | Статус |
| --- | --- |
| **Основные `.litematic`** | data version **5023** = 26.3 ✅ |
| **Формат файла** | Litematic v6 — ровно то, что пишет сам litemapy и читает Litematica 0.29.1 |
| **Блоки** | ни один из 68 использованных блоков не удалён и не переименован в 26.1–26.3 |
| **Новые блоки 26.3** | в декоре есть `red_shrub`, `shelf_mushroom`, а также `cyan/pink/yellow_cushion` (26.3) — если открыть в старой версии, они просто станут воздухом |
| **Кровати и таблички** | в 26.2 они переехали с entity-моделей на block-модели, но **block state** остался прежним — схема читается |
| **Легаси-копии** | `*-mc1.20.4.litematic` (data version 3700, формат v6) для старых сборок Litematica |

> ⚠️ Если схема сохранена под 26.3 и открыть её в **более новой** версии игры —
> Litematica подсветит «схема новее игры». Для схем это обычно безопасно, но
> надёжнее пересобрать под свою версию: `python build_gallery.py --mc 26.2`.

## Как вставить в игру

1. Для 26.x поставь **Fabric** + **Litematica 0.29.1** и **MaLiLib 0.30.2**
   (для 26.2 — Litematica 0.28.8 + MaLiLib 0.29.6, для 1.21.11 — 0.26.16 + 0.27.20).
   Версии мода и библиотеки обязаны совпадать, иначе мод не запустится.
2. Minecraft 26.x требует **Java 25**.
3. Скачай `.litematic` из `structures/` (или кнопкой в галерее) в `.minecraft/schematics/`.
4. В игре: `M` → **Load Schematic** → выбери файл → **Placement** → вставь.
   (Вставка сразу — только в креативе; в выживании строй по голограмме.)
5. Если шейдеры включены, выключи их на время вставки — проекция Litematica с шейдерами
   отображается некорректно.

## Пересобрать всё

```bash
python3 -m venv .venv
.venv/bin/pip install litemapy pillow
.venv/bin/python build_gallery.py            # схемы + превью + веб-галерея
.venv/bin/python build_gallery.py --only cottage-in-a-valley
```

## Структура репозитория

```
litematic_lib/
  voxel.py        # Build: воксельная сетка, примитивы (fill/hollow/frame/line), экспорт в litemapy
  blocks.py       # палитра цветов и базовая логика идентификаторов
  procedural.py   # деревья, клумбы, пруды, дорожки, фонарные столбы
  cottage.py      # сцена «Cottage in a Valley»
  watchtower.py   # сцена «Twilight Watchtower»
  rocket.py       # сцена «Orbital Launch Complex»
  moongarden.py   # сцена «Moonlit Shrine Garden»
  render.py       # изометрический рендер (плиты, ступени, окна, свет, фон, тени)
  webexport.py    # экспорт сцен в JSON для вьювера
  web/            # статическая 3D-галерея (index.html + viewer.js + style.css)
structures/       # готовые .litematic + index.json с метаданными
preview/          # PNG-превью и контактный лист
build_gallery.py  # сборка всего пайплайна
```

## Лицензия

Структуры и код — свободно используй, изменяй и строй у себя на сервере 💚
