import requests

response = requests.get(
    "https://pywebguide.github.io/assets/data/tasks.kk.json",
    params={"city": "Алматы", "page": 2},
    timeout=10,
)
print(response.status_code)
print(response.url)
