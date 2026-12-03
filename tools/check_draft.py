"""Проверка черновика уроков (drafts/*.html) теми же правилами, что и страниц сайта.

- разметка разбирается без ошибок;
- каждый пример с кнопкой «Запустить» (data-run) выполняется настоящим Python в пустой папке,
  его вывод печатается — сверьте с тем, что обещает текст урока;
- решение каждой задачи проходит её тесты, а стартовый код — нет (как в tools/check_tasks.py).

Черновики не публикуются на сайте (см. .github/workflows/pages.yml). Когда часть готова,
её уроки переносятся на страницу сайта, и дальше их проверяет обычный CI.

    python tools/check_draft.py drafts/имя.html
"""
import os
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_tasks  # noqa: E402
from codeblocks import read  # noqa: E402


def main(paths):
    errors = ran = total = 0
    for name in paths:
        path = Path(name)
        text = path.read_text(encoding="utf-8")
        HTMLParser().feed(text)
        for block in read(path):
            if not block["run"] or block.get("lang") in ("html", "js", "page"):
                continue
            ran += 1
            with tempfile.TemporaryDirectory() as folder:
                result = subprocess.run([sys.executable, "-c", block["code"]], cwd=folder, capture_output=True, text=True,
                                        encoding="utf-8", errors="replace", timeout=60,
                                        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            if result.returncode:
                errors += 1
                print(f"ОШИБКА запуска «{block['label']}»:\n{result.stderr[-800:]}")
            else:
                print(f"--- «{block['label']}»\n{result.stdout.rstrip()}")
        parser = check_tasks.Tasks()
        parser.feed(text)
        ids = [task["id"] for task in parser.tasks]
        if len(ids) != len(set(ids)):
            errors += 1
            print(f"ОШИБКА: повторяются data-task: {ids}")
        for task in parser.tasks:
            total += 1
            if not task["solution"].strip() or not task["tests"].strip():
                errors += 1
                print(f"ОШИБКА {task['id']}: нет решения или тестов")
                continue
            good = check_tasks.run(task["solution"], task["tests"])
            if good.returncode:
                errors += 1
                print(f"ОШИБКА {task['id']}: решение не проходит тесты\n{good.stdout}{good.stderr}")
            bad = check_tasks.run(task["starter"], task["tests"])
            if bad.returncode == 0:
                errors += 1
                print(f"ОШИБКА {task['id']}: стартовый код проходит тесты — задача решается без кода")
    print(f"Примеров запущено: {ran}, задач: {total}, ошибок: {errors}")
    return 1 if errors else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1:]))
