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
import contextlib
import io
import re
import sys

LABELS = {
    "ru": ("Проверка", "Ожидалось", "Получено", "Подсказка", "ошибка", "в коде нет строки «{} = …»"),
    "kk": ("Тексеру", "Күтілгені", "Алынғаны", "Кеңес", "қате", "кодта «{} = …» жолы жоқ"),
    "en": ("Check", "Expected", "Got", "Hint", "error", 'the code has no line "{} = …"'),
}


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


def check(code, tests, lang="ru"):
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

        sys.stdout = Copy()
        try:
            exec(compile(code, "<code>", "exec"), ns)
        finally:
            sys.stdout = real_stdout
        ns["printed"] = lambda: "".join(printed_parts).rstrip("\n")

        def printed_with(**values):
            changed = code
            for name, value in values.items():
                found = re.search(rf"^{re.escape(name)}[ \t]*=(?!=).*$", changed, re.M)
                if not found:
                    raise LookupError(words[5].format(name))
                changed = changed[:found.start()] + f"{name} = {value!r}" + changed[found.end():]
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                exec(compile(changed, "<code>", "exec"), {"__name__": "__main__"})
            return out.getvalue().rstrip("\n")

        ns["printed_with"] = printed_with

    def case(expr, expected, hint=""):
        try:
            got = eval(expr, ns)
            # В Python True == 1 и False == 0: функция, вернувшая 1 вместо True (или наоборот), не должна проходить
            ok = got == expected and (type(got) is bool) == (type(expected) is bool)
            shown = repr(got)
        except Exception as error:  # ошибка в коде ученика тоже ответ, её надо показать
            ok = False
            shown = f"{words[4]} {type(error).__name__}: {error}"
        if not ok:
            lines = [f"{words[0]}: {expr}", f"{words[1]}: {expected!r}", f"{words[2]}: {shown}"]
            if hint:
                lines.append(f"{words[3]}: {hint}")
            raise CaseFailed("\n".join(lines))

    ns["case"] = case
    exec(compile(tests, "<tests>", "exec"), ns)
