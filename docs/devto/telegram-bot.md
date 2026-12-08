---
title: A Telegram to-do bot in Python, and how to test it without Telegram
published: false
description: aiogram 3, a JSON file instead of a database, and a fake Telegram session so pytest checks the real handlers offline.
tags: python, telegram, beginners, testing
cover_image: https://pywebguide.github.io/assets/og/en/telegram-bot.png
---

A Telegram bot is a great first "real" project. You write a little Python, and suddenly your phone answers you. It's also easy to end up with something you can only test by hand: run the bot, open Telegram, type `/add`, check the reply, again and again.

Here is a small to-do bot (`/add`, `/list`, `/done`) split so that **pytest can check it with no internet and no token**. It's checked with Python 3.13 and aiogram 3.34.

## The idea: keep logic out of the handlers

Two files:

- `logic.py` is plain Python. It only works with a dictionary `{user_id: [tasks]}` and returns the text the bot should answer. It knows nothing about Telegram.
- `bot.py` is a thin aiogram layer. It reads the command, calls `logic`, and sends back the answer.

```python
# logic.py
import json

FILE = "tasks.json"


def load():
    try:
        with open(FILE, encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


def save(tasks):
    with open(FILE, "w", encoding="utf-8") as file:
        json.dump(tasks, file, ensure_ascii=False, indent=2)


def add_task(tasks, user, text):
    text = text.strip()
    if not text:
        return "Write a task after the command: /add buy bread"
    if user not in tasks:
        tasks[user] = []
    tasks[user].append(text)
    return f"Added: {text}"


def list_tasks(tasks, user):
    items = tasks.get(user, [])
    if not items:
        return "The list is empty. Add a task: /add buy bread"
    answer = "Your tasks:"
    for number, text in enumerate(items, 1):
        answer += f"\n{number}. {text}"
    return answer


def done_task(tasks, user, number):
    items = tasks.get(user, [])
    if not number.isdigit() or not 1 <= int(number) <= len(items):
        return "There is no task with this number. See the numbers: /list"
    text = items.pop(int(number) - 1)
    return f"Done: {text}"
```

A JSON file instead of a database keeps the project small. A beginner can open `tasks.json` and see exactly what the bot saved.

```python
# bot.py
import asyncio
import os

from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import Message

import logic

dp = Dispatcher()
tasks = logic.load()


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Hi! I am a to-do list bot.\n"
        "/add task — add a task\n"
        "/list — show the list\n"
        "/done number — mark as done"
    )


@dp.message(Command("add"))
async def add(message: Message, command: CommandObject):
    user = str(message.from_user.id)
    answer = logic.add_task(tasks, user, command.args or "")
    logic.save(tasks)
    await message.answer(answer)


@dp.message(Command("list"))
async def show(message: Message):
    user = str(message.from_user.id)
    await message.answer(logic.list_tasks(tasks, user))


@dp.message(Command("done"))
async def done(message: Message, command: CommandObject):
    user = str(message.from_user.id)
    answer = logic.done_task(tasks, user, command.args or "")
    logic.save(tasks)
    await message.answer(answer)


@dp.message()
async def other(message: Message):
    await message.answer("I don't understand. Commands: /add, /list, /done")


async def main():
    bot = Bot(os.environ["BOT_TOKEN"])
    print("The bot is running. To stop it, press Ctrl+C")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
```

The token comes from the `BOT_TOKEN` environment variable, never from the code. If the token lands in a public repository, anyone can take over the bot. (I learned that one the hard way: if a token ever leaks, send `/revoke` to @BotFather.)

## Testing the logic is easy

```python
def test_done_checks_number():
    tasks = {"1": ["buy bread"]}
    assert logic.done_task(tasks, "1", "5").startswith("There is no task")
    assert logic.done_task(tasks, "1", "abc").startswith("There is no task")
    assert logic.done_task(tasks, "1", "1") == "Done: buy bread"
    assert tasks == {"1": []}
```

But this doesn't check the handlers. Did I register `/done` with the right filter? Does `/add` without text reach `add()`? Does an unknown message fall through to `other()`?

## Testing the handlers: a fake Telegram

In aiogram, every request to Telegram goes through a **session** object. If we swap in our own session, the bot "sends" messages to a list in memory:

```python
import asyncio
from datetime import datetime

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import SendMessage
from aiogram.types import Chat, Message, Update, User

import bot
import logic


class FakeTelegram(BaseSession):
    """Instead of Telegram servers: remembers the bot's replies and never goes online."""

    def __init__(self):
        super().__init__()
        self.replies = []

    async def make_request(self, bot, method, timeout=None):
        if isinstance(method, SendMessage):
            self.replies.append(method.text)
            return Message(message_id=len(self.replies), date=datetime.now(),
                           chat=Chat(id=method.chat_id, type="private"), text=method.text)
        return True

    async def stream_content(self, *args, **kwargs):
        raise NotImplementedError

    async def close(self):
        pass


def send(*texts):
    """Sends the bot messages from one user and returns the bot's replies."""
    telegram = FakeTelegram()
    fake_bot = Bot("123456:TEST-TOKEN", session=telegram)
    user = User(id=42, is_bot=False, first_name="Aruzhan")
    for number, text in enumerate(texts, 1):
        message = Message(message_id=number, date=datetime.now(),
                          chat=Chat(id=42, type="private"), from_user=user, text=text)
        asyncio.run(bot.dp.feed_update(fake_bot, Update(update_id=number, message=message)))
    return telegram.replies
```

`dp.feed_update()` pushes an update through the same dispatcher, filters and handlers that real polling uses. Now a test reads like a chat:

```python
def setup_function():
    bot.tasks.clear()


def test_bot_answers_commands(tmp_path, monkeypatch):
    monkeypatch.setattr(logic, "FILE", tmp_path / "tasks.json")
    replies = send("/add buy bread", "/list", "/done 1", "hello")
    assert replies == ["Added: buy bread", "Your tasks:\n1. buy bread",
                       "Done: buy bread", "I don't understand. Commands: /add, /list, /done"]
    assert logic.load() == {"42": []}
```

`monkeypatch` points `tasks.json` to a temporary folder, so the tests never touch your real list.

```
$ pytest -q
...                                                                      [100%]
3 passed in 0.11s
```

No token, no network, a fraction of a second. I run the same tests in CI on every change to the tutorial. If a new aiogram release breaks something, I find out before a learner does.

## Run it for real

```
python -m venv .venv
.venv\Scripts\activate              # macOS/Linux: source .venv/bin/activate
pip install "aiogram>=3.34,<3.35"
$env:BOT_TOKEN="your_token"         # macOS/Linux: export BOT_TOKEN="your_token"
python bot.py
```

Get the token from **@BotFather** with the `/newbot` command.

---

This bot is the last project in **[PyWeb Guide](https://pywebguide.github.io/en/)**, a free course for complete beginners that I'm building. It goes from `print()` to a Flask or Django site and this bot, with code that runs in the browser and 187 auto-checked exercises. The [step-by-step version of this bot](https://pywebguide.github.io/en/telegram-bot.html) builds it in 7 small steps, and the full code is downloadable there. The course is in English, Russian and Kazakh.

How do you test your bots: by hand, or do you mock Telegram somehow?
