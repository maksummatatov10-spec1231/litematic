# ◈ LiteMatic — мега красивые структуры для Minecraft

Пайплайн на Python, который генерирует структуры через [`litemapy`](https://pypi.org/project/litemapy/),
сохраняет их в `.litematic`, рендерит красивые превью на чистом PIL и собирает
интерактивную 3D-галерею на WebGL — без единой сторонней JS-библиотеки.

## Что внутри

| Структура | Размер | Блоков | Файл |
| --- | --- | --- | --- |
| 🏡 **Cottage in a Valley** — тёмный дуб + deepslate, светящиеся окна, крыльцо, дымоход, сад, пруд, колодец, тропинка | 76 × 32 × 76 | 32 077 | [`structures/cottage_in_a_valley.litematic`](structures/cottage_in_a_valley.litematic) |
| 🗼 **Twilight Watchtower** — трёхэтажная башня из deepslate с винтовой лестницей, арками-окнами, шпилем с маяком и двором с баннерами | 54 × 32 × 54 | 16 438 | [`structures/twilight_watchtower.litematic`](structures/twilight_watchtower.litematic) |
| 🌸 **Moonlit Shrine Garden** — парящий каменный остров, кварцевые террасы, ворота-тории, обелиски с фонарями, цветущая сакура | 39 × 21 × 39 | 4 695 | [`structures/moonlit_shrine_garden.litematic`](structures/moonlit_shrine_garden.litematic) |

![Все структуры](preview/all-structures.png)

## Превью

| Cottage in a Valley | Twilight Watchtower | Moonlit Shrine Garden |
| --- | --- | --- |
| ![](preview/cottage-in-a-valley.png) | ![](preview/twilight-watchtower.png) | ![](preview/moonlit-shrine-garden.png) |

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

## Как вставить в игру

1. Установи мод **Litematica** (Fabric) и **MaLiLib**.
2. Скачай `.litematic` из папки `structures/` (или кнопкой в галерее).
3. Положи файл в `.minecraft/schematics/`.
4. В игре: `M` → **Load Schematic** → выбери файл → **Placement** → вставь.
5. Схемы собраны под **Minecraft 1.21.x** (data version 3955).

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
