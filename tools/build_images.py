"""Уменьшенные копии картинок для srcset: имя-400.webp, имя-800.webp, имя-1200.webp.

Копия делается, только если исходник шире хотя бы на 15 %: самый крупный вариант — сам исходник.
Атрибуты srcset и sizes в <img> вписывает tools/layout.py (по файлам, которые здесь получились).

    python tools/build_images.py           # сделать недостающие копии
    python tools/build_images.py --check   # все копии на месте и нужного размера (для CI)
"""
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "assets" / "img"
WIDTHS = (400, 800, 1200)
VARIANT = re.compile(r"-(?:" + "|".join(map(str, WIDTHS)) + r")\.webp$")


def sources():
    return sorted(p for p in [*IMG.glob("*.webp"), *IMG.glob("project/*.webp")] if not VARIANT.search(p.name))


def variants(path):
    """[(ширина, путь копии)] для исходника path."""
    with Image.open(path) as image:
        width = image.size[0]
    return [(w, path.with_name(f"{path.stem}-{w}.webp")) for w in WIDTHS if width >= w * 1.15]


def main():
    check = "--check" in sys.argv
    problems, made, saved = [], 0, 0
    for src in sources():
        with Image.open(src) as image:
            for width, out in variants(src):
                height = round(image.size[1] * width / image.size[0])
                if out.exists():
                    with Image.open(out) as done:
                        if done.size == (width, height):
                            continue
                if check:
                    problems.append(f"{out.relative_to(ROOT).as_posix()}: нет или не {width}x{height}")
                    continue
                image.convert("RGB").resize((width, height), Image.LANCZOS).save(out, "WEBP", quality=80, method=6)
                made += 1
                saved += src.stat().st_size - out.stat().st_size
                print(f"{out.relative_to(ROOT).as_posix():42} {out.stat().st_size / 1024:6.1f} КБ (исходник {src.stat().st_size / 1024:.1f} КБ)")
    if check:
        for line in problems:
            print("ОШИБКА", line)
        print(f"Картинок: {len(sources())}, копий не хватает: {len(problems)}" + (". Запустите python tools/build_images.py" if problems else ""))
        sys.exit(1 if problems else 0)
    print(f"Сделано копий: {made}")


if __name__ == "__main__":
    main()
