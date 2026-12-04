"""Проверка страницы parser.html (проект «Парсер сайта»): шаги проходятся по порядку, вывод совпадает со страницей.

Порядок тот же, что в tools/check_requests.py: файлы шагов (download.py, first.py, parse.py, crawl.py, report.py,
test_parse.py) записываются в пустую папку, а каждый <pre class="step-output" data-check="run|file|pytest">
сверяется с настоящим выводом. Запросы к https://pywebguide.github.io/ получают файлы этого репозитория:
учебный магазин assets/demo/books.html и books-2.html (en/ и kk/ — свои) и robots.txt.
В конце файлы сверяются с examples/parser. Нужны requests, beautifulsoup4 и pytest из tools/requirements.txt.

    python tools/check_parser.py           # проверить parser.html
    python tools/check_parser.py --show    # напечатать настоящий вывод для каждого data-check
    python tools/check_parser.py en        # en/parser.html и examples/en/parser
"""
import sys

from check_requests import LANG, ROOT, check

PAGE = ROOT / LANG / "parser.html"
FINAL = ROOT / "examples" / LANG / "parser"
FILES = ("download.py", "first.py", "parse.py", "crawl.py", "report.py", "test_parse.py")

if __name__ == "__main__":
    sys.exit(check(PAGE, "parser", FINAL, FILES))
