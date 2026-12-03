import requests

response = requests.get(
    "https://pywebguide.github.io/assets/data/tasks.en.json",
    params={"city": "Kraków", "page": 2},
    timeout=10,
)
print(response.status_code)
print(response.url)
