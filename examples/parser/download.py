from urllib.robotparser import RobotFileParser

import requests

SITE = "https://pywebguide.github.io"
URL = f"{SITE}/assets/demo/books.html"

rules = RobotFileParser()
rules.parse(requests.get(f"{SITE}/robots.txt", timeout=10).text.splitlines())
print("Можно скачивать каталог:", rules.can_fetch("*", URL))
print("Можно скачивать /tools/:", rules.can_fetch("*", f"{SITE}/tools/"))

response = requests.get(URL, timeout=10)
response.raise_for_status()
with open("catalog.html", "w", encoding="utf-8") as file:
    file.write(response.text)
print("Сохранено в catalog.html, символов:", len(response.text))
