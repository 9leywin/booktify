"""Материалы «Приёмника», снятые с утверждённого макета.

Все числа ниже — реальные строки пикселей из
``booktify-concepts/round-2/receiver.png`` (1672×941), выбранные на пустых
участках: ни текста, ни нарисованных кнопок в материалы не попадает.
Строки хранятся как цвета, поэтому материал перекрашивается в тёмную палитру
без потери формы тени.

Запуск::

    python assets/receiver/make_materials.py

На выходе — PNG для ``border-image`` (9-slice, 2×) в светлой и тёмной палитре.
"""

from __future__ import annotations

import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SCALE = 2  # отдаём 2×; срезы в QSS задаются в пикселях источника

# --- профили с макета ------------------------------------------------------
# Плита, верхняя кромка: светлый кант, тёмный жёлоб, мягкий выход на лицо.
PLATE_TOP = (
    (211, 204, 193), (176, 166, 153), (178, 169, 156), (176, 168, 154),
    (173, 164, 151), (171, 163, 149), (171, 162, 149), (169, 161, 147),
    (170, 161, 148), (175, 166, 153), (182, 173, 161), (190, 181, 169),
    (196, 188, 177), (204, 196, 186), (207, 200, 192), (212, 205, 196),
    (214, 208, 200), (216, 210, 202), (220, 214, 206), (219, 214, 206),
    (221, 216, 208), (223, 218, 212), (224, 220, 212), (223, 219, 211),
    (224, 219, 212), (226, 221, 214), (225, 221, 214), (227, 221, 214),
    (230, 225, 219), (228, 224, 216), (227, 222, 215), (225, 220, 212),
)
# Нижняя кромка: затемнение и светлая губа перед фоном.
PLATE_BOTTOM = (
    (207, 198, 188), (210, 201, 192), (213, 204, 195), (214, 205, 196),
    (217, 208, 199), (219, 210, 201), (221, 212, 204), (222, 214, 205),
    (224, 218, 208), (224, 218, 210), (227, 221, 213), (232, 226, 220),
    (229, 223, 217), (233, 228, 223), (236, 231, 226), (238, 233, 228),
    (240, 235, 230),
)
# Дисплей: тень сверху уходит в оливковое лицо.
LCD_TOP = (
    (167, 169, 136), (172, 174, 140), (176, 178, 145), (179, 182, 150),
    (182, 185, 153), (184, 187, 155), (185, 189, 156), (187, 191, 158),
    (189, 193, 159), (190, 193, 160), (190, 194, 161), (191, 195, 162),
    (192, 195, 162), (191, 196, 163), (193, 197, 164), (192, 196, 163),
    (193, 197, 165), (194, 197, 165), (194, 197, 165), (194, 197, 166),
    (193, 197, 165), (194, 198, 166), (195, 199, 167),
)
# Слот: тёмный жёлоб; светлые строки плиты вокруг в материал не входят.
SLOT_ROWS = (
    (12, 12, 10), (9, 9, 7), (25, 24, 21), (26, 25, 22), (29, 28, 26),
    (36, 33, 29), (43, 40, 36), (49, 47, 43), (56, 53, 48),
)
FACE = (232, 228, 222)
LCD_FACE = (195, 199, 167)


# Тёмная палитра: то же лицо материала, только темнее.
DARK_FACE = {
    "plate": (56, 55, 50),
    "lcd": (64, 72, 55),
    "slot": (19, 20, 17),

}

RADIUS = {"plate": 14, "lcd": 12}


def _ratio(src: tuple[int, int, int], dst: tuple[int, int, int]) -> tuple[float, float, float]:
    return tuple((d + 1) / (s + 1) for s, d in zip(src, dst))  # type: ignore[return-value]


def _map(rows, src_face, dst_face):
    k = _ratio(src_face, dst_face)
    return [tuple(max(0, min(255, round(c * k[i]))) for i, c in enumerate(row)) for row in rows]


def _canvas(w: int, h: int, face: tuple[int, int, int]) -> Image.Image:
    return Image.new("RGB", (w, h), face)


def _bands(img: Image.Image, rows, k: int, at_top: bool) -> None:
    draw = ImageDraw.Draw(img)
    count = len(rows)
    for i, color in enumerate(rows if at_top else reversed(rows)):
        y0 = i * k if at_top else img.height - (count - i) * k
        draw.rectangle((0, y0, img.width, y0 + k), fill=color)


def _blend_to_face(rows, face, steps: int):
    """Плавный вход из лица материала в снятый профиль — без ступеньки."""
    first = rows[0]
    lead = [
        tuple(round(f + (a - f) * (i + 1) / (steps + 1)) for f, a in zip(face, first))
        for i in range(steps)
    ]
    return tuple(lead) + tuple(rows)


def _grain(img: Image.Image, amount: float = 2.6) -> Image.Image:
    """Зерно порошковой краски: шум на пару единиц, как в макете."""
    import random

    from PIL import ImageChops

    rnd = random.Random(7)
    noise = Image.new("L", img.size)
    noise.putdata([max(0, min(255, int(128 + rnd.gauss(0, amount)))) for _ in range(img.width * img.height)])
    return ImageChops.add(img.convert("RGB"), noise.convert("RGB"), scale=1.0, offset=-128)


def _round(img: Image.Image, radius: int) -> Image.Image:
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius, fill=255)
    out = img.convert("RGBA")
    out.putalpha(mask)
    return out


def _plate(face, top_rows, bottom_rows, size, k: int) -> Image.Image:
    img = _canvas(size[0], size[1], face)
    _bands(img, _blend_to_face(top_rows, face, 1), k, True)
    _bands(img, _blend_to_face(bottom_rows, face, 7), k, False)
    # Зерно тем же контрастом, что в макете: на тёмном лице шум слабее.
    lum = 0.299 * face[0] + 0.587 * face[1] + 0.114 * face[2]
    img = _grain(img, amount=max(1.0, 2.6 * lum / 232))
    return _round(img, RADIUS["plate"] * k)


def _lcd(face, top_rows, size, k: int) -> Image.Image:
    img = _canvas(size[0], size[1], face)
    _bands(img, _blend_to_face(top_rows, face, 1), k, True)
    return _round(img, RADIUS["lcd"] * k)


def _slot(rows, size, k: int) -> Image.Image:
    img = Image.new("RGB", (size[0], size[1]), rows[2])
    draw = ImageDraw.Draw(img)
    step = max(1, size[1] // (len(rows) - 1))
    for i, color in enumerate(rows):
        draw.rectangle((0, i * step, size[0], (i + 1) * step), fill=color)
    draw.rectangle((0, (len(rows) - 1) * step, size[0], size[1]), fill=rows[-1])
    return _round(img, RADIUS["slot"] * k)


def _field(face: tuple[int, int, int], size, k: int) -> Image.Image:
    img = _canvas(size[0], size[1], face)
    shade = tuple(max(0, c - 26) for c in face)
    _bands(img, (shade, (shade[0] + 6, shade[1] + 6, shade[2] + 6), face), k, True)
    return _round(img, 6 * k)


def main() -> int:
    out = HERE
    k = SCALE

    def save(name: str, img: Image.Image) -> None:
        img.save(os.path.join(out, name), optimize=True)
        print(" ", name, img.size)

    light_plate = _plate(FACE, PLATE_TOP, PLATE_BOTTOM, (280 * k, 190 * k), k)
    dark_plate = _plate(DARK_FACE["plate"], _map(PLATE_TOP, FACE, DARK_FACE["plate"]),
                        _map(PLATE_BOTTOM, FACE, DARK_FACE["plate"]), (280 * k, 190 * k), k)
    save("plate.png", light_plate)
    save("plate_dark.png", dark_plate)

    save("lcd.png", _lcd(LCD_FACE, LCD_TOP, (280 * k, 130 * k), k))
    save("lcd_dark.png", _lcd(DARK_FACE["lcd"], _map(LCD_TOP, LCD_FACE, DARK_FACE["lcd"]),
                              (280 * k, 130 * k), k))

    # Слот рисуется градиентом в theme.py: на 14 px 9-slice сжимается в полоску.


    # Поле ввода рисуется рамкой QSS: 9-slice срезал текст при высоте 32 px.


    return 0


if __name__ == "__main__":
    raise SystemExit(main())
