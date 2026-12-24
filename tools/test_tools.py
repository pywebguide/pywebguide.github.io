"""Тесты инструментов сборки: python tools/test_tools.py"""
import contextlib
import io
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "assets"))

import build_course  # noqa: E402
import build_practice  # noqa: E402
import build_sw  # noqa: E402
import check_site  # noqa: E402
import checker  # noqa: E402
import codeblocks  # noqa: E402
import indexnow  # noqa: E402
import layout  # noqa: E402
import sync_examples  # noqa: E402
import translate  # noqa: E402


class CodeBlocks(unittest.TestCase):
    def parse(self, html):
        parser = codeblocks.Blocks()
        parser.feed(html)
        return parser.blocks

    def test_label_code_and_run_flag(self):
        blocks = self.parse('<div class="code-block" data-run><div class="code-head"><span>app.py</span>'
                            '<button>Копировать</button></div><pre><code>print(&quot;a&quot;)\nx = 1 &lt; 2</code></pre></div>'
                            '<div class="code-block"><span>Терминал</span><pre><code>pip install flask</code></pre></div>')
        self.assertEqual([(b["label"], b["run"]) for b in blocks], [("app.py", True), ("Терминал", False)])
        self.assertEqual(blocks[0]["code"], 'print("a")\nx = 1 < 2')

    def test_nested_div_does_not_close_block_early(self):
        blocks = self.parse('<div class="code-block"><div><span>a.py</span></div><pre><code>x</code></pre></div><p><code>y</code></p>')
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0]["code"], "x")


class SiteLinks(unittest.TestCase):
    def test_resolve(self):
        self.assertEqual(check_site.resolve("about.html", "styles.css"), "styles.css")
        self.assertEqual(check_site.resolve("kk/about.html", "../styles.css"), "styles.css")
        self.assertEqual(check_site.resolve("kk/about.html", "start.html"), "kk/start.html")
        self.assertEqual(check_site.resolve("en/index.html", "/"), "index.html")
        self.assertEqual(check_site.resolve("404.html", "index.html"), "index.html")
        self.assertTrue(check_site.resolve("about.html", "../secret.txt").startswith(".."))


class Layout(unittest.TestCase):
    def test_href_between_languages(self):
        self.assertEqual(layout.href("ru", "ru", "a.html"), "a.html")
        self.assertEqual(layout.href("ru", "kk", "a.html"), "kk/a.html")
        self.assertEqual(layout.href("kk", "ru", "a.html"), "../a.html")
        self.assertEqual(layout.href("kk", "en", "a.html"), "../en/a.html")

    def test_every_page_has_a_name_in_three_languages(self):
        for slug in (p.name for p in ROOT.glob("*.html") if p.name != "404.html" and not layout.is_service(p)):
            self.assertIn(slug, layout.NAMES)
            self.assertEqual(len(layout.NAMES[slug]), 3)

    def test_apply_is_stable(self):
        path = ROOT / "about.html"
        _, once = layout.apply(path)
        _, twice = layout.apply(path, once)
        self.assertEqual(once, twice)

    def test_verification_tags_only_when_code_is_set(self):
        saved = dict(layout.SEO["verification"])
        try:
            layout.SEO["verification"].update(google="", yandex="")
            self.assertNotIn("verification", layout.head_html("ru", "index.html"))
            layout.SEO["verification"].update(google="abc123", yandex="")
            head = layout.head_html("ru", "index.html")
            self.assertIn('<meta name="google-site-verification" content="abc123">', head)
            self.assertNotIn("yandex-verification", head)
            self.assertNotIn("verification", layout.head_html("ru", "about.html"))
        finally:
            layout.SEO["verification"].update(saved)

    def test_404_is_noindex_without_canonical(self):
        head = layout.head_html("en", "404.html")
        self.assertIn('<meta name="robots" content="noindex">', head)
        self.assertNotIn("canonical", head)
        self.assertIn("assets/og/en/404.png", head)

    def test_faq_takes_visible_questions_and_answers(self):
        page = ('<section class="section faq" id="errors"><details><summary>Ошибка <code>x</code></summary>'
                '<p>Выполните <code>py -m venv .venv</code>, потом <a href="a.html">шаг 2</a>.</p></details></section>'
                '<section class="section faq" aria-label="Словарь"><details><summary>Термин</summary><p>Не FAQ</p></details></section>')
        self.assertEqual(layout.faq(page), [("Ошибка x", "Выполните py -m venv .venv, потом шаг 2.")])

    def test_breadcrumbs_follow_visible_trail(self):
        page = '<nav class="breadcrumb" aria-label="x"><a href="index.html">Басты бет</a><span aria-hidden="true">/</span><span>Git</span></nav>'
        self.assertEqual(layout.breadcrumbs(page, "kk", "git.html"),
                         [("Басты бет", "https://pywebguide.github.io/kk/"), ("Git", "https://pywebguide.github.io/kk/git.html")])

    def test_service_files_are_not_pages(self):
        self.assertTrue(layout.is_service("google782fb83ab40c9a14.html"))
        self.assertTrue(layout.is_service("yandex_0123abcd.html"))
        self.assertFalse(layout.is_service("glossary.html"))
        self.assertFalse(any(layout.is_service(p) for p in layout.pages()))


class Translate(unittest.TestCase):
    def test_norm_ignores_spaces_and_dates(self):
        a = translate.norm('Обновлено:\n   <time datetime="2026-11-09">09.11.2026</time>')
        b = translate.norm('Обновлено: <time datetime="2026-11-10">10.11.2026</time>')
        self.assertEqual(a, b)

    def test_parse_finds_text_and_attributes_but_skips_code(self):
        source = ('<html lang="ru"><body><main><p>Привет, <b>мир</b>!</p><pre><code>print("код не переводится")</code></pre>'
                  '<img src="a.png" alt="Схема запроса"><p>No Cyrillic here</p></main></body></html>')
        units = translate.parse(source)
        found = [(kind, text) for kind, _, _, text, _ in units]
        self.assertIn(("text", "Привет, <b>мир</b>!"), found)
        self.assertIn(("attr", "Схема запроса"), found)
        self.assertFalse(any("код не переводится" in text or "No Cyrillic" in text for _, text in found))
        for _, start, end, text, _ in units:
            self.assertEqual(source[start:end], text)

    def test_tags_of_compares_markup_only(self):
        self.assertEqual(translate.tags_of("Напишите <code>x</code> и <a href=\"a.html\">сюда</a>"),
                         translate.tags_of("<a href=\"a.html\">Here</a>: write <code>x</code>"))
        self.assertNotEqual(translate.tags_of("<code>x</code>"), translate.tags_of("<b>x</b>"))
        # Ссылка на MDN в английском переводе ведёт на английскую версию
        self.assertEqual(translate.tags_of('<a href="https://developer.mozilla.org/ru/docs/Web">MDN</a>', "en"),
                         translate.tags_of('<a href="https://developer.mozilla.org/en-US/docs/Web">MDN</a>'))

    def test_localize_links(self):
        page = translate.localize_links('<a href="about.html#top">a</a><img src="assets/x.png"><a href="https://example.com">b</a><a href="#id">c</a>')
        self.assertIn('<a href="../about.html#top" hreflang="ru">', page)
        self.assertIn('<img src="../assets/x.png">', page)
        self.assertIn('<a href="https://example.com">', page)
        self.assertIn('<a href="#id">', page)

    def test_memory_keeps_markup_of_the_original(self):
        for lang in ("kk", "en"):
            for key, value in translate.load(lang).items():
                self.assertEqual(translate.tags_of(key, lang), translate.tags_of(value), f"{lang}: {key[:60]}")


class Practice(unittest.TestCase):
    def test_sections_and_tasks_match(self):
        listed = [slug for section in build_practice.SECTIONS for slug in section["tasks"]]
        self.assertEqual(len(listed), len(set(listed)), "задача стоит в двух разделах")
        self.assertEqual(set(listed), set(build_practice.TASKS))

    def test_every_task_is_translated(self):
        data = json.loads((ROOT / "tools" / "i18n" / "practice.json").read_text(encoding="utf-8"))
        for lang in ("kk", "en"):
            for slug, task in build_practice.TASKS.items():
                tr = data[lang]["tasks"].get(slug)
                self.assertIsNotNone(tr, f"{lang}: нет перевода задачи {slug}")
                self.assertTrue(tr["title"] and tr["text"], f"{lang}/{slug}")
                self.assertEqual(len(tr["hints"]), len(task["hints"]["ru"]), f"{lang}/{slug}: число подсказок")

    def test_translated_page_has_no_russian_task_text(self):
        page = build_practice.build("en")
        for slug, task in build_practice.TASKS.items():
            self.assertNotIn(task["title"]["ru"] + "</h3>", page, slug)


class PythonInBrowser(unittest.TestCase):
    def test_progress_total_matches_the_local_copy(self):
        # Знаменатель прогресса загрузки и копия Pyodide на сайте — одной версии и одного размера
        import re
        source = (ROOT / "features.js").read_text(encoding="utf-8")
        version = re.search(r'ROOT \+ "assets/pyodide/(v[\d.]+)/"', source).group(1)
        self.assertIn(f"/pyodide/{version}/full/", source)
        folder = ROOT / "assets" / "pyodide" / version
        expected = sum((folder / name).stat().st_size for name in ("pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"))
        self.assertEqual(int(re.search(r"const PYODIDE_BYTES = (\d+);", source).group(1)), expected)

    def test_flask_wheels_are_on_the_site(self):
        import re
        source = (ROOT / "features.js").read_text(encoding="utf-8")
        names = re.search(r'\["flask-[^\]]+\]', source).group(0)
        for name in re.findall(r'"([\w.-]+)"', names):
            self.assertTrue((ROOT / "assets" / "wheels" / f"{name}-py3-none-any.whl").is_file(), name)


class Images(unittest.TestCase):
    def test_srcset_is_added_once_with_the_right_prefix(self):
        tag = '<p><img class="band-picture" src="../assets/img/eniac.webp" width="900" height="617" alt="x" loading="lazy"></p>'
        once = layout.add_srcset(tag)
        self.assertEqual(once, layout.add_srcset(once))
        self.assertIn('srcset="../assets/img/eniac-400.webp 400w, ../assets/img/eniac.webp 900w"', once)
        self.assertIn('sizes="(max-width: 1020px) calc(100vw - 32px), 545px"', once)
        self.assertIn('loading="lazy"', once)

    def test_screenshot_with_language_gets_its_own_copies(self):
        # Скриншоты kk/ и en/ — имя.kk.webp: srcset из их копий, а не из русских
        tag = '<img src="../assets/img/project/flask-step4.kk.webp" width="1120" height="340" alt="x">'
        out = layout.add_srcset(tag)
        self.assertIn("../assets/img/project/flask-step4.kk-400.webp 400w", out)
        self.assertNotIn("flask-step4-400.webp", out)

    def test_srcset_does_not_change_the_page_date(self):
        page = '<main id="content"><img src="assets/img/eniac.webp" alt="x"></main>'
        self.assertEqual(layout.main_hash(page), layout.main_hash(layout.add_srcset(page)))


class TaskCounts(unittest.TestCase):
    """Число задач в тексте страниц, в tools/seo.json и README.md берётся из tools/build_practice.py."""

    def test_russian_word_agrees_with_number(self):
        cases = {1: "задача", 2: "задачи", 5: "задач", 11: "задач", 21: "задача", 22: "задачи", 112: "задач", 197: "задач", 201: "задача"}
        self.assertEqual({n: layout.agree(n, "задач", "ru") for n in cases}, cases)
        self.assertEqual([layout.agree(n, "заданий", "ru") for n in (1, 3, 197)], ["задание", "задания", "заданий"])
        self.assertEqual(layout.agree(1, "exercises", "en"), "exercise")
        self.assertEqual(layout.agree(197, "есеп", "kk"), "есеп")

    def test_marks_get_the_current_total(self):
        n = build_practice.total()
        page = layout.fill_counts('<p><data data-tasks-total value="16">16</data> задач с автопроверкой</p>'
                                  '<div data-tasks="40" data-lesson-tasks="1"></div>', "ru")
        self.assertIn(f'<data data-tasks-total value="{n}">{n}</data> {layout.agree(n, "задач", "ru")} с автопроверкой', page)
        self.assertIn(f'data-tasks="{n}" data-lesson-tasks="{layout.lesson_tasks()}"', page)
        self.assertEqual(layout.seo("en", "practice.html")["title"].count(str(n)), 1)
        self.assertIn(f"{n + layout.lesson_tasks()} exercises with automatic checking", layout.readme())
        # В примерах кода {tasks} — f-строка: текст страниц так не заполняется
        self.assertEqual(layout.fill_counts('print(f"{tasks} задач")', "ru"), 'print(f"{tasks} задач")')

    def test_translation_key_does_not_depend_on_number(self):
        self.assertEqual(translate.norm('<data data-tasks-total value="197">197</data> задач с автопроверкой'),
                         translate.norm('<data data-tasks-total value="201">201</data> задача с автопроверкой'))
        page, missing = translate.build("en", "course.html", write=False)
        self.assertEqual(missing, [])
        n = build_practice.total()
        self.assertIn(f'<data data-tasks-total value="{n}">{n}</data> exercises', page)

    def test_check_site_catches_number_in_words(self):
        sources = {"practice.html": '<article data-task="a"></article><article data-task="b"></article>',
                   "index.html": '<li><a href="practice.html"><span>Задачи</span><span>Шестнадцать задач с автопроверкой</span></a></li>'
                                 '<p class="lead">Девять задач с автопроверкой: <a href="practice.html#oop">в практике</a></p>',
                   "progress.html": '<div id="progress-dash" data-tasks="40" data-lesson-tasks="0"></div>'}
        errors = [e for e in check_site.task_counts(sources) if not e.startswith("README.md")]
        self.assertEqual(len(errors), 3, errors)
        self.assertTrue(any("Шестнадцать задач" in e for e in errors))
        self.assertTrue(any('data-tasks="40"' in e for e in errors))
        sources["index.html"] = '<li><a href="practice.html"><span>Задачи</span><span><data data-tasks-total value="2">2</data> задачи с автопроверкой</span></a></li>'
        sources["progress.html"] = '<div id="progress-dash" data-tasks="2" data-lesson-tasks="0"></div>'
        self.assertEqual([e for e in check_site.task_counts(sources) if not e.startswith("README.md")], [])


class StepSnapshots(unittest.TestCase):
    def test_snapshots_only_for_steps_that_change_files(self):
        steps = sorted(sync_examples.snapshots())
        self.assertEqual([n for p, n in steps if p == "flask-todo"], [2, 5])
        self.assertEqual([n for p, n in steps if p == "django-todo"], [1, 2, 3, 4, 5, 7, 8, 9])

    def test_links_are_stable(self):
        page = (ROOT / "project.html").read_text(encoding="utf-8")
        snaps = sync_examples.snapshots()
        once = sync_examples.page_with_links(page, snaps)
        self.assertEqual(once, sync_examples.page_with_links(once, snaps))
        self.assertEqual(once.count(sync_examples.LINK_TEXT), len(snaps))

    def test_zip_does_not_depend_on_order(self):
        a = sync_examples.pack_files("x", {"b.py": b"1", "A.txt": b"2\r\n"})
        b = sync_examples.pack_files("x", {"A.txt": b"2\n", "b.py": b"1"})
        self.assertEqual(a, b)


class IndexNow(unittest.TestCase):
    def test_key_file_and_urls(self):
        key = indexnow.key()
        self.assertTrue((ROOT / f"{key}.txt").exists())
        self.assertEqual(indexnow.url_for("index.html"), "https://pywebguide.github.io/")
        self.assertEqual(indexnow.url_for("kk/index.html"), "https://pywebguide.github.io/kk/")
        self.assertEqual(indexnow.url_for("en/start.html"), "https://pywebguide.github.io/en/start.html")
        # Каждая страница из sitemap.xml получается из какого-то файла
        urls = indexnow.sitemap_urls()
        files = {indexnow.url_for(p.relative_to(ROOT).as_posix())
                 for p in [*ROOT.glob("*.html"), *ROOT.glob("kk/*.html"), *ROOT.glob("en/*.html")]}
        self.assertLessEqual(urls, files)


class StartParts(unittest.TestCase):
    """«Python с нуля» на пяти страницах: список уроков в script.js (START_PARTS) совпадает с разметкой."""

    def test_script_knows_every_lesson_of_every_part(self):
        import re
        script = (ROOT / "script.js").read_text(encoding="utf-8")
        block = re.search(r"const START_PARTS = \{(.*?)\};", script, re.S).group(1)
        parts = {page: re.findall(r'"([^"]+)"', steps) for page, steps in re.findall(r'"([\w-]+\.html)": \[([^\]]*)\]', block)}
        self.assertEqual(list(parts), ["start.html", "start-2.html", "start-3.html", "start-4.html", "start-5.html"])
        for lang in ("", "kk", "en"):
            for page, steps in parts.items():
                text = (ROOT / lang / page).read_text(encoding="utf-8")
                self.assertEqual(re.findall(r'<input type="checkbox" data-step="([^"]+)">', text), steps, f"{lang}/{page}")
                for step in steps:
                    anchor = step if step.startswith("project-") else "lesson-" + step
                    self.assertIn(f'id="{anchor}"', text, f"{lang}/{page}")
        # Счётчик на каждой части — по всем 23 отметкам курса
        total = sum(len(steps) for steps in parts.values())
        self.assertEqual(total, 23)
        for lang in ("", "kk", "en"):
            for page in parts:
                text = (ROOT / lang / page).read_text(encoding="utf-8")
                self.assertIn(f'data-progress-total="{total}"', text, f"{lang}/{page}")
            home = (ROOT / lang / "index.html").read_text(encoding="utf-8")
            self.assertIn(f'data-track="start" data-total="{total}"', home, f"{lang}/index.html")
        self.assertIn(f'total: {total},', (ROOT / "features.js").read_text(encoding="utf-8"))

    def test_progress_page_counts_every_lesson_task(self):
        import re
        pages = ["start.html", "start-2.html", "start-3.html", "start-4.html", "start-5.html", "html-css.html"]
        total = sum(len(re.findall(r'<article class="task" data-task=', (ROOT / page).read_text(encoding="utf-8"))) for page in pages)
        for lang in ("", "kk", "en"):
            text = (ROOT / lang / "progress.html").read_text(encoding="utf-8")
            self.assertIn(f'data-lesson-tasks="{total}"', text, f"{lang}/progress.html")


class Checker(unittest.TestCase):
    """assets/checker.py: задачи с input() и с файлами."""

    def verdict(self, code, tests, lang="ru"):
        """None — решение принято, иначе текст, который увидит ученик."""
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                checker.check(code, tests, lang)
            except Exception as error:
                return f"{type(error).__name__}: {error}"
        return None

    def test_typed_runs_the_program_again_with_other_values(self):
        tests = '# input: ["5", "7"]\ncase(\'typed("5", "7")\', "12")\ncase(\'typed("1", "-3")\', "-2")'
        self.assertIsNone(self.verdict('a = int(input("Число: "))\nb = int(input())\nprint(a + b)', tests))
        self.assertIn("Введено: 1, -3", self.verdict("print(12)", tests))  # ответ вписан в код
        self.assertIn("57", self.verdict("print(input() + input())", tests))
        self.assertIn("EOFError", self.verdict("print(int(input()) + int(input()))\ninput()", tests))

    def test_too_much_output_with_other_values_is_stopped(self):
        """Цикл бывает бесконечным не на всех данных. Здесь он конечный, чтобы без предела тест упал, а не завис."""
        flood = "print(n)\nif n == 3:\n    for i in range(10 ** 6):\n        print(i)"
        for code, tests in ((f"n = int(input())\n{flood}", '# input: ["4"]\ncase(\'typed("4")\', "4")\ncase(\'typed("3")\', "3")'),
                            (f"n = 4\n{flood}", 'case("printed()", "4")\ncase("printed_with(n=3)", "3")'),
                            (f'n = int(open("n.txt").read())\n{flood}',
                             '# files: {"n.txt": "4"}\ncase("printed()", "4")\ncase(\'printed_files({"n.txt": "3"})\', "3")')):
            self.assertIn("ошибка RuntimeError: Код напечатал слишком много", self.verdict(code, tests) or "принято", tests)

    def test_spaces_at_line_ends_do_not_matter_but_inside_do(self):
        tests = 'case("printed()", "1 2\\n3")'
        self.assertIsNone(self.verdict('print(1, 2, "")\nprint(3, end=" ")\nprint()', tests))
        self.assertIn("пробелы", self.verdict('print("1  2")\nprint(3)', tests))

    def test_files_are_ready_before_the_program_and_are_not_left_behind(self):
        tests = '# files: {"marks.txt": "5\\n4\\n"}\ncase("printed()", "9")\ncase(\'printed_files({"marks.txt": "1\\\\n1\\\\n"})\', "2")'
        good = 'with open("marks.txt", encoding="utf-8") as f:\n    print(sum(int(line) for line in f))'
        before = Path.cwd()
        self.assertIsNone(self.verdict(good, tests))
        self.assertIn("marks.txt", self.verdict("print(9)", tests))
        self.assertEqual(Path.cwd(), before)
        self.assertFalse(Path("marks.txt").exists())
        # Файл, оставшийся от прошлого запуска, чужое решение не спасёт: папка каждый раз чистая
        written = '# files: {}\ncase(\'written("out.txt")\', "1")'
        self.assertIsNone(self.verdict('with open("out.txt", "w", encoding="utf-8") as f:\n    f.write("1\\n")', written))
        self.assertIn("файл out.txt не создан", self.verdict("pass", written))


class SchoolCourse(unittest.TestCase):
    """Курс «Python для школы»: страницы собирает tools/build_course.py из tools/course/."""

    def test_plan_covers_forty_lessons(self):
        numbers = [n for block in build_course.BLOCKS for n in block["lessons"]]
        self.assertEqual(numbers, list(range(1, 41)))
        self.assertIn(f"const SCHOOL_LESSONS = {len(numbers)};", (ROOT / "features.js").read_text(encoding="utf-8"))

    def test_course_is_complete(self):
        """Все уроки, три пробных теста и итоговый тест на месте: без них нельзя получить сертификат."""
        self.assertEqual(sorted(build_course.lessons()), list(range(1, 41)))
        self.assertEqual(sorted(build_course.tests()), [1, 2, 3])
        self.assertEqual(len(build_course.final()), 20)
        for n, data in build_course.lessons().items():
            self.assertIn(len(data["tasks"]), range(3, 6), f"урок {n}: задач должно быть от 3 до 5")
        parts = {task["project"] for data in build_course.lessons().values() for task in data["tasks"] if task.get("project")}
        self.assertEqual(parts, {"a", "b"})

    def test_code_is_not_marked_up(self):
        self.assertEqual(build_course.inline("`2 ** 3` и `2 ** 4`"), "<code>2 ** 3</code> и <code>2 ** 4</code>")
        self.assertEqual(build_course.inline("**важно**: [`a[0]`](school-13.html)"),
                         '<strong>важно</strong>: <a href="school-13.html"><code>a[0]</code></a>')

    def test_kazakh_words_left_in_russian_text_are_an_error(self):
        errors = []
        build_course.allow_same({"same": ["асық"]})
        build_course.check_pair(("Асық және бот", "Асық и бот: нұсқа"), "урок", errors)
        build_course.allow_same({})
        self.assertEqual(len(errors), 1)
        self.assertIn("нұсқа", errors[0])

    def test_input_prints_the_same_in_browser_checker_and_build(self):
        script = (ROOT / "features.js").read_text(encoding="utf-8")
        block = re.search(r'const INPUT_PY = \[\n(.*?)\n  \]\.join\("\\n"\);', script, re.S).group(1)
        browser = "\n".join(json.loads(line.strip().rstrip(",")) for line in block.split("\n"))
        code = 'name = input("Имя: ")\nprint(name, input())'
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ns = {"__lines": ["Дана", "5"]}
            exec(browser, ns)
            exec(code, ns)
        seen = io.StringIO()
        with contextlib.redirect_stdout(seen):
            checker.check(code, '# input: ["Дана", "5"]\ncase(\'typed("Дана", "5")\', "Дана 5")', "ru")
        built, error = build_course.run_jobs([(code, ["Дана", "5"], {})])[0]
        self.assertIsNone(error)
        self.assertEqual(out.getvalue(), "Имя: Дана\n5\nДана 5\n")
        self.assertEqual(seen.getvalue(), out.getvalue())
        self.assertEqual(built, out.getvalue())

    def test_translation_replaces_long_pieces_first_and_only_once(self):
        change = build_course.translator([("бар", "есть"), ("барлығы", "всего"), ("есть", "ОШИБКА")])
        self.assertEqual(change('print("барлығы", "бар")'), 'print("всего", "есть")')

    def test_forgotten_translation_is_an_error(self):
        errors = []
        build_course.check_translation('print("Сәлем")\nprint("дом")', 'print("Привет")\nprint("дом")', [("Сәлем", "Привет")], "урок", errors)
        self.assertEqual(len(errors), 1)
        self.assertIn("дом", errors[0])

    def test_marks_and_tests_do_not_depend_on_order_of_build(self):
        # Варианты ответа перемешаны, но всегда одинаково: иначе страница менялась бы при каждой сборке
        items = [f"вариант {i}" for i in range(6)]
        self.assertEqual(build_course.shuffled(items, "test-1-5"), build_course.shuffled(items, "test-1-5"))
        self.assertEqual(sorted(build_course.shuffled(items, "test-1-5")), items)


class TranslatedLinks(unittest.TestCase):
    def test_no_links_to_russian_page_when_translation_exists(self):
        """Ссылка с kk/ или en/ на русскую страницу (../имя.html, hreflang="ru") — только если перевода нет."""
        import re
        bad = []
        for lang in ("kk", "en"):
            for page in sorted((ROOT / lang).glob("*.html")):
                text = page.read_text(encoding="utf-8")
                text = re.sub(r'<li class="nav-lang".*?</li>', "", text, flags=re.S)
                for target in re.findall(r'<a\b[^>]*href="\.\./([\w-]+\.html)[^"]*"[^>]*hreflang="ru"', text):
                    if (ROOT / lang / target).exists():
                        bad.append(f"{lang}/{page.name} -> {target}")
        self.assertEqual(bad, [])


class ServiceWorker(unittest.TestCase):
    def test_version_ignores_files_that_are_not_published(self):
        files = set(build_sw.site_files())
        self.assertIn("index.html", files)
        self.assertNotIn("README.txt", files)
        self.assertNotIn("CLAUDE.md", files)
        self.assertNotIn("sw.js", files)
        self.assertFalse(any(name.startswith(("tools/", "docs/", "drafts/", "examples/")) or "__pycache__" in name for name in files))

    def test_revisions_cover_precache_and_match_files(self):
        # По REVISIONS новый service worker решает, какие файлы можно взять из старого кэша
        text = (ROOT / "sw.js").read_text(encoding="utf-8")
        shell = json.loads(re.search(r"^const SHELL = (\[.*?\]);$", text, re.M).group(1))
        pages = json.loads(re.search(r"^const PAGES = (\{.*?\});$", text, re.M).group(1))
        revisions = json.loads(re.search(r"^const REVISIONS = (\{.*?\});$", text, re.M).group(1))
        self.assertEqual(set(shell).union(*pages.values()), set(revisions))
        self.assertEqual(revisions["/"], build_sw.file_hash("index.html"))
        self.assertEqual(revisions["/kk/"], build_sw.file_hash("kk/index.html"))
        self.assertEqual(revisions["/styles.css"], build_sw.file_hash("styles.css"))

    def test_first_visit_precaches_one_language_within_budget(self):
        _, sizes = build_sw.build()
        self.assertTrue(all(n <= build_sw.BUDGET for n in sizes.values()), sizes)
        pages = build_sw.pages()
        self.assertIn("/", pages["ru"])
        self.assertIn("/kk/", pages["kk"])
        self.assertIn("/en/", pages["en"])
        for lang, urls in pages.items():
            self.assertFalse(any(u.endswith(("/start.html", "/practice.html", "/privacy.html", "/404.html")) for u in urls), lang)
            self.assertTrue(all(u.startswith("/" + ("" if lang == "ru" else lang + "/")) for u in urls), lang)
        self.assertFalse(any(u.startswith(("/kk/", "/en/")) for u in pages["ru"]))


if __name__ == "__main__":
    unittest.main()
