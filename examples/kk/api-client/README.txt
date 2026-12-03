API клиенті — PyWeb Guide «Сыртқы API: requests кітапханасы» жобасының коды (1–7-қадамдар)
https://pywebguide.github.io/kk/requests.html

tasks.py — сайттағы тапсырмалар файлына сұрау және қателерді өңдеу,
params.py — сұрау параметрлері, client.py және sync.py — өз API-іңізге сұраулар,
test_tasks.py — интернетсіз тесттер.
Тексерілген: Python 3.13, requests 2.34.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python tasks.py

macOS және Linux: дәл солай, бірақ python орнына python3, ортаны қосу үшін
source .venv/bin/activate.

client.py және sync.py «FastAPI-дағы API» жобасындағы API-ге жүгінеді
(https://pywebguide.github.io/kk/fastapi.html): оны екінші терминалда
fastapi dev main.py командасымен іске қосыңыз.

Тесттер (интернет керек емес): pytest -q
