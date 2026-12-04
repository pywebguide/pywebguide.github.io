"""Проверка страницы requests.html: шаги проходятся по порядку, а вывод совпадает с «Ожидаемым результатом».

Проект начинается с пустой папки api-client. Для каждого шага блоки с именами файлов (tasks.py, params.py,
client.py, sync.py, test_tasks.py) записываются в папку, затем каждый <pre class="step-output" data-check="…">
сверяется с настоящим выводом:
  run    — python data-file. Запросы к https://pywebguide.github.io/ получают файлы из этого репозитория
           (так отвечает GitHub Pages: файл — код 200, нет файла — 404), адреса *.invalid не существуют.
           data-server="on" — перед запуском работает API из проекта «API на FastAPI»
           (examples/<язык>/fastapi-todo/main.py, uvicorn на 127.0.0.1:8000; запущенный раз, он работает
           до следующего data-server="off", поэтому данные между шагами сохраняются). data-server="off" — API выключен;
  file   — содержимое файла data-file, который создала программа на предыдущих шагах;
  pytest — вывод pytest -q (время не сравнивается).
Тот же порядок проверки использует tools/check_parser.py (страница parser.html).
В конце файлы сверяются с examples/api-client. Код выхода 1 при расхождениях.
Нужны requests, fastapi[standard] и pytest из tools/requirements.txt; порт 8000 должен быть свободен.

    python tools/check_requests.py           # проверить requests.html
    python tools/check_requests.py --show    # напечатать настоящий вывод для каждого data-check
    python tools/check_requests.py en        # en/requests.html и examples/en/api-client
"""
import html
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANG = next((arg for arg in sys.argv[1:] if arg in ("kk", "en")), "")
PAGE = ROOT / LANG / "requests.html"
FINAL = ROOT / "examples" / LANG / "api-client"
API_APP = ROOT / "examples" / LANG / "fastapi-todo" / "main.py"
FILES = ("tasks.py", "params.py", "client.py", "sync.py", "test_tasks.py")
PORT = 8000

# Вместо интернета: сайт отвечает файлами репозитория, остальные адреса — как настоящие
FAKEWEB = r'''
import io
from pathlib import Path
from urllib.parse import urlsplit

import requests
from requests.adapters import HTTPAdapter
from requests.structures import CaseInsensitiveDict

ROOT = Path(ROOT_PATH)
real_send = HTTPAdapter.send


def send(self, request, **kwargs):
    url = urlsplit(request.url)
    if url.hostname == "pywebguide.github.io":
        path = ROOT / url.path.lstrip("/")
        found = path.is_file() and ".git" not in path.parts
        body = path.read_bytes() if found else b"<!DOCTYPE html><title>404</title>"
        response = requests.Response()
        response.status_code, response.reason = (200, "OK") if found else (404, "Not Found")
        kind = {".json": "application/json", ".txt": "text/plain"}.get(path.suffix, "text/html") if found else "text/html"
        response.headers = CaseInsensitiveDict({"Content-Type": kind + "; charset=utf-8", "Content-Length": str(len(body))})
        response.raw = io.BytesIO(body)
        response.encoding = "utf-8"
        response.url = request.url
        response.request = request
        response.connection = self
        return response
    if url.hostname and url.hostname.endswith(".invalid"):
        raise requests.ConnectionError(f"Failed to resolve '{url.hostname}'", request=request)
    return real_send(self, request, **kwargs)


HTTPAdapter.send = send
'''

RUN = "import sys, runpy; sys.path.insert(0, sys.argv[2]); import fakeweb; sys.argv = sys.argv[1:2]; runpy.run_path(sys.argv[0], run_name='__main__')"


def env():
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1"}
    environment["NO_PROXY"] = environment["no_proxy"] = "127.0.0.1,localhost"
    return environment


def steps(page_path=PAGE, key="requests"):
    page = page_path.read_text(encoding="utf-8")
    start = page.index(f'data-progress-list="{key}"')
    part = page[start:page.index("</ol>", start)]
    result = []
    for number, body in enumerate(re.split(r'(?=<li class="project-step)', part)[1:], 1):
        codes = [(label.strip(), html.unescape(code) + "\n") for label, code in
                 re.findall(r'<div class="code-head">\s*<span>([^<]+)</span>.*?<pre><code>(.*?)</code></pre>', body, flags=re.S)]
        outputs = [(dict((k, html.unescape(v)) for k, v in re.findall(r'\s([\w-]+)="([^"]*)"', attrs)), html.unescape(text))
                   for attrs, text in re.findall(r'<pre class="step-output"([^>]*)>(.*?)</pre>', body, flags=re.S)]
        result.append((number, codes, [(a, t) for a, t in outputs if "data-check" in a]))
    return result


def norm(text):
    lines = [line.rstrip() for line in text.strip("\n").splitlines()]
    return [re.sub(r" in [\d.]+s$", " in …s", line) for line in lines if line]


def port_busy():
    with socket.socket() as sock:
        return sock.connect_ex(("127.0.0.1", PORT)) == 0


class Server:
    """API из проекта «API на FastAPI» на 127.0.0.1:8000."""

    def __init__(self, folder):
        self.folder = folder
        self.process = None

    def on(self):
        if self.process:
            return
        if port_busy():
            raise SystemExit(f"Порт {PORT} занят: остановите программу на нём и запустите проверку снова")
        (self.folder / "main.py").write_text(API_APP.read_text(encoding="utf-8"), encoding="utf-8")
        self.process = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT)], cwd=self.folder,
                                        env=env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            if port_busy():
                return
            time.sleep(0.1)
        raise SystemExit("API не запустился за 10 секунд")

    def off(self):
        if self.process:
            self.process.terminate()
            self.process.wait(10)
            self.process = None


def run(args, folder):
    result = subprocess.run([sys.executable, *args], cwd=folder, env=env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", timeout=120)
    return result.stdout


def check(page=PAGE, key="requests", final=FINAL, files=FILES):
    """Проходит шаги страницы page (список data-progress-list=key) и сверяет файлы с папкой final."""
    show = "--show" in sys.argv
    errors = []
    all_steps = steps(page, key)
    with tempfile.TemporaryDirectory() as tmp:
        folder, fake, api = Path(tmp) / final.name, Path(tmp) / "fake", Path(tmp) / "fastapi-todo"
        for path in (folder, fake, api):
            path.mkdir()
        (fake / "fakeweb.py").write_text(FAKEWEB.replace("ROOT_PATH", repr(str(ROOT))), encoding="utf-8")
        server = Server(api)
        try:
            for number, codes, outputs in all_steps:
                for label, code in codes:
                    if label in files:
                        (folder / label).write_text(code, encoding="utf-8", newline="\n")
                for attrs, expected in outputs:
                    kind = attrs["data-check"]
                    if kind == "run":
                        if attrs.get("data-server") == "on":
                            server.on()
                        elif attrs.get("data-server") == "off":
                            server.off()
                        label = "python " + attrs["data-file"]
                        actual = run(["-c", RUN, attrs["data-file"], str(fake)], folder)
                    elif kind == "file":
                        label = attrs["data-file"]
                        path = folder / label
                        actual = path.read_text(encoding="utf-8-sig") if path.exists() else f"(нет файла {label})"
                    elif kind == "pytest":
                        label = "pytest -q"
                        actual = run(["-m", "pytest", "-q", "-p", "no:cacheprovider"], folder)
                    else:
                        errors.append(f"шаг {number}: неизвестная проверка data-check=\"{kind}\"")
                        continue
                    if show:
                        print(f"--- шаг {number} [{label}]\n{actual}")
                    if norm(expected) != norm(actual):
                        errors.append(f"шаг {number} [{label}]: вывод расходится со страницей.\nНа странице:\n{expected}\nНа самом деле:\n{actual}")
        finally:
            server.off()
        for name in files:
            mine = (folder / name).read_text(encoding="utf-8")
            if mine != (final / name).read_text(encoding="utf-8").replace("\r\n", "\n"):
                errors.append(f"{final.relative_to(ROOT).as_posix()}/{name} не совпадает с кодом после последнего шага")

    for error in errors:
        print("ОШИБКА", error, "\n")
    checked = sum(len(o) for *_, o in all_steps)
    print(f"Шагов: {len(all_steps)}, проверено блоков «Ожидаемый результат»: {checked}, ошибок: {len(errors)}")
    return 1 if errors else 0


def main():
    return check()


if __name__ == "__main__":
    sys.exit(main())
