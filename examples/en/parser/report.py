import csv

with open("books.csv", encoding="utf-8-sig") as file:
    books = list(csv.DictReader(file))

in_stock = [book for book in books if book["in_stock"] == "True"]
print(f"In stock: {len(in_stock)} of {len(books)}")

cheapest = min(in_stock, key=lambda book: int(book["price"]))
print(f"Cheapest in stock: {cheapest['title']}, {cheapest['price']} ₸")

best = [book["title"] for book in books if book["stars"] == "5"]
print("Rated 5 of 5:", ", ".join(best))

average = sum(int(book["price"]) for book in books) / len(books)
print(f"Average price: {average:.0f} ₸")
