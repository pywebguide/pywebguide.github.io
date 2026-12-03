Клиент для API — код проекта «Чужие API: библиотека requests» PyWeb Guide (шаги 1–7)
https://pywebguide.github.io/requests.html

tasks.py — запрос к файлу с задачами на сайте и обработка ошибок,
params.py — параметры запроса, client.py и sync.py — запросы к своему API,
test_tasks.py — тесты без интернета.
Проверено: Python 3.13, requests 2.34.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python tasks.py

macOS и Linux: то же самое, но python3 вместо python и source .venv/bin/activate
для включения окружения.

client.py и sync.py обращаются к API из проекта «API на FastAPI»
(https://pywebguide.github.io/fastapi.html): запустите его во втором терминале
командой fastapi dev main.py.

Тесты (интернет не нужен): pytest -q
