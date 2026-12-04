import csv
import time

import requests

from parse import next_page, parse_books

HEADERS = {"User-Agent": "pywebguide-lesson-parser"}

url = "https://pywebguide.github.io/assets/demo/kk/books.html"
books = []
while url:
    response = requests.get(url, headers=HEADERS, timeout=10)
    response.raise_for_status()
    found = parse_books(response.text)
    print(url.rsplit("/", 1)[1], "— кітаптар:", len(found))
    books.extend(found)
    url = next_page(response.text, url)
    if url:
        time.sleep(1)

with open("books.csv", "w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=["title", "author", "price", "stars", "in_stock"])
    writer.writeheader()
    writer.writerows(books)
print("Барлық кітап:", len(books), "— books.csv файлына сақталды")
