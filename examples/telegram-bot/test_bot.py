import asyncio
from datetime import datetime

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import SendMessage
from aiogram.types import Chat, Message, Update, User

import bot
import logic


class FakeTelegram(BaseSession):
    """Вместо серверов Telegram: запоминает ответы бота, в сеть не ходит."""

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
    """Отправляет боту сообщения от одного пользователя и возвращает ответы бота."""
    telegram = FakeTelegram()
    fake_bot = Bot("123456:TEST-TOKEN", session=telegram)
    user = User(id=42, is_bot=False, first_name="Аружан")
    for number, text in enumerate(texts, 1):
        message = Message(message_id=number, date=datetime.now(),
                          chat=Chat(id=42, type="private"), from_user=user, text=text)
        asyncio.run(bot.dp.feed_update(fake_bot, Update(update_id=number, message=message)))
    return telegram.replies


def setup_function():
    bot.tasks.clear()


def test_list_numbers_tasks():
    tasks = {}
    logic.add_task(tasks, "1", "купить хлеб")
    logic.add_task(tasks, "1", "сделать уроки")
    assert logic.list_tasks(tasks, "1") == "Ваши дела:\n1. купить хлеб\n2. сделать уроки"
    assert logic.list_tasks(tasks, "2").startswith("Список пуст")


def test_done_checks_number():
    tasks = {"1": ["купить хлеб"]}
    assert logic.done_task(tasks, "1", "5").startswith("Нет дела")
    assert logic.done_task(tasks, "1", "abc").startswith("Нет дела")
    assert logic.done_task(tasks, "1", "1") == "Готово: купить хлеб"
    assert tasks == {"1": []}


def test_bot_answers_commands(tmp_path, monkeypatch):
    monkeypatch.setattr(logic, "FILE", tmp_path / "tasks.json")
    replies = send("/add купить хлеб", "/list", "/done 1", "привет")
    assert replies == ["Добавлено: купить хлеб", "Ваши дела:\n1. купить хлеб",
                       "Готово: купить хлеб", "Не понимаю. Команды: /add, /list, /done"]
    assert logic.load() == {"42": []}
