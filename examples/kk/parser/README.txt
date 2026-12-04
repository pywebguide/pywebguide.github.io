Каталог парсері — PyWeb Guide «Сайт парсері: requests және Beautiful Soup» жобасының коды (1–7-қадамдар)
https://pywebguide.github.io/kk/parser.html

download.py — robots.txt тексеріп, бетті catalog.html файлына сақтайды,
first.py — сақталған беттен алғашқы іздеу, parse.py — каталогты талдайтын функциялар,
crawl.py — каталогтың барлық беттерін аралап, books.csv кестесін жазады, report.py — кесте бойынша есеп,
test_parse.py — интернетсіз тесттер.
Тексерілген: Python 3.13, requests 2.34, beautifulsoup4 4.15.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python download.py

macOS және Linux: дәл солай, бірақ python орнына python3, ортаны қосу үшін
source .venv/bin/activate.

Іске қосу реті: download.py, first.py, parse.py, crawl.py, report.py.
Тесттер (интернет керек емес): pytest -q
