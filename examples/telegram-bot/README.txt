Telegram-бот со списком дел — код проекта «Telegram-бот» PyWeb Guide (шаги 1–7)
https://pywebguide.github.io/telegram-bot.html

Команды: /start, /add дело, /list, /done номер. Дела сохраняются в tasks.json.
Проверено: Python 3.13, aiogram 3.34.

Токен бота получите у @BotFather в Telegram (команда /newbot). Не пишите его в коде.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    $env:BOT_TOKEN="ваш_токен"
    python bot.py

macOS и Linux: то же самое, но python3 вместо python, source .venv/bin/activate
для включения окружения и export BOT_TOKEN="ваш_токен" для токена.

Проверка без Telegram и интернета: pytest -q
