To-do list with Flask — full code of the PyWeb Guide first project (steps 1–6)
https://pywebguide.github.io/en/project.html#flask

Tested with: Python 3.13, Flask 3.1.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    flask --app app run --debug

macOS and Linux:
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    flask --app app run --debug

Open http://127.0.0.1:5000/. Tasks are stored in the tasks.db file next to app.py.
Tests: python -m unittest test_app
