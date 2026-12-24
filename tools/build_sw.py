"""Версия кэша и список предзагрузки для sw.js.

Версия — хеш всех файлов сайта и кода самого sw.js: изменили страницу, стиль, скрипт или логику
service worker — версия другая, браузер ставит новый worker, и он удаляет кэш прошлой версии
(открытые страницы переносит в кэш visited-v1).

Первый визит сохраняет только оболочку (SHELL) и лёгкие страницы языка открытой вкладки (PAGES):
тяжёлые уроки и служебные страницы попадают в кэш при первом открытии, страницы другого языка —
после перехода на него.

Для каждого файла предзагрузки пишется ещё и короткий хеш (REVISIONS): после обновления сайта
новый service worker берёт из старого кэша файлы с тем же хешем и скачивает только изменённые.

    python tools/build_sw.py           # вписать VERSION, SHELL, PAGES и REVISIONS в sw.js
    python tools/build_sw.py --check   # проверить, что sw.js актуален и предзагрузка в бюджете (для CI)
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# .venv и venv — локальное окружение Python рядом с проектом: на сайт не попадает, а в нём сотни HTML-файлов Django
SKIP_DIRS = {".git", ".github", "tools", "docs", "drafts", "examples", "pagefind", "node_modules", "__pycache__", ".venv", "venv", ".ai-handoff", "course"}
# Не публикуются (см. .github/workflows/pages.yml): их правка не должна менять версию кэша
SKIP_FILES = {"sw.js", "README.txt", "README.md", "LICENSE", "CLAUDE.md", "AGENTS.md", ".gitignore", ".gitattributes"}
LANGS = ("ru", "kk", "en")

# Оболочка: без неё не работают уже открытые страницы. Картинки, шрифты и assets/checker.py (нужен только
# задачам) кэшируются при первом показе. assets/i18n.js нужен только страницам kk/ и en/
SHELL = ["styles.css", "script.js", "features.js", "assets/icon.svg", "assets/icon-192.png", "manifest.webmanifest"]
LANG_SHELL = {"ru": [], "kk": ["assets/i18n.js"], "en": ["assets/i18n.js"]}
# Страницы тяжелее этого (уроки «Python с нуля», практика, проекты…) и служебные сохраняются при первом
# открытии. Главная языка предзагружается всегда: с неё начинают и на неё ведёт страница «Нет сети»
HEAVY_BYTES = 35 * 1024
LAZY = {"privacy.html", "terms.html", "contacts.html"}
# Уроки и тесты курса для школы: 40 с лишним страниц, каждая сохраняется при первом открытии
LAZY_PREFIX = "school-"
# Первый визит: оболочка + страницы одного языка, не больше стольких адресов
BUDGET = 30


def site_files():
    names = []
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT)
        if path.is_file() and not (set(rel.parts) & SKIP_DIRS) and rel.as_posix() not in SKIP_FILES:
            names.append(rel.as_posix())
    # Сортируем строки, а не пути: пути Windows сравниваются без учёта регистра, и версия
    # получалась бы разной на компьютере автора и в CI на Linux
    return sorted(names)


def read_lf(rel):
    # Без CR: на Windows git отдаёт файлы с CRLF, в CI на Linux — с LF, а хеши и размеры должны совпадать
    return (ROOT / rel).read_bytes().replace(b"\r\n", b"\n")


def file_hash(rel):
    return hashlib.sha256(read_lf(rel)).hexdigest()[:10]


def is_page(rel):
    # Страницы «не найдено» (404.html, en/404.html, kk/404.html) не кэшируются: их отдаёт сервер на любой адрес.
    # Файлы подтверждения прав в Google и Яндексе не нужны без сети
    name = rel.rsplit("/", 1)[-1]
    return rel.endswith(".html") and name != "404.html" and not re.match(r"(google[0-9a-f]+|yandex_[0-9a-f]+)\.html$", name)


def pages():
    """Лёгкие страницы каждого языка: адрес главной — папка (/, /kk/), как в canonical.

    Набор страниц один на все языки и считается по русским страницам: английский текст короче,
    казахский длиннее, и по своему размеру у каждого языка получился бы свой курс офлайн."""
    files = set(site_files())
    light = sorted(rel for rel in files if is_page(rel) and "/" not in rel
                   and (rel == "index.html" or (rel not in LAZY and not rel.startswith(LAZY_PREFIX) and len(read_lf(rel)) <= HEAVY_BYTES)))
    out = {}
    for lang in LANGS:
        folder = "" if lang == "ru" else lang + "/"
        out[lang] = sorted("/" + folder + ("" if name == "index.html" else name)
                           for name in light if folder + name in files)
    return out


def url_file(url):
    return url.lstrip("/") + "index.html" if url.endswith("/") else url.lstrip("/")


# Строки, которые вписывает эта программа: в хеш кода sw.js они не входят
GENERATED = re.compile(r"^const (?:VERSION|SHELL|PAGES|REVISIONS) = .*$", re.M)


def build():
    digest = hashlib.sha256()
    for rel in site_files():
        digest.update(rel.encode())
        digest.update(read_lf(rel))
    text = (ROOT / "sw.js").read_text(encoding="utf-8")
    digest.update(GENERATED.sub("", text).encode())
    by_lang = pages()
    shell = ["/" + rel for rel in SHELL]
    page_lists = {lang: ["/" + rel for rel in LANG_SHELL[lang]] + by_lang[lang] for lang in LANGS}
    urls = shell + [url for lang in LANGS for url in page_lists[lang]]
    revisions = {url: file_hash(url_file(url)) for url in dict.fromkeys(urls)}
    text = re.sub(r'^const VERSION = "[^"]*";', f'const VERSION = "pyweb-{digest.hexdigest()[:10]}";', text, count=1, flags=re.M)
    text = re.sub(r"^const SHELL = .*;$", "const SHELL = " + json.dumps(shell, ensure_ascii=False) + ";", text, count=1, flags=re.M)
    text = re.sub(r"^const PAGES = .*;$", "const PAGES = " + json.dumps(page_lists, ensure_ascii=False) + ";", text, count=1, flags=re.M)
    text = re.sub(r"^const REVISIONS = .*;$", "const REVISIONS = " + json.dumps(revisions, ensure_ascii=False) + ";", text, count=1, flags=re.M)
    sizes = {lang: len(shell) + len(urls) for lang, urls in page_lists.items()}
    return text, sizes


def main():
    new, sizes = build()
    over = {lang: n for lang, n in sizes.items() if n > BUDGET}
    if over:
        print(f"Предзагрузка больше бюджета {BUDGET} адресов: {over}. Понизьте порог HEAVY_BYTES или добавьте страницы в LAZY")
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
