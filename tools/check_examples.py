"""Проверка примеров кода: блоки data-run запускаются, остальные блоки *.py проверяются на синтаксис.

Проверяются и переводы kk/, en/: код в них переведён (tools/i18n/code-<язык>.json) и тоже должен работать.
"""
import ast
import subprocess
import sys
import tempfile
import textwrap
from html.parser import HTMLParser
from pathlib import Path

from codeblocks import read

ROOT = Path(__file__).resolve().parent.parent
NOT_PYTHON = ("Терминал", "PowerShell", ".env", ".html", "SQL", "JSON", ".gitignore", "requirements", "JavaScript", ".js", "HTTP", ".md",
              "Как должно получиться", "Terminal", "How it should look", "Қалай шығуы керек")


def main():
    failed = checked = ran = 0
    for path in sorted(ROOT.glob("*.html")) + sorted(ROOT.glob("kk/*.html")) + sorted(ROOT.glob("en/*.html")):
        name = path.relative_to(ROOT).as_posix()
        for block in read(path):
            label = block["label"].strip()
            if block.get("lang") in ("js", "page"):
                # JavaScript-примеры запускает в браузере tools/check_js.cjs
                continue
            if block.get("lang") == "html":
                # HTML-пример показывается в окне предпросмотра: он должен разбираться без ошибок
                checked += 1
                try:
                    HTMLParser().feed(block["code"])
                except Exception as error:  # разбор HTML не должен падать ни на каком примере
                    failed += 1
                    print(f"ОШИБКА разбора HTML {name} «{label}»: {error}")
            elif block["run"]:
                ran += 1
                with tempfile.TemporaryDirectory() as folder:
                    result = subprocess.run([sys.executable, "-c", block["code"]], cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
                if result.returncode:
                    failed += 1
                    print(f"ОШИБКА запуска {name} «{label}»:\n{result.stderr[-600:]}")
            elif label.endswith(".py") or "WSGI" in label or not any(mark in label for mark in NOT_PYTHON):
                checked += 1
                try:
                    ast.parse(textwrap.dedent(block["code"]))
                except SyntaxError as error:
                    failed += 1
                    print(f"ОШИБКА синтаксиса {name} «{label}»: {error}")
    print(f"Запущено: {ran}, проверено на синтаксис: {checked}, ошибок: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
