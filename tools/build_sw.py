"""Версия кэша и список предзагрузки для sw.js.

Версия — хеш всех файлов сайта и кода самого sw.js: изменили страницу, стиль, скрипт или логику
service worker — версия другая, браузер ставит новый worker, и он удаляет кэш прошлой версии
(открытые страницы переносит в кэш visited-v1).

    python tools/build_sw.py           # вписать VERSION, SHELL и PAGES в sw.js
    python tools/build_sw.py --check   # проверить, что sw.js актуален и предзагрузка в бюджете (для CI)
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".github", "tools", "docs", "examples", "pagefind", "node_modules", "__pycache__"}
# Не публикуются (см. .github/workflows/pages.yml): их правка не должна менять версию кэша
SKIP_FILES = {"sw.js", "README.txt", ".gitignore", ".gitattributes"}
LANGS = ("ru", "kk", "en")

# Оболочка: без неё не работают уже открытые страницы. Картинки, шрифты и assets/checker.py (нужен только
# задачам) кэшируются при первом показе. assets/i18n.js нужен только страницам kk/ и en/
SHELL = ["styles.css", "script.js", "features.js", "assets/icon.svg", "manifest.webmanifest"]
LANG_SHELL = {"ru": [], "kk": ["assets/i18n.js"], "en": ["assets/i18n.js"]}
# Страницы тяжелее этого (start, practice, project…) и служебные сохраняются при первом открытии
HEAVY_BYTES = 50 * 1024
LAZY = {"privacy.html", "terms.html", "contacts.html"}
# Первый визит: оболочка + страницы одного языка, не больше стольких адресов
BUDGET = 25


def site_files():
    names = []
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT)
        if path.is_file() and not (set(rel.parts) & SKIP_DIRS) and rel.as_posix() not in SKIP_FILES:
            names.append(rel.as_posix())
    # Сортируем строки, а не пути: пути Windows сравниваются без учёта регистра, и версия
    # получалась бы разной на компьютере автора и в CI на Linux
    return sorted(names)


def is_page(rel):
    # Страницы «не найдено» (404.html, en/404.html, kk/404.html) не кэшируются: их отдаёт сервер на любой адрес.
    # Файлы подтверждения прав в Google и Яндексе не нужны без сети
    name = rel.rsplit("/", 1)[-1]
    return rel.endswith(".html") and name != "404.html" and not re.match(r"(google[0-9a-f]+|yandex_[0-9a-f]+)\.html$", name)


def pages():
    """Лёгкие страницы каждого языка: адрес главной — папка (/, /kk/), как в canonical."""
    out = {}
    for lang in LANGS:
        folder = "" if lang == "ru" else lang + "/"
        found = []
        for rel in site_files():
            if not is_page(rel) or not rel.startswith(folder) or "/" in rel[len(folder):]:
                continue
            name = rel[len(folder):]
            # Размер без CR: на Windows git отдаёт файлы с CRLF, в CI — с LF, а список должен совпадать
            if name in LAZY or len((ROOT / rel).read_bytes().replace(b"\r\n", b"\n")) > HEAVY_BYTES:
                continue
            found.append("/" + folder + ("" if name == "index.html" else name))
        out[lang] = sorted(found)
    return out


# Строки, которые вписывает эта программа: в хеш кода sw.js они не входят
GENERATED = re.compile(r'^const (?:VERSION|SHELL|PAGES) = .*$', re.M)


def build():
    digest = hashlib.sha256()
    for rel in site_files():
        digest.update(rel.encode())
        digest.update((ROOT / rel).read_bytes().replace(b"\r\n", b"\n"))
    text = (ROOT / "sw.js").read_text(encoding="utf-8")
    digest.update(GENERATED.sub("", text).encode())
    by_lang = pages()
    shell = ["/" + rel for rel in SHELL]
    page_lists = {lang: ["/" + rel for rel in LANG_SHELL[lang]] + by_lang[lang] for lang in LANGS}
    text = re.sub(r'^const VERSION = "[^"]*";', f'const VERSION = "pyweb-{digest.hexdigest()[:10]}";', text, count=1, flags=re.M)
    text = re.sub(r"^const SHELL = .*;$", "const SHELL = " + json.dumps(shell, ensure_ascii=False) + ";", text, count=1, flags=re.M)
    text = re.sub(r"^const PAGES = .*;$", "const PAGES = " + json.dumps(page_lists, ensure_ascii=False) + ";", text, count=1, flags=re.M)
    sizes = {lang: len(shell) + len(urls) for lang, urls in page_lists.items()}
    return text, sizes


def main():
    new, sizes = build()
    over = {lang: n for lang, n in sizes.items() if n > BUDGET}
    if over:
        print(f"Предзагрузка больше бюджета {BUDGET} адресов: {over}. Поднимите порог HEAVY_BYTES или добавьте страницы в LAZY")
        sys.exit(1)
    current = (ROOT / "sw.js").read_text(encoding="utf-8")
    if "--check" in sys.argv:
        if new != current:
            print("sw.js устарел: запустите python tools/build_sw.py")
            sys.exit(1)
        print(f"sw.js актуален, предзагрузка (адресов): {sizes}")
        return
    (ROOT / "sw.js").write_text(new, encoding="utf-8", newline="\n")
    print(re.search(r'const VERSION = "([^"]*)"', new).group(1), "предзагрузка (адресов):", sizes)


if __name__ == "__main__":
    main()
