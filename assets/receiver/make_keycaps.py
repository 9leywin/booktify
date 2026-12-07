"""Скины клавиш «Приёмника»: вертикальный профиль из утверждённого макета.

Клавиши в макете нарисованы с надписями, поэтому в скин берутся только
вертикальные профили у кромок (верхний блик, тёмный кант, лицо, нижняя тень),
а середина — плоская строка лица. Текст печатает Qt поверх скина.

Запуск (нужны исходные макеты рядом с репозиторием)::

    python assets/receiver/make_keycaps.py ..\\booktify-concepts

Без аргумента берётся ``../booktify-concepts``. Скины нужны только для
пересборки: готовые PNG лежат в этом же каталоге.
"""

from __future__ import annotations

import os
import sys

from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
SIDE = 38  # ширина полосы, снятой с края клавиши (в пикселях макета)
MIDDLE = 16  # плоская середина между полосами

#: (файл макета, рамка клавиши x1, y1, x2, y2) — пустые участки без текста.
SOURCES = {
    "red": ("receiver-screens/home.png", (562, 477, 1110, 599)),
    "neutral": ("receiver-screens/progress.png", (605, 776, 1065, 881)),
}


def _skin(image: Image.Image, box: tuple[int, int, int, int]) -> Image.Image:
    x1, y1, x2, y2 = box
    left = image.crop((x1, y1, x1 + SIDE, y2))
    right = image.crop((x2 - SIDE, y1, x2, y2))
    middle = image.crop((x1 + SIDE, y1, x1 + SIDE + MIDDLE, y2))
    width = SIDE * 2 + MIDDLE
    skin = Image.new("RGB", (width, y2 - y1))
    skin.paste(left, (0, 0))
    skin.paste(middle, (SIDE, 0))
    skin.paste(right, (SIDE + MIDDLE, 0))
    return skin


def _tone(skin: Image.Image, light: str, dark: str) -> Image.Image:
    """Перекраска по яркости: форма тени сохраняется, меняется только цвет."""
    return ImageOps.colorize(ImageOps.grayscale(skin), dark, light)


def main(concepts: str) -> int:
    for name, (file, box) in SOURCES.items():
        path = os.path.join(concepts, file)
        if not os.path.exists(path):
            print("нет макета:", path)
            return 1
        skin = _skin(Image.open(path).convert("RGB"), box)
        skin.save(os.path.join(HERE, f"cap-{name}.png"))
        skin.point(lambda value: int(value * 0.86)).save(
            os.path.join(HERE, f"cap-{name}-pressed.png"))
        # Наведённое состояние светлее обычного ровно настолько, чтобы его
        # было видно на фарфоре.
        from PIL import ImageEnhance
        ImageEnhance.Brightness(skin).enhance(1.08).save(
            os.path.join(HERE, f"cap-{name}-hover.png"))
        _tone(skin, "#615e54" if name == "neutral" else "#e0a184", "#151411").save(
            os.path.join(HERE, f"cap-{name}-dark.png"))
    # Выбранный сегмент: тёплый бежевый в светлой теме и графитовый в тёмной.
    neutral = Image.open(os.path.join(HERE, "cap-neutral.png"))
    _tone(neutral, "#e6caaa", "#3d2923").save(os.path.join(HERE, "cap-selected.png"))
    _tone(neutral, "#957857", "#151411").save(os.path.join(HERE, "cap-selected-dark.png"))
    print("готово")
    return 0


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "..", "booktify-concepts")
    raise SystemExit(main(os.path.abspath(root)))
