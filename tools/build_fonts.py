"""Лёгкие шрифты сайта: только нужные символы и веса.

Исходники — полные файлы в assets/fonts/ (Fontsource, OFL), результат — assets/fonts/site/ с теми же
именами: на них ссылаются @font-face в styles.css и preload в <head>. Из каждого файла остаются символы,
которые есть на страницах, в скриптах и стилях сайта, плюс вся печатная ASCII, русский и казахский
алфавиты (их печатают в коде). Ось веса: Sofia Sans и Fira Sans набирают только заголовки весом 900,
у Onest, JetBrains Mono и Fira Code остаются веса от 400 (тоньше на сайте ничего нет).

    uv run --no-project --with fonttools --with brotli python tools/build_fonts.py          # собрать
    python tools/build_fonts.py --check   # шрифты покрывают все символы сайта (для CI, нужны fonttools и brotli)
"""
import io
import re
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "assets" / "fonts"
TARGET = SOURCE / "site"
# Вес по семейству (начало имени файла): одно значение — статичный шрифт, пара — диапазон оси
WEIGHTS = {"sofia-sans": 900, "onest": (400, 900), "jetbrains-mono": (400, 800), "fira-code": (400, 700)}
ALPHABETS = ("АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя"
             "ӘәҒғҚқҢңӨөҰұҮүҺһІі" + "".join(chr(c) for c in range(0x20, 0x7F)))


def site_text():
    files = [*ROOT.glob("*.html"), *ROOT.glob("kk/*.html"), *ROOT.glob("en/*.html"),
             ROOT / "features.js", ROOT / "script.js", ROOT / "assets" / "i18n.js", ROOT / "assets" / "school.js", ROOT / "styles.css"]
    return "".join(p.read_text(encoding="utf-8") for p in files if not p.name.startswith("google"))


def faces():
    """[(файл, unicode-range)] из @font-face в styles.css."""
    css = (ROOT / "styles.css").read_text(encoding="utf-8")
    return re.findall(r'url\("assets/fonts/site/([^"]+)"\)[^;]*;\s*unicode-range: ([^;}]+)', css)


def covers(code, spec):
    for part in spec.split(","):
        lo, _, hi = part.strip()[2:].partition("-")
        if int(lo, 16) <= code <= int(hi or lo, 16):
            return True
    return False


def needed(spec, text):
    return sorted({ord(c) for c in set(text) | set(ALPHABETS) if ord(c) >= 0x20 and covers(ord(c), spec)})


def build(name, codes):
    font = TTFont(SOURCE / name, lazy=False)
    options = subset.Options()
    options.layout_features = ["*"]  # лигатуры и кернинг как в исходном шрифте
    sub = subset.Subsetter(options)
    sub.populate(unicodes=codes)
    # Сначала символы, потом ось: в обратном порядке у Fira Code ломаются вариации составных глифов
    sub.subset(font)
    weight = next((w for prefix, w in WEIGHTS.items() if name.startswith(prefix)), None)
    if "fvar" in font and weight is not None:
        axis = font["fvar"].axes[0]
        limit = weight if isinstance(weight, int) else (max(weight[0], axis.minValue), min(weight[1], axis.maxValue))
        font = instancer.instantiateVariableFont(font, {"wght": limit})
    font.flavor = "woff2"
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()


def main():
    text = site_text()
    if "--check" in sys.argv:
        problems = []
        for name, spec in faces():
            have = set(TTFont(TARGET / name).getBestCmap() or {})
            source = set(TTFont(SOURCE / name).getBestCmap() or {})
            # Символ, которого нет и в исходном шрифте, браузер возьмёт из запасного: это не ошибка сборки
            lost = [chr(c) for c in needed(spec, text) if c in source and c not in have]
            if lost:
                problems.append(f"{name}: нет символов {''.join(lost)!r}")
        for line in problems:
            print("ОШИБКА", line)
        print(f"Шрифтов: {len(faces())}, без нужных символов: {len(problems)}"
              + (". Запустите: uv run --no-project --with fonttools --with brotli python tools/build_fonts.py" if problems else ""))
        sys.exit(1 if problems else 0)
    TARGET.mkdir(exist_ok=True)
    before = after = 0
    for name, spec in faces():
        data = build(name, needed(spec, text))
        (TARGET / name).write_bytes(data)
        before += (SOURCE / name).stat().st_size
        after += len(data)
        print(f"{name:58} {(SOURCE / name).stat().st_size / 1024:6.1f} -> {len(data) / 1024:5.1f} КБ")
    print(f"Всего: {before / 1024:.1f} -> {after / 1024:.1f} КБ")


if __name__ == "__main__":
    main()
