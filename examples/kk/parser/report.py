import csv

with open("books.csv", encoding="utf-8-sig") as file:
    books = list(csv.DictReader(file))

in_stock = [book for book in books if book["in_stock"] == "True"]
print(f"Қоймада бар: {len(books)} кітаптың {len(in_stock)}")

cheapest = min(in_stock, key=lambda book: int(book["price"]))
print(f"Қоймадағы ең арзаны: {cheapest['title']}, {cheapest['price']} ₸")

best = [book["title"] for book in books if book["stars"] == "5"]
print("Бағасы 5/5:", ", ".join(best))

average = sum(int(book["price"]) for book in books) / len(books)
print(f"Орташа баға: {average:.0f} ₸")
