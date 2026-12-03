import requests

API = "http://127.0.0.1:8000"

response = requests.post(f"{API}/tasks", json={"title": "Нан сатып алу"}, timeout=10)
print(response.status_code, response.json())

response = requests.post(f"{API}/tasks", json={"title": "   "}, timeout=10)
print(response.status_code, response.json()["detail"][0]["msg"])

response = requests.get(f"{API}/tasks", timeout=10)
print(response.status_code, response.json())
