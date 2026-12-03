A to-do list Telegram bot — code of the PyWeb Guide "Telegram bot" project (steps 1–7)
https://pywebguide.github.io/en/telegram-bot.html

Commands: /start, /add task, /list, /done number. Tasks are saved to tasks.json.
Checked with: Python 3.13, aiogram 3.34.

Get a bot token from @BotFather in Telegram (the /newbot command). Do not write it in the code.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    $env:BOT_TOKEN="your_token"
    python bot.py

macOS and Linux: the same, but python3 instead of python, source .venv/bin/activate
to turn the environment on and export BOT_TOKEN="your_token" for the token.

Check without Telegram or the internet: pytest -q
