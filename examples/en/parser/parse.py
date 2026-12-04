from urllib.parse import urljoin

from bs4 import BeautifulSoup


def to_number(text):
    return int(text.replace("₸", "").replace(" ", ""))


def parse_books(html):
    soup = BeautifulSoup(html, "html.parser")
    books = []
    for card in soup.select("article.book"):
        books.append({
            "title": card.select_one(".title").get_text(strip=True),
            "author": card.select_one(".author").get_text(strip=True),
            "price": to_number(card.select_one(".price").get_text()),
            "stars": int(card.select_one(".rating")["data-stars"]),
            "in_stock": card.select_one(".stock.in") is not None,
        })
    return books


def next_page(html, url):
    link = BeautifulSoup(html, "html.parser").select_one("a.next")
    if link is None:
        return None
    return urljoin(url, link["href"])


if __name__ == "__main__":
    with open("catalog.html", encoding="utf-8") as file:
        html = file.read()
    for book in parse_books(html):
        stock = "in stock" if book["in_stock"] else "out of stock"
        print(f"{book['title']} — {book['price']} ₸, {book['stars']} of 5, {stock}")
    print("Next:", next_page(html, "https://pywebguide.github.io/assets/demo/en/books.html"))
