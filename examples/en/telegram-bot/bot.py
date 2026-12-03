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
