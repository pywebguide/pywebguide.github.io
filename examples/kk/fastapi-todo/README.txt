FastAPI-дағы тапсырмалар тізімі — PyWeb Guide «FastAPI-дағы алғашқы API» бөлімінің коды (1–6 қадамдар)
https://pywebguide.github.io/kk/fastapi.html

REST API: GET /tasks, POST /tasks, GET /tasks/{task_id}, DELETE /tasks/{task_id}.
Тапсырмалар жадта сақталады және сервер қайта іске қосылғанда жоғалады.
Тексерілген: Python 3.13, FastAPI 0.163, Pydantic 2.14.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    fastapi dev main.py

macOS және Linux: дәл солай, бірақ ортаны жасағанда python орнына python3 жазыңыз,
ал оны қосу үшін source .venv/bin/activate пайдаланыңыз.

http://127.0.0.1:8000/docs мекенжайын ашыңыз — онда кез келген сұрауды Try it out батырмасымен жіберуге болады.
Тексеру: pytest -q
