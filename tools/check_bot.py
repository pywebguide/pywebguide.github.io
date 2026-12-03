"""Проверка страницы telegram-bot.html: шаги проходятся по порядку, а вывод совпадает с «Ожидаемым результатом».

Проект начинается с пустой папки telegram-bot. Для каждого шага блоки logic.py, bot.py и test_bot.py записываются
в папку, затем каждый <pre class="step-output" data-check="…"> сверяется с настоящим выводом:
  start  — что печатает python bot.py при запуске. Серверы Telegram заменены поддельными (FakeTelegram ниже),
           поэтому ни токен, ни сеть не нужны;
  chat   — переписка с ботом: сообщения из data-send (JSON-список) по очереди отправляются боту, как от одного
           пользователя, а ответы печатаются строками «Вы: …» и «Бот: …». Каждый блок — новый запуск бота в той же
           папке, поэтому видно, что сохранилось в tasks.json;
  pytest — вывод pytest -q (время не сравнивается);
  python — вывод python с кодом блока data-code (пример «в браузере», запускается в пустой папке).
В конце файлы сверяются с examples/telegram-bot. Код выхода 1 при расхождениях. Нужны aiogram и pytest.

    python tools/check_bot.py                 # проверить telegram-bot.html
    python tools/check_bot.py --show          # напечатать настоящий вывод для каждого data-check
    python tools/check_bot.py en              # en/telegram-bot.html и examples/en/telegram-bot
    python tools/check_bot.py drafts/telegram-bot.html   # черновик (без сверки с examples/)
"""
import html
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANG = next((arg for arg in sys.argv[1:] if arg in ("kk", "en")), "")
DRAFT = next((arg for arg in sys.argv[1:] if arg.endswith(".html")), None)
PAGE = Path(DRAFT) if DRAFT else ROOT / LANG / "telegram-bot.html"
FINAL = None if DRAFT else ROOT / "examples" / LANG / "telegram-bot"
FILES = ("logic.py", "bot.py", "test_bot.py")

# Поддельные серверы Telegram: отвечают на getMe и getUpdates, запоминают отправленные сообщения
FAKE = r'''
import asyncio, json, sys
from datetime import datetime
from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import GetMe, GetUpdates, SendMessage
from aiogram.types import Chat, Message, Update, User

class FakeTelegram(BaseSession):
    def __init__(self):
        super().__init__()
        self.replies = []

    async def make_request(self, bot, method, timeout=None):
        if isinstance(method, GetMe):
            return User(id=1, is_bot=True, first_name="Bot", username="test_bot")
        if isinstance(method, GetUpdates):
            await asyncio.sleep(0.1)
            return []
        if isinstance(method, SendMessage):
            self.replies.append(method.text)
            return Message(message_id=len(self.replies), date=datetime.now(),
                           chat=Chat(id=method.chat_id, type="private"), text=method.text)
        return True

    async def stream_content(self, *args, **kwargs):
        raise NotImplementedError

    async def close(self):
        pass
'''

START = FAKE + r'''
import aiogram
real = aiogram.Bot
import bot
bot.Bot = lambda token: real(token, session=FakeTelegram())

async def run():
    try:
        await asyncio.wait_for(bot.main(), 1)
    except asyncio.TimeoutError:
        pass

asyncio.run(run())
'''

CHAT = FAKE + r'''
import bot
telegram = FakeTelegram()
fake_bot = Bot("123456:TEST-TOKEN", session=telegram)
user = User(id=42, is_bot=False, first_name="Aruzhan")
lines = []
for number, text in enumerate(json.loads(sys.argv[1]), 1):
    before = len(telegram.replies)
    message = Message(message_id=number, date=datetime.now(), chat=Chat(id=42, type="private"), from_user=user, text=text)
    asyncio.run(bot.dp.feed_update(fake_bot, Update(update_id=number, message=message)))
    lines.append(sys.argv[2] + ": " + text)
    lines += [sys.argv[3] + ": " + reply for reply in telegram.replies[before:]]
print("\n".join(lines))
'''

# Подписи в переписке на языке страницы
WHO = {"": ("Вы", "Бот"), "en": ("You", "Bot"), "kk": ("Сіз", "Бот")}


def env():
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1"}
    environment["BOT_TOKEN"] = "123456:TEST-TOKEN"
    return environment


def steps():
    page = PAGE.read_text(encoding="utf-8")
    start = page.index('data-progress-list="bot"')
    part = page[start:page.index("</ol>", start)]
    result = []
    for body in re.split(r'(?=<li class="project-step)', part)[1:]:
        number = int(re.search(r'data-step="(\d+)"', body).group(1))
        codes = [(label.strip(), html.unescape(code) + "\n") for label, code in
                 re.findall(r'<div class="code-head">\s*<span>([^<]+)</span>.*?<pre><code>(.*?)</code></pre>', body, flags=re.S)]
        runnable = [html.unescape(code) for code in
                    re.findall(r'<div class="code-block" data-run="python"[^>]*>.*?<pre><code>(.*?)</code></pre>', body, flags=re.S)]
        outputs = [(dict((k, html.unescape(v)) for k, v in re.findall(r'\s([\w-]+)="([^"]*)"', attrs)), html.unescape(text))
                   for attrs, text in re.findall(r'<pre class="step-output"([^>]*)>(.*?)</pre>', body, flags=re.S)]
        result.append((number, codes, runnable, [(a, t) for a, t in outputs if "data-check" in a]))
    return result


def norm(text):
    lines = [line.rstrip() for line in text.strip("\n").splitlines()]
    return [re.sub(r" in [\d.]+s$", " in …s", line) for line in lines if line]


def run(args, folder):
    result = subprocess.run([sys.executable, *args], cwd=folder, env=env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", timeout=120)
    return result.stdout


def main():
    show = "--show" in sys.argv
    errors = []
    you, bot = WHO[LANG]
    all_steps = steps()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "telegram-bot"
        folder.mkdir()
        for number, codes, runnable, outputs in all_steps:
            for label, code in codes:
                if label in FILES:
                    (folder / label).write_text(code, encoding="utf-8", newline="\n")
            for attrs, expected in outputs:
                key = attrs["data-check"]
                if key == "start":
                    actual, label = run(["-c", START], folder), "python bot.py"
                elif key == "chat":
                    actual, label = run(["-c", CHAT, attrs["data-send"], you, bot], folder), "переписка"
                elif key == "pytest":
                    actual, label = run(["-m", "pytest", "-q", "-p", "no:cacheprovider"], folder), "pytest -q"
                elif key == "python":
                    with tempfile.TemporaryDirectory() as empty:
                        actual, label = run(["-c", runnable[0]], empty), "пример в браузере"
                else:
                    errors.append(f"шаг {number}: неизвестная проверка data-check=\"{key}\"")
                    continue
                if show:
                    print(f"--- шаг {number} [{label}]\n{actual}")
                if norm(expected) != norm(actual):
                    errors.append(f"шаг {number} [{label}]: вывод расходится со страницей.\nНа странице:\n{expected}\nНа самом деле:\n{actual}")
        if FINAL:
            for name in FILES:
                mine = (folder / name).read_text(encoding="utf-8")
                if mine != (FINAL / name).read_text(encoding="utf-8").replace("\r\n", "\n"):
                    errors.append(f"{FINAL.relative_to(ROOT).as_posix()}/{name} не совпадает с кодом после последнего шага")

    for error in errors:
        print("ОШИБКА", error, "\n")
    checked = sum(len(o) for *_, o in all_steps)
    print(f"Шагов: {len(all_steps)}, проверено блоков «Ожидаемый результат»: {checked}, ошибок: {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
