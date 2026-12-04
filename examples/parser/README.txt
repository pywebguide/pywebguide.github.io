Парсер каталога — код проекта «Парсер сайта: requests и Beautiful Soup» PyWeb Guide (шаги 1–7)
https://pywebguide.github.io/parser.html

download.py — проверка robots.txt и сохранение страницы в catalog.html,
first.py — первые поиски по сохранённой странице, parse.py — функции разбора каталога,
crawl.py — обход всех страниц каталога и таблица books.csv, report.py — отчёт по таблице,
test_parse.py — тесты без интернета.
Проверено: Python 3.13, requests 2.34, beautifulsoup4 4.15.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python download.py

macOS и Linux: то же самое, но python3 вместо python и source .venv/bin/activate
для включения окружения.

Порядок запуска: download.py, first.py, parse.py, crawl.py, report.py.
Тесты (интернет не нужен): pytest -q
