from bs4 import BeautifulSoup

with open("catalog.html", encoding="utf-8") as file:
    soup = BeautifulSoup(file.read(), "html.parser")

print(soup.title.string)
print(soup.find("h1").get_text())
books = soup.find_all("article", class_="book")
print("Books on the page:", len(books))
first = books[0]
print(first.find("h3").get_text())
print(first.find("p", class_="price").get_text())
print(first.find("p", class_="rating")["data-stars"])
