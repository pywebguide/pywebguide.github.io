from parse import next_page, parse_books, to_number

PAGE = """
<article class="book">
  <h3 class="title"> Тестовая книга </h3>
  <p class="author">Автор</p>
  <p class="price">1 200 ₸</p>
  <p class="rating" data-stars="4">★★★★☆</p>
  <p class="stock out">Нет в наличии</p>
</article>
<a class="next" href="books-2.html">Дальше</a>
"""


def test_to_number():
    assert to_number("12 500 ₸") == 12500


def test_parse_books():
    assert parse_books(PAGE) == [
        {"title": "Тестовая книга", "author": "Автор", "price": 1200, "stars": 4, "in_stock": False},
    ]


def test_next_page():
    assert next_page(PAGE, "https://example.com/shop/books.html") == "https://example.com/shop/books-2.html"
    assert next_page("<p>Последняя страница</p>", "https://example.com/shop/books-2.html") is None
