# Проверка задач PyWeb Guide. Работает в браузере (Pyodide) и в tools/check_tasks.py.
#
# Тесты задачи — обычный код Python. Каждая проверка записывается так:
#     case('greet("Анна")', "Привет, Анна!", "подсказка")
# Первый аргумент — выражение, которое вычисляется в коде ученика, второй — ожидаемый ответ.
# Если ответ не совпал, ученик видит выражение, ожидаемый и полученный результат.
# Что программа напечатала, возвращает printed(): case('printed()', "Привет!") — для первых уроков,
# где ученик знает print, но ещё не знает функций.
# printed_with(number=8) запускает код ученика ещё раз, заменив первую строку «number = …» на «number = 8»,
# и возвращает, что он напечатал: так тест видит, что решение работает не для одного числа.
# Задача с input(): тесты начинаются со строки «# input: ["5", "7"]» — это значения для запуска, который видит ученик.
# typed("8", "2") запускает его код ещё раз с другими значениями и возвращает, что напечатал print().
# Приглашение input("…") в ответ не входит: ученик может написать любое.
# Задача с файлами: строка «# files: {"marks.txt": "5\\n4\\n"}» — эти файлы появятся до запуска, в чистой папке.
# printed_files({"marks.txt": "3\\n"}) запускает код ещё раз с другим содержимым и возвращает, что он напечатал.
# written("result.txt") возвращает то, что программа записала в файл.
import ast
import contextlib
import io
import json
import os
import re
import sys
import tempfile

LABELS = {
    "ru": ("Проверка", "Ожидалось", "Получено", "Подсказка", "ошибка", "в коде нет строки «{} = …»",
           "Введено", "input() вызван больше раз, чем введено значений", "Проверяем вывод программы", "Вывод при {}",
           "ничего", "Отличаются только пробелы или переносы строк.", "Вывод, если в файле {}: {}",
           "Содержимое файла {}", "файл {} не создан",
           "Код напечатал слишком много и был остановлен. Возможно, в нём бесконечный цикл."),
    "kk": ("Тексеру", "Күтілгені", "Алынғаны", "Кеңес", "қате", "кодта «{} = …» жолы жоқ",
           "Енгізілді", "input() енгізілген мәндер санынан көп рет шақырылды", "Бағдарламаның шығарғанын тексереміз", "{} болғандағы нәтиже",
           "ештеңе", "Айырмашылық тек бос орындарда немесе жол ауысуында.", "{} файлында мынау болғандағы нәтиже: {}",
           "{} файлының мазмұны", "{} файлы жасалмаған",
           "Код тым көп мәтін шығарғандықтан тоқтатылды. Мүмкін, онда шексіз цикл бар."),
    "en": ("Check", "Expected", "Got", "Hint", "error", 'the code has no line "{} = …"',
           "Typed", "input() was called more times than there are values", "Checking what the program prints", "Output with {}",
           "nothing", "Only spaces or line breaks differ.", "Output when {} contains: {}",
           "Contents of {}", "the file {} was not created",
           "The code printed too much and was stopped. It may contain an endless loop."),
}
ROOM = 200_000  # знаков вывода на один запуск, как на странице (features.js)


class CaseFailed(AssertionError):
    pass


VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def html_helpers(code):
    """Для HTML-задач (тесты начинаются с «# html»): код ученика — разметка, а не Python.
    count("li") — сколько тегов, text("h1") — текст внутри, attr("a", "href") — атрибут, style() — весь CSS."""
    from html.parser import HTMLParser

    elements, stack = [], []

    class Page(HTMLParser):
        def handle_starttag(self, tag, attrs):
            item = {"tag": tag, "attrs": dict(attrs), "text": ""}
            elements.append(item)
            if tag not in VOID:
                stack.append(item)

        def handle_endtag(self, tag):
            for i in range(len(stack) - 1, -1, -1):
                if stack[i]["tag"] == tag:
                    del stack[i:]
                    break

        def handle_data(self, data):
            for item in stack:
                item["text"] += data

    parser = Page(convert_charrefs=True)
    parser.feed(code)
    parser.close()  # иначе хвост без закрывающего тега или сущности остаётся в буфере и не попадает в разбор

    def found(name):
        return [e for e in elements if e["tag"] == name]

    def text(name, i=0):
        items = found(name)
        return " ".join(items[i]["text"].split()) if len(items) > i else None

    def attr(name, key, i=0):
        items = found(name)
        return items[i]["attrs"].get(key) if len(items) > i else None

    def style():
        # Закомментированные правила /* ... */ не считаются: ни как ответ, ни как помеха настоящему правилу
        css = re.sub(r"/\*[\s\S]*?\*/", " ", " ".join(e["text"] for e in found("style")))
        return " ".join(css.split()).lower()

    return {"page": code, "count": lambda name: len(found(name)), "text": text, "attr": attr, "style": style}


INPUT_LINE = re.compile(r"^# input: (\[.*\])[ \t]*$", re.M)
FILES_LINE = re.compile(r"^# files: (\{.*\})[ \t]*$", re.M)


def reader(lines, words, echo=None):
    """input() с готовыми ответами: отдаёт строки по одной. echo показывает приглашение и ответ, как терминал."""
    rest = iter(lines)

    def read(prompt=""):
        try:
            value = str(next(rest))
        except StopIteration:
            raise EOFError(words[7]) from None
        if echo:
            echo(f"{prompt}{value}\n")
        return value

    return read


class Paper(io.StringIO):
    """Вывод при запуске с другими данными: бесконечный цикл с print останавливаем, пока он не занял всю память."""

    def __init__(self, words):
        super().__init__()
        self.words = words

    def write(self, text):
        if self.tell() + len(text) > ROOM:
            raise RuntimeError(self.words[15])
        return super().write(text)


def asked(expr, words):
    """Что проверяли, словами: «Введено: 5, 7», «Вывод при a = 10». None, если проверка не про вывод программы."""
    try:
        call = ast.parse(expr, mode="eval").body
        name = call.func.id
        if name == "printed":
            return words[8]
        if name == "printed_with":
            return words[9].format(", ".join(f"{item.arg} = {ast.literal_eval(item.value)!r}" for item in call.keywords))
        if name == "printed_files":
            found = ast.literal_eval(call.args[0])
            return words[12].format(", ".join(found), "; ".join(" / ".join(text.strip().split("\n")) for text in found.values()))
        if name == "written":
            return words[13].format(ast.literal_eval(call.args[0]))
        if name == "typed":
            return f"{words[6]}: " + ", ".join(str(ast.literal_eval(item)) for item in call.args)
    except (SyntaxError, ValueError, AttributeError):
        pass
    return None


def tidy(text):
    """Вывод программы без пробелов в конце строк и пустых строк в конце: print(…, end=" ") — не ошибка"""
    return "\n".join(line.rstrip() for line in text.rstrip().split("\n"))


def check(code, tests, lang="ru"):
    """Запустить код ученика и проверки. Задача с файлами («# files: {…}») выполняется в чистой папке."""
    found = FILES_LINE.search(tests)
    if not found:
        return run_check(code, tests, lang)
    home = os.getcwd()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        os.chdir(folder)
        try:
            return run_check(code, tests, lang, json.loads(found.group(1)))
        finally:
            os.chdir(home)


def put_files(files):
    """Файлы задачи — как в начале: то, что записал прошлый запуск, на проверку влиять не должно."""
    if files is None:
        return
    for name in os.listdir():
        with contextlib.suppress(OSError):
            os.remove(name)
    for name, text in files.items():
        with open(name, "w", encoding="utf-8", newline="\n") as file:
            file.write(text)


def run_check(code, tests, lang, files=None):
    words = LABELS.get(lang, LABELS["ru"])
    # exec и eval здесь намеренно: это код самого ученика и тесты с сайта, всё выполняется
    # в его браузере (Pyodide) или в CI, чужие данные сюда не попадают
    ns: dict[str, object] = {"__name__": "__main__"}
    if tests.lstrip().startswith("# html"):
        # HTML-задача: разметку не выполняем, а разбираем
        ns.update(html_helpers(code))
    else:
        # Вывод ученика копируется: на экран он попадает как обычно, а копия нужна printed()
        printed_parts = []
        real_stdout = sys.stdout

        class Copy:
            def write(self, text):
                printed_parts.append(text)
                return real_stdout.write(text)

            def flush(self):
                real_stdout.flush()

        put_files(files)
        sample = INPUT_LINE.search(tests)
        if sample:
            ns["input"] = reader(json.loads(sample.group(1)), words, real_stdout.write)
        sys.stdout = Copy()
        try:
            exec(compile(code, "<code>", "exec"), ns)
        finally:
            sys.stdout = real_stdout
        ns["printed"] = lambda: tidy("".join(printed_parts))

        def again(source, **names):
            """Запустить программу ещё раз и вернуть то, что она напечатала"""
            out = Paper(words)
            with contextlib.redirect_stdout(out):
                exec(compile(source, "<code>", "exec"), {"__name__": "__main__", **names})
            return tidy(out.getvalue())

        def printed_with(**values):
            changed = code
            for name, value in values.items():
                found = re.search(rf"^{re.escape(name)}[ \t]*=(?!=).*$", changed, re.M)
                if not found:
                    raise LookupError(words[5].format(name))
                changed = changed[:found.start()] + f"{name} = {value!r}" + changed[found.end():]
            put_files(files)
            return again(changed)

        ns["printed_with"] = printed_with

        def typed(*lines):
            put_files(files)
            return again(code, input=reader(lines, words))

        ns["typed"] = typed

        def printed_files(other):
            """Вывод программы, если в файлах задачи другое содержимое: готовый ответ в коде так не пройдёт"""
            put_files({**(files or {}), **other})
            return again(code)

        ns["printed_files"] = printed_files

        def written(name):
            """Что программа записала в файл. Перенос строки в самом конце не считается"""
            if not os.path.exists(name):
                raise LookupError(words[14].format(name))
            with open(name, encoding="utf-8") as file:
                return tidy(file.read())

        ns["written"] = written

    def case(expr, expected, hint=""):
        got = None
        try:
            got = eval(expr, ns)
            # В Python True == 1 и False == 0: функция, вернувшая 1 вместо True (или наоборот), не должна проходить
            ok = got == expected and (type(got) is bool) == (type(expected) is bool)
            shown = repr(got)
        except Exception as error:  # ошибка в коде ученика тоже ответ, её надо показать
            ok = False
            shown = f"{words[4]} {type(error).__name__}: {error}"
        if not ok:
            question = asked(expr, words)
            lines = [question or f"{words[0]}: {expr}", f"{words[1]}: {expected!r}", f"{words[2]}: {shown}"]
            if question and isinstance(expected, str) and isinstance(got, str):
                if got.split() == expected.split():
                    # Кавычки остаются: без них разницы в пробелах не видно
                    lines.append(words[11])
                else:
                    # Текст программы показываем как на экране, а не с кавычками и \\n
                    lines[1:] = [f"{label}:" + ("\n" if "\n" in text else " ") + (text or words[10])
                                 for label, text in ((words[1], expected), (words[2], got))]
            if hint:
                lines.append(f"{words[3]}: {hint}")
            raise CaseFailed("\n".join(lines))

    ns["case"] = case
    exec(compile(tests, "<tests>", "exec"), ns)
