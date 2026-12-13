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

## Что внутри

| Постройка | Размер | Блоков | Файл |
| --- | --- | --- | --- |
| 🎢 **Mega Coaster Park** — настоящие американские горки: лифт 48 блоков на энергорельсах, спуск 38, петля, спираль, станция с редстоуном и вагонетка | 155×43×133 | 59 512 | `mega_coaster.litematic` |
| 🛫 **Regional Airport** — терминал, 2 лайнера, ВПП с подсветкой, вышка, парковка | 112×34×91 | 20 357 | `regional_airport.litematic` |
| 🚓 **Police Station** — 2 этажа, камеры, гараж, крышная вывеска POLICE | 84×25×84 | 19 388 | `police_station.litematic` |
| 🏡 **Cottage in a Valley** — дом с садом, прудом и колодцем | 76×32×76 | 32 093 | `cottage_in_a_valley.litematic` |
| 🗼 **Twilight Watchtower** — башня с двором | 54×34×54 | 16 440 | `twilight_watchtower.litematic` |
| 🚀 **Orbital Launch Complex** — ракета, ферма, стартовый стол | 62×66×62 | 23 436 | `orbital_launch_complex.litematic` |
| ⛩ **Moonlit Shrine Garden** — сад-святилище | 39×21×39 | 4 695 | `moonlit_shrine_garden.litematic` |
| 🚪 **Mechanical 2×2 Piston Door** — декоративная копия редстоун-двери | 30×14×30 | 1 502 | `mechanical_2x2_piston_door.litematic` |

Все файлы, кроме двери, также лежат в версии `*-mc1.20.4.litematic` (для старых сборок).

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
| **Начало координат** | все схемы начинаются с **Y=0** (origin `0,0,0`) — ничего не уходит под землю |

> ⚠️ Если схема сохранена под 26.3 и открыть её в **более новой** версии игры —
> Litematica подсветит «схема новее игры». Для схем это обычно безопасно, но
> надёжнее пересобрать под свою версию: `python build_gallery.py --mc 26.2`.

## 🖥 Офлайн-галерея (ZIP + START.bat)

В корне репозитория лежит **`litematic-gallery.zip`** — готовый сайт со всеми
постройками. Распакуй куда угодно и запусти:

| ОС | Как запустить |
| --- | --- |
| **Windows** | двойной клик по **`START.bat`** |
| **macOS / Linux** | `chmod +x start.sh && ./start.sh` |

Откроется `http://127.0.0.1:8777` (порт подберётся сам, если занят).
Нужен только **Python 3.9+** — больше ничего ставить не надо, всё работает офлайн.

Что умеет галерея:

* 🖱 **Обзор** — вращение мышью, зум колесом, панорама правой кнопкой, авто-вращение.
* ✂ **Срез** — ползунок прячет всё выше заданной высоты, чтобы смотреть внутренности зданий.
* 🚶 **Режим игрока** — от первого лица: `WASD` ходьба, `Space` прыжок, `Shift` бег,
  `F` полёт, мышь — обзор. Есть гравитация и честные коллизии со всеми блоками,
  так что по терминалу аэропорта или по камерам участка можно ходить как в игре.
* 🗺 **Мини-карта** — вид сверху с позицией игрока.
* ⬇ **Скачать .litematic** — одна кнопка, для 26.3 и для 1.20.4.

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

### Схема «загрузилась», но в мире её нет — что проверить

| Причина | Как исправить |
| --- | --- |
| **Placement выключен** | `M` → **Schematic Placements** → убедись, что строка схемы **включена** (галочка), а не только загружена |
| **Не нажата Paste** | загрузка лишь создаёт голограмму. В креативе: `M` → **Paste Schematic** (нужны права на `/setblock`); иначе ставь блоки руками по проекции |
| **Схема далеко / под землёй** | в **Schematic Placements** выбери строку и подвинь её к себе (`Move`), либо нажми **Reset** — схема встанет перед игроком |
| **Схема новее игры** | если игра старее 26.3 — возьми копию `*-mc1.20.4.litematic` или пересобери: `--mc 1.21.1` |
| **Рендер выключен** | `M+G` — видимость схем; `M+R` — весь рендер Litematica |
| **Файл не тот** | в `.minecraft/schematics/` должен лежать именно `.litematic`, а не `.litematic.txt` (включи показ расширений) |
| **Шейдеры** | с Iris/OptiFine проекция часто не рисуется — отключи шейдеры при вставке |

## Пересобрать всё

```bash
python3 -m venv .venv
.venv/bin/pip install litemapy pillow
.venv/bin/python build_gallery.py            # схемы + превью + веб-галерея
.venv/bin/python build_gallery.py --only cottage-in-a-valley
.venv/bin/python build_gallery.py --mc 1.20.4 --no-web   # универсальные копии
.venv/bin/python build_site.py               # сайт (site/) + litematic-gallery.zip
```

Схемы пишутся с origin `(0,0,0)` и ничего не опускают ниже Y=0 — это важно:
Litematica ставит схему относительно угла, и при отрицательном Y часть постройки
оказывается под точкой установки (визуально «схемы нет»).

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
