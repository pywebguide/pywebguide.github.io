"""Эталонные решения задач проходят свои скрытые тесты, а стартовый код — нет.

Для каждой <article class="task"> в practice.html, уроках «С нуля» и курсе для школы (и в переводах kk/, en/):
  - решение из «Показать решение» + тесты из <template data-kind="tests"> должны пройти;
  - стартовый код из <textarea> + те же тесты должны упасть (иначе задача решается ничем).
Тесты запускаются тем же способом, что и в браузере: функция check() из assets/checker.py.
Код выхода 1 при ошибках.
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKER = (ROOT / "assets" / "checker.py").read_text(encoding="utf-8")


class Tasks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tasks = []
        self.task = None
        self.field = None
        self.in_solution = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article" and "task" in (attrs.get("class") or "").split():
            self.task = {"id": attrs.get("data-task"), "starter": "", "solution": "", "tests": ""}
        if self.task is None:
            return
        if tag == "textarea":
            self.field = "starter"
        if tag == "details" and "solution" in (attrs.get("class") or "").split():
            self.in_solution = True
        if tag == "code" and self.in_solution:
            self.field = "solution"
        if tag == "template" and attrs.get("data-kind") == "tests":
            self.field = "tests"

    def handle_endtag(self, tag):
        if tag in ("textarea", "code", "template"):
            self.field = None
        if tag == "details":
            self.in_solution = False
        if tag == "article" and self.task is not None:
            self.tasks.append(self.task)
            self.task = None

    def handle_data(self, data):
        if self.task is not None and self.field:
            self.task[self.field] += data


def run(code, tests):
    """Каждый запуск — отдельный процесс в своей папке: задачи проверяются одновременно и не видят файлы друг друга."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        script = Path(folder) / "check.py"
        script.write_text(CHECKER + "\n" + f"check({code!r}, {tests!r})\n", encoding="utf-8")
        return subprocess.run([sys.executable, "-I", "-X", "utf8", str(script)], capture_output=True, text=True,
                              encoding="utf-8", timeout=60, cwd=folder)


def problems(item):
    """Что не так с одной задачей: [] — всё в порядке."""
    name, task = item
    if not task["solution"].strip() or not task["tests"].strip():
        return [f"{name} {task['id']}: нет решения или тестов"]
    out = []
    good = run(task["solution"], task["tests"])
    if good.returncode != 0:
        out.append(f"{name} {task['id']}: решение не проходит тесты\n{good.stdout}{good.stderr}")
    if run(task["starter"], task["tests"]).returncode == 0:
        out.append(f"{name} {task['id']}: стартовый код проходит тесты, задача решается без кода")
    return out


def main():
    # Задачи есть на странице «Задачи», в уроках «С нуля» и в курсе для школы, на всех языках
    names = ["practice.html", "start.html", "start-2.html", "start-3.html", "start-4.html", "start-5.html", "html-css.html",
             *sorted(path.name for path in ROOT.glob("school-*.html"))]
    tasks = []
    for page in (ROOT / lang / name for name in names for lang in ("", "kk", "en")):
        if page.exists():
            parser = Tasks()
            parser.feed(page.read_text(encoding="utf-8"))
            tasks += [(page.relative_to(ROOT).as_posix(), task) for task in parser.tasks]
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 2)) as pool:
        errors = [error for found in pool.map(problems, tasks) for error in found]
    for error in errors:
        print(error)
    print(f"Задач: {len(tasks)}, ошибок: {len(errors)}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
