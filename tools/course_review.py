"""Таблицы «русский — казахский» для вычитки курса «Python мектепке» носителем языка.

    python tools/course_review.py

Пишет docs/kk-review-course/: по файлу на блок, отдельно пробные тесты и надписи страницы курса.
Тексты берёт из tools/course, а сообщения программы — из assets (school.js, checker.py, i18n.js), поэтому после правки
уроков таблицы можно собрать заново. Если в колонке «Исправление» уже что-то вписано, файл не трогает: сначала
внесите правки в tools/course.
"""
import importlib
import json
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "assets")]

import build_course
from course.final import FINAL
from course.plan import BLOCKS, COURSE, TESTS_INFO

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "docs" / "kk-review-course"
SITE = "https://pywebguide.github.io/kk/"
HEAD = "| № | Где | Русский | Қазақша | Исправление |\n|---|---|---|---|---|"
NAMES = {
    "title": "название", "about": "о чём", "seo": "заголовок для поиска", "desc": "описание для поиска",
    "lead": "вступление", "h": "заголовок", "text": "текст", "label": "подпись примера", "ru": "строка в коде",
    "summary": "итоги урока", "hints": "подсказка", "tests": "пояснение к проверке", "q": "текст вопроса", "why": "объяснение",
    "context": "общее условие", "pairs": "пара", "extra": "лишний вариант", "right": "верный ответ", "wrong": "неверный ответ",
}
GROUPS = {"parts": "Часть", "mistakes": "Ошибка", "tasks": "Задача", "life": "Из жизни", "questions": "Вопрос"}


def is_pair(value):
    return isinstance(value, tuple) and len(value) == 2 and all(isinstance(item, str) for item in value)


def pairs(value, group="", name=""):
    """Все пары (казахский, русский) по порядку страницы: [(где, казахский, русский)]."""
    if is_pair(value):
        # Проверка задачи из двух строк — это выражение и ответ, а не перевод
        return [] if name == NAMES["tests"] else [(", ".join(filter(None, (group, name))), *value)]
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key in GROUPS and isinstance(item, list):
                for number, part in enumerate(item, 1):
                    title = f"{GROUPS[key]} {number}"
                    found += pairs(part, f"{group}, {title.lower()}" if group else title)
            elif key in GROUPS:
                found += pairs(item, GROUPS[key])
            else:
                found += pairs(item, group, NAMES.get(key, name or "надпись"))
    elif isinstance(value, (list, tuple)):
        for item in value:
            found += pairs(item, group, name)
    return found


def messages():
    """Сообщения, которые ученик видит по ходу: счётчики и тесты, запуск кода с input(), результат проверки задачи."""
    quoted = r'("(?:[^"\\]|\\.)*")'
    page = (ROOT / "assets" / "school.js").read_text(encoding="utf-8")
    found = [("страница курса и тесты", json.loads(kk), json.loads(ru)) for kk, ru in re.findall(rf"say\(\s*{quoted}\s*,\s*{quoted}", page)]
    words = (ROOT / "assets" / "i18n.js").read_text(encoding="utf-8")
    # В i18n.js сначала идёт казахский словарь, потом английский
    for ru, kk in re.findall(rf"{quoted}: {quoted}", words[:words.index("en: {")]):
        if "input()" in ru or "напечатал слишком много" in ru:
            found.append(("запуск кода", json.loads(kk), json.loads(ru)))
    labels = importlib.import_module("checker").LABELS
    return found + [("проверка задачи", kk, ru) for kk, ru in zip(labels["kk"], labels["ru"])]


def cell(text):
    return re.sub(r"\n+", "<br>", text.strip()).replace("|", "\\|")


def table(prefix, items):
    rows, seen = [HEAD], set()
    for where, kk, ru in items:
        if (kk, ru) in seen or kk == ru:
            continue
        seen.add((kk, ru))
        rows.append(f"| {prefix}.{len(seen)} | {where} | {cell(ru)} | {cell(kk)} | |")
    return "\n".join(rows)


def corrected(path):
    """Вписал ли кто-нибудь исправления в готовый файл."""
    if not path.exists():
        return False
    rows = [line for line in path.read_text(encoding="utf-8").splitlines() if re.match(r"\| [\w.]+\.\d+ \|", line)]
    return any(not line.endswith("| |") for line in rows)


def main():
    files = {}
    for index, block in enumerate(BLOCKS, 1):
        parts = [f"# Блок {index}. {block['title'][1]} / {block['title'][0]}"]
        for number in block["lessons"]:
            lesson = importlib.import_module(f"course.lesson{number:02d}").LESSON
            parts.append(f"## {number}. {lesson['title'][1]} / {lesson['title'][0]}\n\n"
                         f"Страница: {SITE}school-{number}.html\n\n{table(number, pairs(lesson))}")
        files[f"blok-{index}.md"] = parts
    tests = ["# Пробные тесты и итоговый тест"]
    for number in (1, 2, 3):
        test = importlib.import_module(f"course.test{number}").TEST
        tests.append(f"## Пробный тест {number}\n\nСтраница: {SITE}school-test-{number}.html\n\n{table(f'T{number}', pairs(test))}")
    tests.append(f"## Итоговый тест\n\nСтраница: {SITE}school-40.html\n\n{table('F', pairs({'questions': FINAL}))}")
    files["testy.md"] = tests
    files["stranica.md"] = [
        "# Страница курса, кнопки и сообщения",
        f"Страница: {SITE}school.html\n\n{table('C', pairs(BLOCKS) + pairs(COURSE) + pairs(TESTS_INFO) + pairs(build_course.UI))}",
        f"## Сообщения программы\n\nВ фигурных скобках подставляются числа и слова.\n\n{table('M', messages())}"]

    FOLDER.mkdir(parents=True, exist_ok=True)
    busy = 0
    for name, parts in files.items():
        path = FOLDER / name
        if corrected(path):
            busy += 1
            print(f"{name}: есть исправления, файл не трогаю")
            continue
        text = "\n\n".join(parts) + "\n"
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"{name}: строк {len(re.findall(r'(?m)^\| [A-Z]?\d*\.\d+ \|', text))}, {len(text.encode()) // 1024} КБ")
    return 1 if busy else 0


if __name__ == "__main__":
    sys.exit(main())
