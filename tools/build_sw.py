"""Версия кэша и список предзагрузки для sw.js.

Версия — хеш всех файлов сайта: изменили страницу, стиль или скрипт — версия другая,
браузер ставит новый service worker, и он удаляет кэш прошлой версии.

Для каждого файла предзагрузки пишется ещё и короткий хеш (REVISIONS): после обновления сайта
новый service worker берёт из старого кэша файлы с тем же хешем и скачивает только изменённые.

    python tools/build_sw.py           # вписать VERSION, PRECACHE и REVISIONS в sw.js
    python tools/build_sw.py --check   # проверить, что sw.js актуален (для CI)
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# .venv и venv — локальное окружение Python рядом с проектом: на сайт не попадает, а в нём сотни HTML-файлов Django
SKIP_DIRS = {".git", ".github", "tools", "docs", "drafts", "examples", "pagefind", "node_modules", "__pycache__", ".venv", "venv"}
# Не публикуются (см. .github/workflows/pages.yml): их правка не должна менять версию кэша
SKIP_FILES = {"sw.js", "README.txt", "README.md", "LICENSE", "CLAUDE.md", ".gitignore", ".gitattributes"}

# Предзагрузка: всё, без чего не работают уже открытые страницы. Картинки и шрифты кэшируются при первом показе
CORE = ["styles.css", "script.js", "features.js", "assets/i18n.js", "assets/checker.py",
        "assets/icon.svg", "assets/icon-192.png", "manifest.webmanifest"]


def site_files():
    names = []
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT)
        if path.is_file() and not (set(rel.parts) & SKIP_DIRS) and rel.as_posix() not in SKIP_FILES:
            names.append(rel.as_posix())
    # Сортируем строки, а не пути: пути Windows сравниваются без учёта регистра, и версия
    # получалась бы разной на компьютере автора и в CI на Linux
    return sorted(names)


def file_hash(rel):
    return hashlib.sha256((ROOT / rel).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:10]


def build():
    digest = hashlib.sha256()
    for rel in site_files():
        digest.update(rel.encode())
        digest.update((ROOT / rel).read_bytes().replace(b"\r\n", b"\n"))
    # Страницы «не найдено» (404.html, en/404.html, kk/404.html) не кэшируются: их отдаёт сервер на любой адрес
    # Файлы подтверждения прав в Google и Яндексе не нужны без сети
    pages = [rel for rel in site_files() if rel.endswith(".html") and rel.rsplit("/", 1)[-1] != "404.html"
             and not re.match(r"(google[0-9a-f]+|yandex_[0-9a-f]+)\.html$", rel)]
    precache = ["/", "/kk/", "/en/"] + ["/" + rel for rel in pages] + ["/" + rel for rel in CORE]
    files = {"/": "index.html", "/kk/": "kk/index.html", "/en/": "en/index.html"}
    revisions = {url: file_hash(files.get(url, url.lstrip("/"))) for url in precache}
    text = (ROOT / "sw.js").read_text(encoding="utf-8")
    text = re.sub(r'const VERSION = "[^"]*";', f'const VERSION = "pyweb-{digest.hexdigest()[:10]}";', text, count=1)
    text = re.sub(r"const PRECACHE = \[.*?\];", "const PRECACHE = " + json.dumps(precache, ensure_ascii=False) + ";", text, count=1, flags=re.S)
    text = re.sub(r"const REVISIONS = \{.*?\};", "const REVISIONS = " + json.dumps(revisions, ensure_ascii=False) + ";", text, count=1, flags=re.S)
    return text


def main():
    new = build()
    current = (ROOT / "sw.js").read_text(encoding="utf-8")
    if "--check" in sys.argv:
        if new != current:
            print("sw.js устарел: запустите python tools/build_sw.py")
            sys.exit(1)
        print("sw.js актуален")
        return
    (ROOT / "sw.js").write_text(new, encoding="utf-8", newline="\n")
    print(re.search(r'const VERSION = "([^"]*)"', new).group(1))


if __name__ == "__main__":
    main()
