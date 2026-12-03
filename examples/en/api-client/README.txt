An API client — code of the PyWeb Guide "External APIs: the requests library" project (steps 1–7)
https://pywebguide.github.io/en/requests.html

tasks.py — a request to the tasks file on the site and error handling,
params.py — query parameters, client.py and sync.py — requests to your own API,
test_tasks.py — tests without the internet.
Checked with: Python 3.13, requests 2.34.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python tasks.py

macOS and Linux: the same, but python3 instead of python and source .venv/bin/activate
to turn the environment on.

client.py and sync.py call the API from the "API with FastAPI" project
(https://pywebguide.github.io/en/fastapi.html): start it in a second terminal
with fastapi dev main.py.

Tests (no internet needed): pytest -q
