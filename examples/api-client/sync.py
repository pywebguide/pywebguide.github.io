import requests

from tasks import get_json

SOURCE = "https://pywebguide.github.io/assets/data/tasks.json"
API = "http://127.0.0.1:8000"


def main():
    source = get_json(SOURCE)
    before = get_json(f"{API}/tasks")
    if source is None or before is None:
        return
    added = 0
    for task in source:
        if task["done"]:
            continue
        response = requests.post(f"{API}/tasks", json={"title": task["title"]}, timeout=10)
        if response.status_code == 201:
            added += 1
            print("Добавлена:", response.json()["title"])
        else:
            print("Не добавлена:", task["title"], response.status_code)
    after = get_json(f"{API}/tasks")
    print(f"Перенесено задач: {added}. В API было {len(before)}, стало {len(after)}")


if __name__ == "__main__":
    main()
