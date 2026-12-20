"""Уменьшенные копии картинок для srcset: имя-400.webp, имя-800.webp, имя-1200.webp.

Копия делается, только если исходник шире хотя бы на 15 %: самый крупный вариант — сам исходник.
Атрибуты srcset и sizes в <img> вписывает tools/layout.py (по файлам, которые здесь получились).

    python tools/build_images.py           # сделать недостающие и устаревшие копии, убрать лишние
    python tools/build_images.py --check   # все копии на месте, нужного размера и без лишних (для CI)

Переснятая картинка того же размера: копии пересобираются, если исходник новее копии (по времени файла).
После клона git время у всех файлов одинаковое — тогда достаточно удалить копии этой картинки и запустить заново.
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
    # Все подпапки: tools/layout.py вписывает srcset в любой <img> из assets/img/
    return sorted(p for p in IMG.rglob("*.webp") if not VARIANT.search(p.name))


def orphans():
    """Копии, которым больше не соответствует исходник: он удалён или стал слишком узким для этой ширины."""
    wanted = {out for src in sources() for _, out in variants(src)}
    return sorted(p for p in IMG.rglob("*.webp") if VARIANT.search(p.name) and p not in wanted)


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
                        same = done.size == (width, height)
                    # --check сверяет только размер: время файлов после клона git ничего не значит
                    if same and (check or out.stat().st_mtime >= src.stat().st_mtime):
                        continue
                if check:
                    problems.append(f"{out.relative_to(ROOT).as_posix()}: нет или не {width}x{height}")
                    continue
                # Прозрачность сохраняем: у картинки с альфа-каналом копия иначе получила бы чёрный фон
                image.convert("RGBA" if "A" in image.getbands() else "RGB").resize((width, height), Image.LANCZOS).save(out, "WEBP", quality=80, method=6)
                made += 1
                saved += src.stat().st_size - out.stat().st_size
                print(f"{out.relative_to(ROOT).as_posix():42} {out.stat().st_size / 1024:6.1f} КБ (исходник {src.stat().st_size / 1024:.1f} КБ)")
    for extra in orphans():
        rel = extra.relative_to(ROOT).as_posix()
        if check:
            problems.append(f"{rel}: лишняя копия (исходника нет или он уже этой ширины)")
        else:
            extra.unlink()
            print(f"{rel:42} удалена: исходника нет или он уже этой ширины")
    if check:
        for line in problems:
            print("ОШИБКА", line)
        print(f"Картинок: {len(sources())}, проблем с копиями: {len(problems)}" + (". Запустите python tools/build_images.py" if problems else ""))
        sys.exit(1 if problems else 0)
    print(f"Сделано копий: {made}")


if __name__ == "__main__":
    main()
