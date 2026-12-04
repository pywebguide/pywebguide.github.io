A catalogue scraper — code of the PyWeb Guide "Web scraper: requests and Beautiful Soup" project (steps 1–7)
https://pywebguide.github.io/en/parser.html

download.py — checks robots.txt and saves the page to catalog.html,
first.py — first searches in the saved page, parse.py — functions that parse the catalogue,
crawl.py — goes through all catalogue pages and writes books.csv, report.py — a report from the table,
test_parse.py — tests without the internet.
Checked with: Python 3.13, requests 2.34, beautifulsoup4 4.15.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python download.py

macOS and Linux: the same, but python3 instead of python and source .venv/bin/activate
to turn the environment on.

Run order: download.py, first.py, parse.py, crawl.py, report.py.
Tests (no internet needed): pytest -q
