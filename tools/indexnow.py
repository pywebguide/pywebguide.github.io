"""Сообщает поисковикам (Bing, Яндекс и др.) об изменённых страницах через IndexNow.

Запускается в .github/workflows/pages.yml после публикации:
    python tools/indexnow.py <старый коммит> <новый коммит>
Берёт изменённые .html из git diff, оставляет только адреса из sitemap.xml и отправляет
их одним запросом на api.indexnow.org. Ключ — файл <ключ>.txt в корне сайта (не секрет:
он и должен лежать на сайте, так поисковик проверяет, что запрос от владельца).

    python tools/indexnow.py --dry <старый> <новый>   — только показать адреса
"""
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "pywebguide.github.io"
SITE = f"https://{HOST}/"
ENDPOINT = "https://api.indexnow.org/indexnow"


def key():
    files = [p for p in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(files) != 1:
        sys.exit("indexnow: в корне должен быть ровно один файл <ключ>.txt")
    k = files[0].stem
    if files[0].read_text(encoding="utf-8").strip() != k:
        sys.exit(f"indexnow: {files[0].name} должен содержать сам ключ")
    return k


def sitemap_urls():
    return set(re.findall(r"<loc>([^<]+)</loc>", (ROOT / "sitemap.xml").read_text(encoding="utf-8")))


def url_for(rel):
    """index.html → /, kk/index.html → /kk/, kk/start.html → /kk/start.html"""
    if rel == "index.html":
        return SITE
    if rel.endswith("/index.html"):
        return SITE + rel[: -len("index.html")]
    return SITE + rel


def changed_urls(old, new):
    if not old or set(old) == {"0"}:
        return []  # первый пуш ветки: сравнивать не с чем
    out = subprocess.run(["git", "diff", "--name-only", old, new], cwd=ROOT,
                         capture_output=True, text=True)
    if out.returncode:
        print("indexnow: git diff не удался, пропускаю:", out.stderr.strip())
        return []
    known = sitemap_urls()
    urls = {url_for(rel) for rel in out.stdout.split() if rel.endswith(".html")}
    return sorted(urls & known)


def main(argv):
    dry = "--dry" in argv
    args = [a for a in argv if a != "--dry"]
    if len(args) != 2:
        sys.exit(__doc__)
    urls = changed_urls(*args)
    if not urls:
        print("indexnow: изменённых страниц нет")
        return
    print("indexnow:", len(urls), "адресов\n  " + "\n  ".join(urls))
    if dry:
        return
    k = key()
    body = json.dumps({"host": HOST, "key": k, "keyLocation": f"{SITE}{k}.txt",
                       "urlList": urls}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            print("indexnow: ответ", resp.status)
    except Exception as e:  # сбой поисковика не должен ронять публикацию
        print("indexnow: не удалось отправить:", e)


if __name__ == "__main__":
    main(sys.argv[1:])
