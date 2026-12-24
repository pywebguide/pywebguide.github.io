"""Собирает курс «Python мектепке»: school.html, school-1…40.html и school-test-1…3.html на казахском и русском.

Данные лежат в tools/course/: plan.py — блоки курса, lesson01.py… — уроки, test1.py… — пробные тесты,
final.py — итоговый тест. Как писать урок — в tools/course/README.md. Готовые страницы руками не правьте.

    python tools/build_course.py            # собрать страницы
    python tools/build_course.py --check    # страницы совпадают с данными (для CI)
    python tools/build_course.py --lint 5   # проверить только урок 5, без записи (номеров может быть несколько)

Вывод под примерами («Нәтижесі») не пишут руками: сборка запускает каждый пример и вписывает то, что он напечатал.
После сборки: python tools/layout.py (меню, <head>, карта сайта), build_og, build_search, build_sw.
"""
import hashlib
import html
import importlib
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import tokenize
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tools" / "course"
sys.path.insert(0, str(ROOT / "tools"))

from course.plan import BLOCKS, COURSE, NAMES_SAME, TESTS_INFO  # noqa: E402

# Казахский — основной язык курса, русская версия рядом. В данных любой текст — пара (казахский, русский)
LANGS = ("kk", "ru")
KK_LETTERS = re.compile("[әғқңөұүһіӘҒҚҢӨҰҮҺІ]")
CYRILLIC = re.compile("[А-Яа-яЁё]")
WORD = re.compile("[А-Яа-яЁёәғқңөұүһіӘҒҚҢӨҰҮҺІ]+")
SUFFIX = " — PyWeb Guide"
TOTAL = 40
LEVELS = {"easy": ("Жеңіл", "Лёгкая"), "medium": ("Орташа", "Средняя"), "hard": ("Күрделі", "Сложная")}
LETTERS = "ABCDEF"

UI = {
    "home": ("Басты бет", "Главная"),
    "course": ("Python мектепке", "Python для школы"),
    "crumbs": ("Навигациялық тізбек", "Навигационная цепочка"),
    "lesson": ("{n}-сабақ", "Урок {n}"),
    "block": ("{n}-блок", "Блок {n}"),
    "example": ("{n}-мысал. {t}", "Пример {n}. {t}"),
    "result": ("Нәтижесі", "Результат"),
    "life": ("Өмірден мысал", "Пример из жизни"),
    "explain": ("Түсіндірме", "Объяснение"),
    "tasks": ("Есептер", "Задачи"),
    "tasks_lead": ("Кодты жазып, «Тексеру» батырмасын басыңыз. Барлық есеп шешілсе, сабақ өзі «өтілді» деп белгіленеді.",
                   "Напишите код и нажмите «Проверить». Когда решены все задачи, урок сам отметится пройденным."),
    "sample": ("Мысалы", "Например"),
    "typed": ("Енгізілді", "Введено"),
    "printed": ("Экранда", "На экране"),
    "file": ("{name} файлы", "Файл {name}"),
    "check": ("Тексеру", "Проверить"),
    "reset": ("Тастау", "Сбросить"),
    "solution": ("Шешімін көрсету", "Показать решение"),
    "answer": ("Шешімі", "Решение"),
    "hint": ("Кеңес", "Подсказка"),
    "hints": ("Кеңестер", "Подсказки"),
    "level": ("Деңгейі", "Уровень"),
    "summary": ("Қысқаша", "Коротко"),
    "done": ("Сабақ өтілді", "Урок пройден"),
    "mistake": ("Жиі қате", "Частая ошибка"),
    "progress": ("40 сабақтың <span data-progress-count>0</span> өтілді", "Пройдено уроков: <span data-progress-count>0</span> из 40"),
    "clear": ("Прогресті тастау", "Сбросить прогресс"),
    "project_a": ("А нұсқасы: ойын", "Вариант А: игра"),
    "project_b": ("Ә нұсқасы: бот", "Вариант Б: бот"),
    "first_run": ("Алғаш іске қосқанда браузер Python-ды жүктейді, бұл бірнеше секундқа созылады.",
                  "При первом запуске браузер загружает Python, это занимает несколько секунд."),
    "next": ("Келесі сабақ", "Следующий урок"),
    "to_course": ("Курс беті", "Страница курса"),
    "block_lessons": ("{n}-блок сабақтары", "Уроки блока {n}"),
}


class CourseError(Exception):
    """Ошибка в данных курса: печатается списком, без следа Python."""


def lang_index(lang):
    return LANGS.index(lang)


def ui(key, lang, **values):
    return UI[key][lang_index(lang)].format(**values) if values else UI[key][lang_index(lang)]


def pick(pair, lang):
    return pair[lang_index(lang)]


# --- Данные -------------------------------------------------------------------------------------------------------
_LOADED = {}
ONLY = set()  # --lint 5 6: читаем только эти уроки, чтобы недописанный соседний файл не мешал
QUIZZES = set()  # --lint test1 final: то же для тестов
_same = set()  # слова в нижнем регистре, заполняет allow_same


def lessons():
    """{номер: данные урока} — все tools/course/lessonNN.py по порядку."""
    if "lessons" not in _LOADED:
        found = {}
        for path in sorted(DATA.glob("lesson[0-9][0-9].py")):
            if not ONLY or int(path.stem[-2:]) in ONLY:
                found[int(path.stem[-2:])] = importlib.import_module(f"course.{path.stem}").LESSON
        _LOADED["lessons"] = found
    return _LOADED["lessons"]


def tests():
    """{номер: данные пробного теста} — tools/course/test1.py…"""
    if "tests" not in _LOADED:
        _LOADED["tests"] = {int(path.stem[4:]): importlib.import_module(f"course.{path.stem}").TEST
                            for path in sorted(DATA.glob("test[0-9].py")) if not QUIZZES or path.stem in QUIZZES}
    return _LOADED["tests"]


def final():
    """20 вопросов итогового теста (урок 40)."""
    if "final" not in _LOADED:
        _LOADED["final"] = importlib.import_module("course.final").FINAL if (DATA / "final.py").exists() else []
    return _LOADED["final"]


def block_of(n):
    return next(i for i, block in enumerate(BLOCKS, 1) if n in block["lessons"])


def names():
    """Названия страниц курса для tools/layout.py: {файл: (ru, kk, en)}."""
    if not lessons():
        return {}
    out = {"school.html": (COURSE["name"][1], COURSE["name"][0], "Python for school")}
    for n, data in lessons().items():
        kk, ru = data["title"]
        out[f"school-{n}.html"] = (f"Урок {n}. {ru}", f"{n}-сабақ. {kk}", f"Python for school, lesson {n}")
    for n in tests():
        kk, ru = TESTS_INFO["name"]
        out[f"school-test-{n}.html"] = (ru.format(n=n), kk.format(n=n), f"Python for school, trial test {n}")
    return out


def seo_pages():
    """Title, description и тип разметки страниц курса — как записи "pages" в tools/seo.json."""
    if not lessons():
        return {}

    def entry(kind, time, title, desc, card=None):
        page = {"kind": kind, "time": time}
        for lang, name in (("kk", 0), ("ru", 1)):
            page[lang] = {"title": title[name] + SUFFIX, "description": desc[name]}
            if card:
                page[lang]["card"] = card[name]
        return page

    out = {"school.html": entry("course", "PT28H", COURSE["seo"], COURSE["desc"], COURSE["name"])}
    for n, data in lessons().items():
        out[f"school-{n}.html"] = entry("lesson", "PT40M", data["seo"], data["desc"])
    for n in tests():
        out[f"school-test-{n}.html"] = entry("quiz", "PT40M", tuple(s.format(n=n) for s in TESTS_INFO["seo"]),
                                             tuple(s.format(n=n) for s in TESTS_INFO["desc"]))
    return out


def task_total():
    return sum(len(data["tasks"]) for data in lessons().values())


# --- Казахский код -> русский --------------------------------------------------------------------------------------
def translator(pairs):
    """Замена строк в коде за один проход: длинные куски раньше коротких, заменённое второй раз не трогаем."""
    if not pairs:
        return lambda text: text
    table = dict(pairs)
    pattern = re.compile("|".join(re.escape(key) for key in sorted(table, key=len, reverse=True)))
    return lambda text: pattern.sub(lambda m: table[m.group(0)], text)


def deep(value, change):
    """Применить замену ко всем строкам внутри списков, кортежей и словарей."""
    if isinstance(value, str):
        return change(value)
    if isinstance(value, (list, tuple, set)):
        return type(value)(deep(item, change) for item in value)
    if isinstance(value, dict):
        return {deep(k, change): deep(v, change) for k, v in value.items()}
    return value


def strings_and_comments(code):
    """Строки и комментарии кода, в которых есть кириллица. f-строки Python 3.12+ разбирает по частям."""
    kinds = {tokenize.STRING, tokenize.COMMENT, getattr(tokenize, "FSTRING_MIDDLE", tokenize.STRING)}
    out = []
    try:
        for token in tokenize.generate_tokens(StringIO(code).readline):
            if token.type in kinds and CYRILLIC.search(token.string):
                out.append(token.string)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return out


def unknown_words(text):
    """Слова текста, которых нет в списке same: их надо перевести."""
    return [word for word in WORD.findall(text) if word.lower() not in _same]


def kazakh_words(text):
    """Казахские слова в русском тексте, кроме разрешённых в same (алшы, тәйке)."""
    return [word for word in unknown_words(text) if KK_LETTERS.search(word)]


def check_translation(kk, ru, pairs, where, errors):
    """Русский код — без казахских букв и без непереведённых строк; каждая замена действительно нужна."""
    for source, _ in pairs:
        if source not in kk:
            errors.append(f"{where}: замены «{source}» нет в коде")
    if kazakh_words(ru):
        line = next(line for line in ru.split("\n") if kazakh_words(line))
        errors.append(f"{where}: в русском коде казахские буквы: {line.strip()}")
    same = set(strings_and_comments(kk)) & set(strings_and_comments(ru))
    for text in sorted(same):
        if any(len(word) > 1 for word in unknown_words(text)):
            errors.append(f"{where}: строка одинакова на двух языках: {text} — добавьте замену в ru или слово в same урока")


# --- Запуск кода --------------------------------------------------------------------------------------------------
# Примеры одного урока выполняются в одном процессе, каждый в своём пространстве имён и в своей пустой папке:
# запускать Python на каждый пример вдвое дольше. input() печатает приглашение и ответ — как в браузере (features.js)
RUNNER = r'''
import contextlib, io, json, os, sys, tempfile, traceback
jobs = json.loads(sys.stdin.read())
out = []
def make_input(lines):
    rest = iter(lines)
    def read(prompt=""):
        try:
            value = next(rest)
        except StopIteration:
            raise EOFError("input") from None
        print(f"{prompt}{value}")
        return value
    return read
for job in jobs:
    buffer = io.StringIO()
    error = None
    with tempfile.TemporaryDirectory() as folder:
        os.chdir(folder)
        for name, text in job["files"].items():
            open(name, "w", encoding="utf-8", newline="\n").write(text)
        ns = {"__name__": "__main__", "input": make_input(job["input"] or [])}
        try:
            with contextlib.redirect_stdout(buffer):
                exec(compile(job["code"], "<code>", "exec"), ns)
        except BaseException:
            error = traceback.format_exc(limit=-1)
        os.chdir(tempfile.gettempdir())
    out.append([buffer.getvalue(), error])
sys.stdout.write(json.dumps(out))
'''


def run_jobs(jobs):
    """[(код, строки для input(), файлы)] -> [(вывод, ошибка или None)]"""
    if not jobs:
        return []
    data = json.dumps([{"code": code, "input": lines, "files": files} for code, lines, files in jobs])
    result = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", RUNNER], input=data, capture_output=True,
                            text=True, encoding="utf-8", timeout=120, cwd=tempfile.gettempdir())
    if result.returncode:
        raise CourseError("Примеры не запустились:\n" + result.stderr[-1500:])
    return [tuple(item) for item in json.loads(result.stdout)]


# --- Мини-разметка текстов ----------------------------------------------------------------------------------------
# Абзацы разделены пустой строкой. «- » — пункт списка, «1. » — нумерованный, «| a | b |» — таблица (первая строка —
# заголовок). Внутри строки: `код`, **важно**, [текст](адрес). Всё остальное — обычный текст, < и & экранируются сами
def inline(text):
    codes = []

    def hide(match):
        """Код прячем до конца разбора: внутри него ** и квадратные скобки — обычные символы."""
        codes.append(f"<code>{html.escape(match.group(0)[1:-1], quote=False)}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = html.escape(re.sub(r"`[^`]+`", hide, text), quote=False)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub("\x00(\\d+)\x00", lambda match: codes[int(match.group(1))], text)


def blocks_of(text):
    return [block for block in re.split(r"\n\s*\n", text.strip("\n")) if block.strip()]


def markup(text):
    out = []
    for block in blocks_of(text):
        lines = [line.strip() for line in block.strip().split("\n")]
        if all(line.startswith("- ") for line in lines):
            out.append('<ul class="list">' + "".join(f"<li>{inline(line[2:])}</li>" for line in lines) + "</ul>")
        elif all(re.match(r"\d+\. ", line) for line in lines):
            out.append('<ol class="list">' + "".join(f"<li>{inline(line.split('. ', 1)[1])}</li>" for line in lines) + "</ol>")
        elif all(line.startswith("|") for line in lines):
            rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in lines]
            head = "".join(f'<th scope="col">{inline(cell)}</th>' for cell in rows[0])
            body = "".join("<tr>" + "".join(f"<td>{inline(cell)}</td>" for cell in row) + "</tr>" for row in rows[1:])
            out.append(f'<div class="table-wrap" tabindex="0"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "\n".join(out)


def esc(code):
    return html.escape(code, quote=False)


# --- Проверка данных ----------------------------------------------------------------------------------------------
def check_pair(pair, where, errors, limit=None):
    if not (isinstance(pair, tuple) and len(pair) == 2 and all(isinstance(item, str) and item.strip() for item in pair)):
        errors.append(f"{where}: нужна пара (казахский, русский)")
        return False
    kk, ru = pair
    foreign = kazakh_words(re.sub(r"`[^`]*`", "", ru))
    if foreign:
        errors.append(f"{where}: в русском тексте казахские слова: {', '.join(foreign[:5])}")
    if kk == ru and unknown_words(kk):
        errors.append(f"{where}: тексты на двух языках совпадают")
    if len(blocks_of(kk)) != len(blocks_of(ru)):
        errors.append(f"{where}: абзацев {len(blocks_of(kk))} и {len(blocks_of(ru))} — должно быть поровну")
    for item in pair:
        if item.count("`") % 2:
            errors.append(f"{where}: непарная обратная кавычка: {item[:60]}")
        if limit and len(item) > limit:
            errors.append(f"{where}: {len(item)} символов, нужно до {limit}: {item}")
    return True


def allow_same(data):
    """Слова, которые в этом уроке или тесте одинаковы на двух языках: имена, города, термины."""
    _same.clear()
    _same.update(word.lower() for item in (*NAMES_SAME, *data.get("same", ())) for word in WORD.findall(item))


allow_same({})  # общий список, пока урок не выбран


MISTAKE_KEYS = {"title", "text", "code", "ru", "input"}
PART_KEYS = {"h", "text", "code", "label", "ru", "input", "output"}
TASK_KEYS = {"title", "level", "text", "starter", "solution", "ru", "input", "files", "setup", "tests", "hints", "project"}
LESSON_KEYS = {"title", "about", "seo", "desc", "lead", "parts", "life", "mistakes", "summary", "tasks"}


def check_lesson(n, data):
    """Ошибки в данных урока: чего не хватает, что длиннее нужного, где русский код не переведён."""
    errors = []
    where = f"урок {n}"
    missing = LESSON_KEYS - data.keys()
    if missing or data.keys() - LESSON_KEYS - {"same"}:
        return [f"{where}: нет полей {sorted(missing)}, лишние {sorted(data.keys() - LESSON_KEYS - {'same'})}"]
    allow_same(data)
    check_pair(data["title"], f"{where} title", errors, 34)
    check_pair(data["about"], f"{where} about", errors, 90)
    check_pair(data["lead"], f"{where} lead", errors, 260)
    if check_pair(data["seo"], f"{where} seo", errors, 60 - len(SUFFIX)) and data["seo"][0] == data["seo"][1]:
        errors.append(f"{where}: seo одинаков на двух языках")
    if check_pair(data["desc"], f"{where} desc", errors):
        for item in data["desc"]:
            if not 120 <= len(item) <= 160:
                errors.append(f"{where}: desc {len(item)} символов, нужно 120–160: {item}")
    if not 2 <= len(data["parts"]) <= 5:
        errors.append(f"{where}: частей объяснения {len(data['parts'])}, нужно 2–5")
    for i, part in enumerate([*data["parts"], data["life"]], 1):
        spot = f"{where} часть {i}" if i <= len(data["parts"]) else f"{where} life"
        if part.keys() - PART_KEYS or not {"h", "text"} <= part.keys():
            errors.append(f"{spot}: лишние или пропущенные поля: {sorted(part.keys())}")
            continue
        check_pair(part["h"], f"{spot} h", errors, 60)
        check_pair(part["text"], f"{spot} text", errors)
        if part.get("code"):
            check_pair(part.get("label", ("", "")), f"{spot} label", errors, 60)
            code = "\n".join([part["code"], *part.get("input", [])])
            check_translation(code, translator(part.get("ru"))(code), part.get("ru", []), spot, errors)
    if not data["life"].get("code"):
        errors.append(f"{where}: в примере из жизни нет кода")
    for i, item in enumerate(data["mistakes"], 1):
        spot = f"{where} частая ошибка {i}"
        if item.keys() - MISTAKE_KEYS or not {"title", "text"} <= item.keys():
            errors.append(f"{spot}: лишние или пропущенные поля: {sorted(item.keys())}")
            continue
        check_pair(item["title"], f"{spot} title", errors, 110)
        check_pair(item["text"], f"{spot} text", errors)
        marks = {mark for text in item["text"] for mark in re.findall(r"\{(error|output)\}", text)}
        if marks and not item.get("code"):
            errors.append(f"{spot}: в тексте {marks}, а поля code нет")
        if item.get("code"):
            check_translation(item["code"], translator(item.get("ru"))(item["code"]), item.get("ru", []), spot, errors)
        elif re.search(r"\b[A-Z][a-z]+Error\b", item["text"][0]) and not marks:
            errors.append(f"{spot}: сообщение об ошибке пишите через {{error}} и code: оно должно быть из запуска")
    if not data["mistakes"]:
        errors.append(f"{where}: нужна хотя бы одна частая ошибка")
    if not 3 <= len(data["summary"]) <= 6:
        errors.append(f"{where}: пунктов «Қысқаша» {len(data['summary'])}, нужно 3–6")
    for i, item in enumerate(data["summary"], 1):
        check_pair(item, f"{where} summary {i}", errors, 170)
    if not 3 <= len(data["tasks"]) <= 5:
        errors.append(f"{where}: задач {len(data['tasks'])}, нужно 3–5")
    for i, task in enumerate(data["tasks"], 1):
        errors += check_task(f"{where} задача {i}", task)
    return errors


def check_task(where, task):
    errors = []
    if task.keys() - TASK_KEYS or not {"title", "level", "text", "starter", "solution", "tests", "hints"} <= task.keys():
        return [f"{where}: лишние или пропущенные поля: {sorted(task.keys())}"]
    if task["level"] not in LEVELS:
        errors.append(f"{where}: level — easy, medium или hard")
    if task.get("project") not in (None, "a", "b"):
        errors.append(f"{where}: project — a или b")
    check_pair(task["title"], f"{where} title", errors, 60)
    check_pair(task["text"], f"{where} text", errors)
    if len(task["hints"]) not in (2, 3):
        errors.append(f"{where}: подсказок {len(task['hints'])}, нужно 2–3")
    for i, hint in enumerate(task["hints"], 1):
        check_pair(hint, f"{where} подсказка {i}", errors)
    if len(task["tests"]) < 2 and not any("printed()" in t[0] for t in task["tests"]):
        errors.append(f"{where}: нужны хотя бы две проверки")
    source = "\n".join([task["starter"], task["solution"], task.get("setup", ""), *task.get("input", []),
                        *(f"{name}\n{content}" for name, content in task.get("files", {}).items()),
                        *(item[0] + "\n" + repr(item[1]) for item in task["tests"])])
    change = translator(task.get("ru"))
    check_translation(source, change(source), task.get("ru", []), where, errors)
    for part in ("starter", "solution"):
        # Комментарии и строки ученик видит: в русской версии их надо перевести
        check_translation(task[part], change(task[part]), [], f"{where} {part}", errors)
    for item in task["tests"]:
        if len(item) not in (2, 3):
            errors.append(f"{where}: проверка — (выражение, ожидаемое) или (выражение, ожидаемое, (подсказка kk, ru))")
        elif len(item) == 3:
            check_pair(item[2], f"{where} подсказка проверки", errors)
    if "input(" in task["solution"] and not task.get("input"):
        errors.append(f"{where}: в решении есть input(), а поля input с примером ввода нет")
    if task.get("input") and not any(item[0].startswith("typed(") for item in task["tests"]):
        errors.append(f"{where}: для задачи с input() нужны проверки typed(…)")
    return errors


# --- Разметка -----------------------------------------------------------------------------------------------------
def code_block(number, part, lang, output):
    change = translator(part.get("ru")) if lang == "ru" else (lambda text: text)
    lines = [change(line) for line in part.get("input", [])]
    attrs = f' data-input="{html.escape(chr(10).join(lines), quote=True)}"' if lines else ""
    label = ui("example", lang, n=number, t=pick(part["label"], lang))
    result = ""
    if part.get("output", True):
        result = f'\n<div class="code-result"><p class="run-status">{ui("result", lang)}</p><pre>{esc(output.rstrip())}</pre></div>'
    return (f'<div class="code-block" data-run="python" data-open{attrs}><div class="code-head"><span>{html.escape(label, quote=False)}</span></div>'
            f"<pre><code>{esc(change(part['code']).strip(chr(10)))}</code></pre>{result}</div>")


def part_html(number, part, lang, output, anchor, prefix="", tail=""):
    text = f"<h2>{prefix}{inline(pick(part['h'], lang))}</h2>\n{markup(pick(part['text'], lang))}{tail}"
    if not part.get("code"):
        return f'<li class="project-step lesson lesson--text" id="{anchor}">\n<div class="lesson-text">{text}</div>\n</li>'
    return (f'<li class="project-step lesson" id="{anchor}">\n<div class="lesson-text">{text}</div>\n'
            f'<div class="lesson-code">\n{code_block(number, part, lang, output)}\n</div>\n</li>')


def mistake_html(item, lang, shown):
    text = markup(pick(item["text"], lang))
    text = text.replace("{error}", f'<code class="error-text">{esc(shown)}</code>').replace("{output}", f"<code>{esc(shown)}</code>")
    return f'\n<details><summary>{ui("mistake", lang)}: {inline(pick(item["title"], lang))}</summary>\n{text}</details>'


def tests_code(task, lang):
    """Скрытые проверки задачи — строки case(…) для assets/checker.py."""
    change = translator(task.get("ru")) if lang == "ru" else (lambda text: text)
    out = []
    if task.get("input"):
        out.append("# input: " + json.dumps([change(line) for line in task["input"]], ensure_ascii=False))
    if "files" in task:
        out.append("# files: " + json.dumps(deep(task["files"], change), ensure_ascii=False))
    if task.get("setup"):
        out.append(change(task["setup"]).strip("\n"))
    for item in task["tests"]:
        args = [repr(change(item[0])), repr(deep(item[1], change))]
        if len(item) == 3:
            args.append(repr(pick(item[2], lang)))
        out.append(f"case({', '.join(args)})")
    return "\n".join(out)


def sample_html(task, lang, output):
    """«Мысалы»: что ввели и что напечатала эталонная программа — из настоящего запуска."""
    change = translator(task.get("ru")) if lang == "ru" else (lambda text: text)
    typed = "\n".join(change(line) for line in task["input"])
    return (f'<div class="task-sample"><p><strong>{ui("sample", lang)}</strong></p>\n<div class="sample-pair">'
            f'<div><span>{ui("typed", lang)}</span><pre>{esc(typed)}</pre></div>'
            f'<div><span>{ui("printed", lang)}</span><pre>{esc(output.rstrip())}</pre></div></div></div>\n')


def files_html(task, lang):
    """Содержимое файлов, которые задача кладёт рядом с программой."""
    change = translator(task.get("ru")) if lang == "ru" else (lambda text: text)
    out = []
    for name, content in deep(task.get("files", {}), change).items():
        out.append(f'<div><span>{ui("file", lang, name=esc(name))}</span><pre>{esc(content.rstrip())}</pre></div>')
    return f'<div class="task-sample"><div class="sample-pair">{"".join(out)}</div></div>\n' if out else ""


def task_html(n, number, task, lang, sample):
    change = translator(task.get("ru")) if lang == "ru" else (lambda text: text)
    title = f"{number}. {pick(task['title'], lang)}"
    starter, solution = change(task["starter"]).strip("\n"), change(task["solution"]).strip("\n")
    rows = max(5, starter.count("\n") + 3)
    hints = "\n".join(f'<li hidden tabindex="-1"><strong>{ui("hint", lang)} {i}.</strong> {inline(pick(hint, lang))}</li>'
                      if lang == "ru" else f'<li hidden tabindex="-1"><strong>{i}-{ui("hint", lang).lower()}.</strong> {inline(pick(hint, lang))}</li>'
                      for i, hint in enumerate(task["hints"], 1))
    kind = task.get("project")
    mark = f' data-project="{kind}"' if kind else ""
    variant = f'<p class="note"><strong>{ui("project_" + kind, lang)}</strong></p>\n' if kind else ""
    return f'''<article class="task reveal" data-task="school-{n}-{number}" data-level="{task["level"]}"{mark}>
<div class="task-head"><h3>{html.escape(title, quote=False)}</h3><span class="level level-{task["level"]}"><span class="visually-hidden">{ui("level", lang)}: </span>{pick(LEVELS[task["level"]], lang)}</span></div>
{variant}{markup(pick(task["text"], lang))}
{files_html(task, lang)}{sample_html(task, lang, sample) if task.get("input") else ""}<textarea class="editor-area" rows="{rows}" spellcheck="false" aria-label="{ui("answer", lang)}: {html.escape(title)}">{esc(starter)}</textarea>
<div class="tool-row"><button class="btn btn-primary" type="button" data-check>{ui("check", lang)}</button><button class="btn btn-secondary" type="button" data-reset>{ui("reset", lang)}</button></div>
<div data-output></div>
<div class="hints" data-hints>
<button class="btn btn-secondary hint-next" type="button" data-hint-next>{ui("hint", lang)} 1 / {len(task["hints"])}</button>
<ol class="hint-list" aria-label="{ui("hints", lang)}" aria-live="polite">
{hints}
</ol>
</div>
<details class="solution"><summary>{ui("solution", lang)}</summary><pre><code>{esc(solution)}</code></pre></details>
<template data-kind="tests">{esc(tests_code(task, lang))}</template>
</article>'''


def crumbs(lang, *trail):
    """Навигационная цепочка: последний пункт — без ссылки."""
    items = [f'<a href="index.html">{ui("home", lang)}</a>']
    items += [f'<a href="{url}">{name}</a>' if url else f"<span>{name}</span>" for name, url in trail]
    return f'<nav class="breadcrumb" aria-label="{ui("crumbs", lang)}">\n' + ' <span aria-hidden="true">/</span> '.join(items) + "\n</nav>"


def progress_box(lang, reset=False):
    button = (f'\n<button class="btn btn-secondary progress-reset" type="button" data-progress-reset hidden>{ui("clear", lang)}</button>' if reset else "")
    return (f'<div class="progress-box" data-progress="school" data-progress-total="{TOTAL}">\n'
            f'<p class="progress-label" role="status" aria-live="polite">{ui("progress", lang)}</p>\n'
            f'<div class="progress-track" aria-hidden="true"><div class="progress-fill" data-progress-fill></div></div>{button}\n</div>')


def lesson_link(n, lang, current=None, count=False):
    data = lessons()[n]
    cur = ' aria-current="page"' if n == current else ""
    attrs = f' data-lesson="{n}" data-count="{len(data["tasks"])}"' if count else ""
    return (f'<li{attrs}><a href="school-{n}.html"{cur}><strong>{inline(pick(data["title"], lang))}</strong>'
            f'<span>{inline(pick(data["about"], lang))}</span></a></li>')


def lesson_list(numbers, lang, cls="course-list", current=None, count=False):
    found = [n for n in numbers if n in lessons()]
    items = "\n".join(lesson_link(n, lang, current, count) for n in found)
    return f'<ol class="{cls}" style="counter-reset: lesson {numbers[0] - 1}">\n{items}\n</ol>'


def lesson_main(n, lang, outputs, samples):
    data = lessons()[n]
    number = block_of(n)
    block = BLOCKS[number - 1]
    parts, count = [], 0
    for i, part in enumerate(data["parts"], 1):
        count += bool(part.get("code"))
        tail = ""
        if i == len(data["parts"]):
            tail = "".join(mistake_html(item, lang, outputs.get(f"mistake-{j}", "")) for j, item in enumerate(data["mistakes"]))
        parts.append(part_html(count, part, lang, outputs.get(i - 1, ""), f"part-{i}", tail=tail))
    parts.append(part_html(count + 1, data["life"], lang, outputs.get("life", ""), "life", prefix=ui("life", lang) + ": "))
    tasks = "\n".join(task_html(n, i, task, lang, samples.get(i, "")) for i, task in enumerate(data["tasks"], 1))
    summary = "".join(f"<li>{inline(pick(item, lang))}</li>" for item in data["summary"])
    extra = final_html(lang) if n == TOTAL and final() else ""
    following = n + 1 if n + 1 in lessons() else None
    if following:
        name = inline(pick(lessons()[following]["title"], lang))
        cta = (f'<h2 id="next-title">{name}</h2><p class="lead cta-lead">{inline(pick(lessons()[following]["about"], lang))}</p></div>'
               f'<div class="cta-actions"><a class="btn btn-primary" href="school-{following}.html">{ui("next", lang)}</a>'
               f'<a class="btn btn-secondary" href="school.html">{ui("to_course", lang)}</a></div>')
    else:
        title, lead, links = COURSE["after"]
        buttons = "".join(f'<a class="btn btn-{"primary" if i == 0 else "secondary"}" href="{url}">{pick(label, lang)}</a>'
                          for i, (url, label) in enumerate(links))
        cta = (f'<h2 id="next-title">{pick(title, lang)}</h2><p class="lead cta-lead">{inline(pick(lead, lang))}</p></div>'
               f'<div class="cta-actions">{buttons}</div>')
    lead_note = f'\n<p class="note">{ui("first_run", lang)}</p>' if n == 1 else ""
    trail = crumbs(lang, (ui("course", lang), "school.html"), (ui("block", lang, n=number), f"school.html#block-{number}"), (ui("lesson", lang, n=n), None))
    return f'''<div class="page-band"><div class="container page-hero">
{trail}
<h1>{inline(pick(data["title"], lang))}</h1>
<p class="lead">{inline(pick(data["lead"], lang))}</p>{lead_note}
{progress_box(lang)}
</div></div>
<section class="section" aria-label="{ui("explain", lang)}" data-school-lesson="{n}">
<div class="container">
<ol class="project-steps">
{chr(10).join(parts)}
</ol>
</div>
</section>
<section class="section task-section" id="tasks" aria-labelledby="tasks-title">
<div class="container">
<div class="section-head reveal">
<h2 id="tasks-title">{ui("tasks", lang)}</h2>
<p>{ui("tasks_lead", lang)} <span data-lesson-solved></span></p>
</div>
{tasks}
</div>
</section>
{extra}<section class="section" id="summary" aria-labelledby="summary-title">
<div class="container">
<div class="section-head reveal">
<h2 id="summary-title">{ui("summary", lang)}</h2>
</div>
<ol class="project-steps" data-progress-list="school">
<li class="project-step">
<ul class="list">{summary}</ul>
<label class="step-check"><input type="checkbox" data-step="{n}"> {ui("done", lang)}</label>
</li>
</ol>
</div>
</section>
<section class="section" aria-labelledby="next-title">
<div class="container">
<div class="cta-panel"><div>{cta}</div>
<nav class="part-nav stack-gap" aria-label="{ui("block_lessons", lang, n=number)}">
{lesson_list(block["lessons"], lang, "course-list part-list", current=n)}
</nav>
</div>
</section>'''


# --- Тесты --------------------------------------------------------------------------------------------------------
def is_number(text):
    return re.fullmatch(r"-?\d+(?:[.,]\d+)?", text.strip()) is not None


def shuffled(items, seed):
    """Порядок вариантов постоянный (зависит от вопроса), но правильный — не всегда первый. Числа идут по возрастанию."""
    if all(is_number(item[0]) for item in items):
        return sorted(items, key=lambda item: float(item[0].replace(",", ".")))
    order = list(items)
    random.Random(int(hashlib.sha256(seed.encode()).hexdigest()[:12], 16)).shuffle(order)
    return order


def option_text(value, lang):
    return pick(value, lang) if isinstance(value, tuple) else str(value)


def choices(question, lang, seed):
    """[(текст, верный ли)] вариантов вопроса в том порядке, в каком их видит ученик (одинаково на двух языках)."""
    right = question["right"] if isinstance(question["right"], list) else [question["right"]]
    items = [(option_text(value, "kk"), value, True) for value in right]
    items += [(option_text(value, "kk"), value, False) for value in question["wrong"]]
    return [(option_text(value, lang), ok) for _, value, ok in shuffled(items, seed)]


def question_code(question, lang):
    if not question.get("code"):
        return ""
    code = question["code"].strip("\n")
    return translator(question.get("ru"))(code) if lang == "ru" else code


def lesson_ref(n, lang):
    return f'<a href="school-{n}.html">{ui("lesson", lang, n=n)}. {inline(pick(lessons()[n]["title"], lang))}</a>' if n in lessons() else ""


def question_html(number, question, lang, name, exam=False):
    seed = f"{name}:{number}"
    text = markup(pick(question["q"], lang))
    # Вопрос из одного абзаца — прямо в <legend>, дополнительные абзацы — под ним
    first, _, rest = text.partition("\n")
    first = re.sub(r"^<p>(.*)</p>$", r"\1", first)
    code = question_code(question, lang)
    shown = f'\n<div class="code-block quiz-code"><pre><code>{esc(code)}</code></pre></div>' if code else ""
    kind = question.get("type", "one")
    if kind == "match":
        rights = shuffled([(option_text(right, "kk"), right) for _, right in question["pairs"]] +
                          [(option_text(right, "kk"), right) for right in question["extra"]], seed)
        letters = {id(item[1]): str(i) for i, item in enumerate(rights, 1)}
        answer = ",".join(letters[id(right)] for _, right in question["pairs"])
        options = "".join(f'<li>{inline(option_text(value, lang))}</li>' for _, value in rights)
        choose = ("Таңдаңыз", "Выберите")[lang_index(lang)]
        rows = "".join(
            f'<label class="match-row"><span>{letter}) {inline(option_text(left, lang))}</span> <select name="{name}{number}{letter}">'
            f'<option value="">{choose}</option>' + "".join(f'<option value="{i}">{i}</option>' for i in range(1, len(rights) + 1)) + "</select></label>"
            for letter, (left, _) in zip(("А", "Ә") if lang == "kk" else ("А", "Б"), question["pairs"]))
        body = f'<ol class="list match-list">{options}</ol>\n<div class="match-rows">{rows}</div>'
    else:
        items = choices(question, lang, seed)
        letters = LETTERS[:len(items)]
        answer = "".join(letter for letter, (_, ok) in zip(letters, items) if ok).lower()
        field = "checkbox" if kind == "many" else "radio"
        body = '<div class="quiz-options">\n' + "\n".join(
            f'<label class="quiz-option"><input type="{field}" name="{name}{number}" value="{letter.lower()}"> <span>{letter}) {inline(value)}</span></label>'
            for letter, (value, _) in zip(letters, items)) + "\n</div>"
    note = {"many": ("Бірнеше дұрыс жауап болуы мүмкін.", "Верных ответов может быть несколько."),
            "match": ("Әр жолға сәйкес нөмірді таңдаңыз.", "Для каждой строки выберите номер.")}.get(kind)
    hint = f'\n<p class="note">{pick(note, lang)}</p>' if note else ""
    attrs = "" if exam else f' data-type="{kind if kind in ("many", "match") else "one"}" data-lesson="{question["lesson"]}"'
    points = "" if exam else '\n<p class="test-points" hidden></p>'
    why = f'{inline(pick(question["why"], lang))} {lesson_ref(question["lesson"], lang)}'
    return f'''<fieldset data-answer="{answer}"{attrs}>
<legend>{number}. {first}</legend>{chr(10) + rest if rest else ""}{shown}{hint}
{body}{points}
<p class="check-explain" hidden>{why}</p>
</fieldset>'''


def check_question(where, question, errors):
    kind = question.get("type", "one")
    check_pair(question["q"], f"{where} q", errors)
    check_pair(question["why"], f"{where} why", errors)
    if question.get("lesson") not in range(1, TOTAL + 1):
        errors.append(f"{where}: нет номера урока lesson")
    if question.get("code"):
        code = question["code"]
        check_translation(code, translator(question.get("ru"))(code), question.get("ru", []), where, errors)
    if kind == "match":
        if len(question["pairs"]) != 2 or len(question["extra"]) < 1:
            errors.append(f"{where}: в задании на соответствие две пары и лишние варианты extra")
        if not question.get("theory") and len(question.get("check") or []) != 2:
            errors.append(f"{where}: в задании на соответствие нужны две проверки check (по одной на пару) или theory: True")
        shown = [option_text(value, "kk") for value in [*(right for _, right in question["pairs"]), *question["extra"]]]
        if len(set(shown)) != len(shown):
            errors.append(f"{where}: варианты повторяются: {shown}")
        return
    right = question["right"] if isinstance(question["right"], list) else [question["right"]]
    shown = [option_text(value, "kk") for value in [*right, *question["wrong"]]]
    if len(set(shown)) != len(shown):
        errors.append(f"{where}: варианты повторяются: {shown}")
    if kind in ("one", "context") and (len(right) != 1 or len(question["wrong"]) != 3):
        errors.append(f"{where}: нужен один верный и три неверных варианта")
    if kind == "many" and (len(shown) != 6 or not 1 <= len(right) <= 3):
        errors.append(f"{where}: нужно шесть вариантов, верных — от одного до трёх")
    # Ответ проверяет настоящий запуск: у вопроса есть code (что напечатает) или check (выражение), либо честная метка theory
    if not question.get("theory") and not question.get("check") and not question.get("code"):
        errors.append(f"{where}: ответ не проверен — добавьте code, check или theory: True")


def answer_errors(where, questions):
    """Сверка верных ответов с настоящим запуском на обоих языках: напечатанное кодом или значение выражения check."""
    errors, jobs, plan = [], [], []
    for number, question in questions:
        checks = question.get("check")
        for lang in LANGS:
            change = translator(question.get("ru")) if lang == "ru" else (lambda text: text)
            spot = f"{where}, вопрос {number} ({lang})"
            if checks:
                # check: выражение или список выражений — по одному на каждый верный вариант (у соответствия — на каждую пару)
                for expr in checks if isinstance(checks, list) else [checks]:
                    jobs.append((change(question.get("prelude", "") + f"\nprint({expr})"), [], {}))
                    plan.append((spot, question, lang))
            elif question.get("code") and not question.get("theory") and question.get("type") != "match":
                jobs.append((change(question["code"]), [change(line) for line in question.get("input", [])], {}))
                plan.append((spot, question, lang))
    values = {}
    for (spot, question, lang), (printed, error) in zip(plan, run_jobs(jobs)):
        if error:
            errors.append(f"{spot}: код не выполнился: {error}")
            continue
        values.setdefault(spot, (question, lang, []))[2].append(printed.strip())
    for spot, (question, lang, printed) in values.items():
        if question.get("type") == "match":
            expected = [option_text(right, lang).strip("`") for _, right in question["pairs"]]
        else:
            right = question["right"] if isinstance(question["right"], list) else [question["right"]]
            expected = [option_text(value, lang).strip("`") for value in right]
        got = printed if len(printed) == len(expected) else [" ".join(item.split()) for item in printed]
        clean = [" ".join(item.split()) for item in expected]
        if [" ".join(item.split()) for item in got] != clean:
            errors.append(f"{spot}: верный ответ {expected}, а запуск даёт {printed}")
        if question.get("type", "one") != "match":
            wrong = {" ".join(option_text(value, lang).strip("`").split()) for value in question["wrong"]}
            if wrong & {" ".join(item.split()) for item in printed}:
                errors.append(f"{spot}: среди неверных вариантов есть то, что даёт запуск: {printed}")
    return errors


def final_html(lang):
    exam = COURSE["exam"]
    questions = "\n".join(question_html(i, question, lang, "fin", exam=True) for i, question in enumerate(final(), 1))
    ids = {kind: " ".join(f"school-{n}-{i}" for n, data in lessons().items() for i, task in enumerate(data["tasks"], 1) if task.get("project") == kind)
           for kind in ("a", "b")}
    t = {key: pick(value, lang) for key, value in exam.items()}
    return f'''<section class="section" id="test" aria-labelledby="test-title">
<div class="container">
<div class="section-head reveal">
<h2 id="test-title">{t["title"]}</h2>
<p>{t["lead"]}</p>
</div>
<form class="quiz knowledge-check reveal" novalidate id="exam-form" data-store="school" data-cert-text="{html.escape(t["cert_text"])}" data-share-text="{html.escape(t["share_text"])}">
{questions}
<div class="quiz-actions tool-row"><button class="btn btn-primary" type="submit">{t["submit"]}</button><button class="btn btn-secondary" type="reset">{t["reset"]}</button></div>
<p class="check-score" role="status" aria-live="polite"></p>
</form>
</div>
</section>
<section class="section" id="certificate-section" aria-labelledby="cert-title">
<div class="container">
<div class="section-head reveal">
<h2 id="cert-title">{t["cert_title"]}</h2>
<p>{t["cert_lead"]}</p>
</div>
<ul class="list school-conditions" data-school-conditions data-a="{ids["a"]}" data-b="{ids["b"]}"><li>{t["cert_nojs"]}</li></ul>
<div class="panel stack-gap" id="certificate" hidden>
<h3>{t["cert_ready"]}</h3>
<p>{t["cert_about"]}</p>
<button class="btn btn-primary" type="button" id="cert-get">{t["cert_get"]}</button>
<div class="stack-gap" id="cert-body" hidden>
<label class="cert-field" for="cert-name">{t["cert_name"]} <input id="cert-name" name="cert-name" type="text" maxlength="60" autocomplete="name" placeholder="{html.escape(t["cert_placeholder"])}" aria-describedby="cert-name-note"></label>
<p class="note" id="cert-name-note">{t["cert_name_note"]}</p>
<canvas class="cert-canvas" id="cert-canvas" width="1200" height="630" role="img" aria-label="{html.escape(t["cert_canvas"])}"></canvas>
<div class="tool-row"><button class="btn btn-primary" type="button" id="cert-download">{t["cert_download"]}</button><button class="btn btn-secondary" type="button" id="cert-share">{t["cert_share"]}</button><button class="btn btn-secondary" type="button" id="cert-print-btn">{t["cert_print"]}</button></div>
<p class="note" id="cert-share-status" role="status" aria-live="polite"></p>
<p class="note">{t["cert_official"]}</p>
</div>
</div>
</div>
</section>
'''


def test_questions(data):
    """Вопросы теста по порядку: [(номер, вопрос)]; у вопросов с общим контекстом номера идут подряд."""
    out = []
    for item in data["questions"]:
        for question in item["questions"] if "context" in item else [item]:
            out.append((len(out) + 1, question))
    return out


def test_main(n, lang):
    data = tests()[n]
    info = {key: pick(value, lang) for key, value in TESTS_INFO.items()}
    body, number = [], 0
    for item in data["questions"]:
        if "context" in item:
            code = question_code(item, lang)
            shown = f'\n<div class="code-block quiz-code"><pre><code>{esc(code)}</code></pre></div>' if code else ""
            first, last = number + 1, number + len(item["questions"])
            group = []
            for question in item["questions"]:
                number += 1
                group.append(question_html(number, question, lang, f"t{n}q"))
            title = info["context"].format(a=first, b=last)
            body.append(f'<div class="test-context"><h3>{title}</h3>\n{markup(pick(item["context"], lang))}{shown}\n' + "\n".join(group) + "\n</div>")
        else:
            number += 1
            body.append(question_html(number, item, lang, f"t{n}q"))
    title = info["name"].format(n=n)
    others = "".join(f'<a class="btn btn-secondary" href="school-test-{i}.html">{info["name"].format(n=i)}</a>' for i in tests() if i != n)
    rules = "".join(f"<li>{inline(line)}</li>" for line in info["rules"].strip().split("\n"))
    return f'''<div class="page-band"><div class="container page-hero">
{crumbs(lang, (ui("course", lang), "school.html"), (title, None))}
<h1>{title}</h1>
<p class="lead">{info["lead"]}</p>
</div></div>
<section class="section" id="start" aria-labelledby="start-title" data-test-intro>
<div class="container">
<div class="section-head reveal">
<h2 id="start-title">{info["rules_title"]}</h2>
<p>{inline(pick(data["about"], lang))}</p>
</div>
<ul class="list">{rules}</ul>
<div class="tool-row stack-gap"><button class="btn btn-primary" type="button" data-test-start>{info["start"]}</button></div>
</div>
</section>
<section class="section" id="result" aria-labelledby="result-title" data-test-summary tabindex="-1" hidden>
<div class="container">
<div class="section-head">
<h2 id="result-title">{info["result"]}: <span data-test-score></span></h2>
<p data-test-note></p>
</div>
<p data-test-weak-title><strong>{info["weak"]}</strong></p>
<ul class="list" data-test-weak></ul>
<div class="tool-row stack-gap"><button class="btn btn-primary" type="button" data-test-again>{info["again"]}</button>{others}</div>
</div>
</section>
<section class="section" aria-label="{info["questions"]}">
<div class="container">
<div class="test-clock" data-test-clock hidden><strong role="timer" data-test-time>{info["minutes"]}:00</strong><span data-test-count></span></div>
<p class="visually-hidden" role="status" aria-live="polite" data-test-spoken></p>
<form class="quiz school-test" id="school-test" data-test="{n}" data-minutes="{info["minutes"]}" novalidate>
{chr(10).join(body)}
<div class="quiz-actions tool-row"><button class="btn btn-primary" type="submit" data-test-finish>{info["finish"]}</button></div>
</form>
</div>
</section>'''


# --- Страница курса -----------------------------------------------------------------------------------------------
def course_main(lang):
    c = {key: pick(value, lang) for key, value in COURSE.items() if isinstance(value, tuple) and len(value) == 2}
    first = min(lessons())
    blocks = []
    for i, block in enumerate(BLOCKS, 1):
        if not any(n in lessons() for n in block["lessons"]):
            continue
        blocks.append(f'''<section class="section" id="block-{i}" aria-labelledby="block-{i}-title" data-block="{i}">
<div class="container">
<div class="section-head reveal">
<h2 id="block-{i}-title">{ui("block", lang, n=i)}. {pick(block["title"], lang)}</h2>
<p>{pick(block["about"], lang)} <span data-block-count></span></p>
</div>
{lesson_list(block["lessons"], lang, count=True)}
</div>
</section>''')
    cards = ""
    if tests():
        items = "\n".join(f'<li><a href="school-test-{n}.html"><strong>{pick(TESTS_INFO["name"], lang).format(n=n)}</strong>'
                          f'<span>{inline(pick(data["about"], lang))}</span><small class="lesson-state" data-test-result="{n}"></small></a></li>' for n, data in tests().items())
        cards = f'''<section class="section" id="tests" aria-labelledby="tests-title">
<div class="container">
<div class="section-head reveal">
<h2 id="tests-title">{c["tests_title"]}</h2>
<p>{c["tests_lead"]}</p>
</div>
<ol class="course-list part-list">
{items}
</ol>
</div>
</section>
'''
    steps = "".join(f"<li>{inline(line)}</li>" for line in c["how"].strip().split("\n"))
    teacher = "".join(f"<li>{inline(line)}</li>" for line in c["teacher"].strip().split("\n"))
    certificate = (f'<a class="btn btn-primary" href="school-{TOTAL}.html#test">{c["cert_link"]}</a>' if TOTAL in lessons() else "")
    return f'''<div class="page-band"><div class="container page-hero">
{crumbs(lang, (ui("course", lang), None))}
<h1>{c["name"]}</h1>
<p class="lead">{c["lead"].format(tasks=task_total())}</p>
<div class="tool-row"><a class="btn btn-primary" href="school-{first}.html" data-school-next>{c["start"]}</a></div>
{progress_box(lang, reset=True)}
</div></div>
<div data-school data-progress-list="school">
<section class="section" id="how" aria-labelledby="how-title">
<div class="container">
<div class="section-head reveal">
<h2 id="how-title">{c["how_title"]}</h2>
<p>{c["how_lead"]}</p>
</div>
<ul class="list">{steps}</ul>
</div>
</section>
{chr(10).join(blocks)}
{cards}</div>
<section class="section" id="teachers" aria-labelledby="teachers-title">
<div class="container">
<div class="section-head reveal">
<h2 id="teachers-title">{c["teacher_title"]}</h2>
<p>{c["teacher_lead"]}</p>
</div>
<ul class="list">{teacher}</ul>
</div>
</section>
<section class="section" aria-labelledby="cert-title">
<div class="container">
<div class="cta-panel"><div><h2 id="cert-title">{c["cert_title"]}</h2><p class="lead cta-lead">{c["cert_lead"]}</p></div>
<div class="cta-actions">{certificate}<a class="btn btn-secondary" href="ent.html">{c["ent_link"]}</a></div></div>
</div>
</section>'''


# --- Страница целиком ---------------------------------------------------------------------------------------------
# Шапка, подвал, <head> и скрипты берутся с готовой страницы урока «Python с нуля», остальное дописывает layout.apply
SKELETON = "start-2.html"
MARK = "<!-- Страницу собирает tools/build_course.py из tools/course/. Правьте данные, а не этот файл. -->"


def wrap(slug, lang, main, band, toc=False):
    import layout  # tools/layout.py сам берёт отсюда названия страниц: импорт наверху замкнулся бы в круг
    folder = "" if lang == "ru" else lang + "/"
    prefix = "" if lang == "ru" else "../"
    source = (ROOT / folder / SKELETON).read_text(encoding="utf-8")
    source = re.sub(r"^<!-- Перевод собран .*? -->\n", "", source, flags=re.M)
    head, _, rest = source.partition("  <main ")
    tail = rest.partition("</main>")[2]
    head = head.replace("<!doctype html>\n", "<!doctype html>\n" + MARK + "\n", 1)
    head = re.sub(r'<body[^>]*>', f'<body data-band="{band}" id="top"{"" if toc else " data-no-toc"}>', head, count=1)
    colour = {"yellow": "#ffd249", "pink": "#ffc4ef", "cyan": "#a4f6f8", "orange": "#f9a21f"}[band]
    head = re.sub(r'(<meta name="theme-color" content=")[^"]*', lambda m: m.group(1) + colour, head, count=1)
    tail = tail.replace(f'<script src="{prefix}features.js"></script>',
                        f'<script src="{prefix}features.js"></script>\n  <script src="{prefix}assets/school.js"></script>', 1)
    text = f'{head}  <main id="content" data-pagefind-body class="page" tabindex="-1">\n{main}\n</main>{tail}'
    path = ROOT / folder / slug
    return path, layout.apply(path, text)[1]


def outputs_for(n):
    """Запуск примеров и эталонных решений урока на двух языках: {язык: (выводы примеров, выводы решений)}."""
    data = lessons()[n]
    parts = [(i, part) for i, part in enumerate(data["parts"])] + [("life", data["life"])]
    jobs, keys = [], []
    for lang in LANGS:
        for key, part in parts:
            if part.get("code"):
                change = translator(part.get("ru")) if lang == "ru" else (lambda text: text)
                jobs.append((change(part["code"]), [change(line) for line in part.get("input", [])], {}))
                keys.append((lang, "part", key))
        for i, item in enumerate(data["mistakes"]):
            if item.get("code"):
                change = translator(item.get("ru")) if lang == "ru" else (lambda text: text)
                jobs.append((change(item["code"]), [change(line) for line in item.get("input", [])], {}))
                keys.append((lang, "mistake", i))
        for i, task in enumerate(data["tasks"], 1):
            if task.get("input"):
                change = translator(task.get("ru")) if lang == "ru" else (lambda text: text)
                # Приглашение input() в пример вывода не входит: ученик может написать любое
                jobs.append((re.sub(r"\binput\(", "__quiet(", change(task["solution"])), [change(line) for line in task["input"]],
                             deep(task.get("files", {}), change)))
                keys.append((lang, "task", i))
    quiet = "def __quiet(prompt='', __rest=iter({lines!r})):\n    return next(__rest)\n"
    jobs = [(quiet.format(lines=lines) + code if "__quiet(" in code else code, lines, files) for code, lines, files in jobs]
    found = {lang: ({}, {}) for lang in LANGS}
    errors = []
    for (lang, kind, key), (printed, error) in zip(keys, run_jobs(jobs)):
        if kind == "mistake":
            text = pick(data["mistakes"][key]["text"], lang)
            if "{error}" in text and not error:
                errors.append(f"урок {n}, {lang}, частая ошибка {key + 1}: код должен падать, а он выполнился")
            if "{output}" in text and error:
                errors.append(f"урок {n}, {lang}, частая ошибка {key + 1}: код должен напечатать ответ, а он упал: {error.strip().splitlines()[-1]}")
            found[lang][0][f"mistake-{key}"] = error.strip().splitlines()[-1] if error else printed.strip()
            continue
        if error:
            errors.append(f"урок {n}, {lang}, {'пример' if kind == 'part' else 'решение'} {key}: {error.strip().splitlines()[-1]}")
        elif kind == "part" and not printed.strip():
            errors.append(f"урок {n}, {lang}, пример {key}: ничего не напечатал")
        found[lang][0 if kind == "part" else 1][key] = printed
    return found, errors


def check_answers(n):
    """Эталонные решения проходят свои проверки, стартовый код — нет (быстрая проверка для --lint; в CI — check_tasks.py)."""
    checker = (ROOT / "assets" / "checker.py").read_text(encoding="utf-8")
    script = checker + r'''
import json as _json, io as _io, os as _os, tempfile as _tempfile
_out = []
for code, tests, lang in _json.loads(_os.environ["COURSE_JOBS"]) if "COURSE_JOBS" in _os.environ else _json.load(open(_os.sys.argv[1], encoding="utf-8")):
    with _tempfile.TemporaryDirectory() as folder:
        _os.chdir(folder)
        keep = _os.sys.stdout
        _os.sys.stdout = _io.StringIO()
        try:
            check(code, tests, lang)
            error = None
        except BaseException as problem:
            error = f"{type(problem).__name__}: {problem}"
        finally:
            _os.sys.stdout = keep
        _os.chdir(_tempfile.gettempdir())
    _out.append(error)
print(_json.dumps(_out))
'''
    jobs, keys = [], []
    for lang in LANGS:
        for i, task in enumerate(lessons()[n]["tasks"], 1):
            change = translator(task.get("ru")) if lang == "ru" else (lambda text: text)
            for kind in ("solution", "starter"):
                jobs.append((change(task[kind]), tests_code(task, lang), lang))
                keys.append((lang, i, kind))
    with tempfile.TemporaryDirectory() as folder:
        source, data = Path(folder) / "run.py", Path(folder) / "jobs.json"
        source.write_text(script, encoding="utf-8")
        data.write_text(json.dumps(jobs), encoding="utf-8")
        result = subprocess.run([sys.executable, "-I", "-X", "utf8", str(source), str(data)], capture_output=True, text=True,
                                encoding="utf-8", timeout=120, cwd=tempfile.gettempdir())
    if result.returncode:
        return [f"урок {n}: проверка задач не запустилась: {result.stderr[-800:]}"]
    errors = []
    for (lang, i, kind), error in zip(keys, json.loads(result.stdout.splitlines()[-1])):
        if kind == "solution" and error:
            errors.append(f"урок {n} задача {i} ({lang}): решение не проходит проверки: {error}")
        if kind == "starter" and not error:
            errors.append(f"урок {n} задача {i} ({lang}): стартовый код уже проходит проверки")
    return errors


def lint(numbers=None, answers=True, quizzes=None):
    """Все ошибки в данных курса. numbers — только эти уроки, quizzes — только эти тесты ("test1", "final")."""
    errors = []
    chosen = [] if quizzes and not numbers else [n for n in lessons() if not numbers or n in numbers]
    for n in chosen:
        errors += check_lesson(n, lessons()[n])
    if errors:
        return errors, {}
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 2)) as pool:
        results = dict(zip(chosen, pool.map(outputs_for, chosen)))
        if answers:
            for found in pool.map(check_answers, chosen):
                errors += found
    for n in chosen:
        errors += results[n][1]
    if quizzes or not numbers:
        for n, data in tests().items():
            if quizzes and f"test{n}" not in quizzes:
                continue
            allow_same(data)
            questions = test_questions(data)
            for number, question in questions:
                check_question(f"тест {n}, вопрос {number}", question, errors)
            errors += shape_errors(n, questions) + answer_errors(f"тест {n}", questions) + context_errors(n, data)
        questions = [] if quizzes and "final" not in quizzes else list(enumerate(final(), 1))
        for number, question in questions:
            check_question(f"итоговый тест, вопрос {number}", question, errors)
        errors += answer_errors("итоговый тест", questions)
        if questions and len(questions) != 20:
            errors.append(f"итоговый тест: вопросов {len(final())}, нужно 20")
    return errors, {n: results[n][0] for n in chosen}


def shape_errors(n, questions):
    """Пробный тест — половина варианта ЕНТ: 12 одиночных, 3 по контексту, 3 на несколько ответов, 2 на соответствие."""
    kinds = [question.get("type", "one") for _, question in questions]
    want = {"one": 12, "context": 3, "many": 3, "match": 2}
    got = {kind: kinds.count(kind) for kind in want}
    return [] if got == want else [f"тест {n}: заданий по видам {got}, нужно {want}"]


def context_errors(n, data):
    """Общее условие группы вопросов: перевод на месте, код из условия выполняется на обоих языках."""
    errors, jobs, plan = [], [], []
    for item in data["questions"]:
        if "context" not in item:
            continue
        check_pair(item["context"], f"тест {n}, общее условие", errors)
        if item.get("code"):
            change = translator(item.get("ru"))
            check_translation(item["code"], change(item["code"]), item.get("ru", []), f"тест {n}, общее условие", errors)
            for lang in LANGS:
                jobs.append((change(item["code"]) if lang == "ru" else item["code"], [], {}))
                plan.append(lang)
    for lang, (_, error) in zip(plan, run_jobs(jobs)):
        if error:
            errors.append(f"тест {n}, общее условие ({lang}): код не выполнился: {error}")
    return errors


def build():
    """{путь: текст} всех страниц курса. Ошибки в данных — CourseError."""
    errors, outputs = lint(answers=False)
    if errors:
        raise CourseError("\n".join(errors))
    pages = {}
    for lang in LANGS:
        path, text = wrap("school.html", lang, course_main(lang), "yellow", toc=True)
        pages[path] = text
        for n in lessons():
            examples, samples = outputs[n][lang]
            path, text = wrap(f"school-{n}.html", lang, lesson_main(n, lang, examples, samples), BLOCKS[block_of(n) - 1]["band"])
            pages[path] = text
        for n in tests():
            path, text = wrap(f"school-test-{n}.html", lang, test_main(n, lang), "cyan")
            pages[path] = text
    return pages


def main():
    if "--lint" in sys.argv:
        numbers = [int(a) for a in sys.argv if a.isdigit()]
        quizzes = [a for a in sys.argv if re.fullmatch(r"test\d|final", a)]
        ONLY.update(numbers)
        QUIZZES.update(quizzes)
        errors, _ = lint(numbers, quizzes=quizzes)
        lost = sorted(ONLY - lessons().keys()) if numbers else []
        if lost:
            errors.append(f"нет файлов уроков: {lost}")
        lost = [name for name in quizzes if not (DATA / f"{name}.py").exists()]
        if lost:
            errors.append(f"нет файлов тестов: {lost}")
        print("\n".join(errors) if errors else f"{'Уроки' if numbers else 'Тесты' if quizzes else 'Весь курс'} {numbers + quizzes or ''}: ошибок нет")
        return 1 if errors else 0
    pages = build()
    if "--check" not in sys.argv:
        # Страница узнаёт о своём переводе по файлу: новые файлы создаём пустыми до сборки
        fresh = [path for path in pages if not path.exists()]
        if fresh:
            for path in fresh:
                path.write_text(pages[path], encoding="utf-8", newline="\n")
            pages = build()
    changed = [path for path, text in pages.items() if not path.exists() or path.read_text(encoding="utf-8") != text]
    if "--check" in sys.argv:
        if changed:
            print("Страницы курса отстали от tools/course/, запустите python tools/build_course.py:")
            print("\n".join("  " + path.relative_to(ROOT).as_posix() for path in changed))
            return 1
        print(f"Страницы курса актуальны: {len(pages)}")
        return 0
    for path in changed:
        path.write_text(pages[path], encoding="utf-8", newline="\n")
    print(f"Страниц курса: {len(pages)}, обновлено: {len(changed)}, уроков: {len(lessons())}, задач: {task_total()}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except CourseError as error:
        print(error)
        sys.exit(1)
