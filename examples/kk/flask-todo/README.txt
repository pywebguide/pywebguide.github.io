Flask-тағы тапсырмалар тізімі — PyWeb Guide алғашқы жобасының толық коды (1–6 қадамдар)
https://pywebguide.github.io/kk/project.html#flask

Тексерілген: Python 3.13, Flask 3.1.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    flask --app app run --debug

macOS және Linux:
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    flask --app app run --debug

http://127.0.0.1:5000/ мекенжайын ашыңыз. Тапсырмалар app.py жанындағы tasks.db файлында сақталады.
Тексеру: python -m unittest test_app
