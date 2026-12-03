Істер тізімінің Telegram-боты — PyWeb Guide «Telegram-бот» жобасының коды (1–7-қадамдар)
https://pywebguide.github.io/kk/telegram-bot.html

Командалар: /start, /add іс, /list, /done нөмір. Істер tasks.json файлына сақталады.
Тексерілген: Python 3.13, aiogram 3.34.

Бот токенін Telegram-дағы @BotFather-ден алыңыз (/newbot командасы). Оны кодқа жазбаңыз.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    $env:BOT_TOKEN="сіздің_токеніңіз"
    python bot.py

macOS және Linux: дәл солай, бірақ python орнына python3, ортаны қосу үшін
source .venv/bin/activate және токен үшін export BOT_TOKEN="сіздің_токеніңіз".

Telegram-сыз және интернетсіз тексеру: pytest -q
