"""Примеры с asyncio.run() работают в браузере так же, как в обычном Python.

В Pyodide asyncio.run() требует от браузера stack switching (JSPI), а он есть не везде. Поэтому
features.js (функция topAwait) перед запуском меняет строку asyncio.run(...) верхнего уровня
на await ...: Pyodide разрешает await вне функций.

Проверка:
- topAwait из features.js меняет нужные строки и не трогает остальные (набор случаев ниже);
- в каждом блоке с кнопкой «Запустить» на страницах сайта (и в kk/, en/) после замены
  не остаётся asyncio.run(;
- код после замены, выполненный с await на верхнем уровне, печатает то же, что исходный код.

Нужен Node.js. Код выхода 1 при ошибках.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from codeblocks import read  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

# (код, ожидаемый результат topAwait)
CASES = [
    ("asyncio.run(main())", "await main()"),
    ("asyncio.run(main())  ", "await main()"),
    ('if __name__ == "__main__":\n    asyncio.run(main())', 'if __name__ == "__main__":\n    await main()'),
    ("def start():\n    asyncio.run(main())", "def start():\n    asyncio.run(main())"),
    ("for n in range(2):\n    asyncio.run(main())", "for n in range(2):\n    asyncio.run(main())"),
    ("print(asyncio.run(main()))", "print(asyncio.run(main()))"),
]

NODE = r"""
const fs = require("fs");
const [features, codesPath] = process.argv.slice(2);
const src = fs.readFileSync(features, "utf8");
const a = src.indexOf("  function topAwait(code) {");
const b = src.indexOf("\n  }\n", a);
if (a === -1 || b === -1) throw new Error("в features.js не найдена функция topAwait");
const topAwait = new Function(src.slice(a, b + 4) + "\nreturn topAwait;")();
const codes = JSON.parse(fs.readFileSync(codesPath, "utf8"));
console.log(JSON.stringify(codes.map(topAwait)));
"""


def run_plain(code, folder):
    result = subprocess.run([sys.executable, "-c", code], cwd=folder, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=60,
                            env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return result.stdout


WRAPPER = """
import ast, asyncio, sys
code = sys.stdin.read()
result = eval(compile(code, "<exec>", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), {"__name__": "__main__"})
if result is not None:
    asyncio.run(result)
"""


def run_top_level(code, folder):
    result = subprocess.run([sys.executable, "-c", WRAPPER], input=code, cwd=folder, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=60,
                            env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if result.returncode:
        return "ОШИБКА ЗАПУСКА:\n" + result.stderr[-800:]
    return result.stdout


def normal(text):
    # адреса объектов (<coroutine object ... at 0x7f...>) разные при каждом запуске
    return re.sub(r"0x[0-9a-f]+", "0x…", text)


def main():
    node = shutil.which("node")
    if not node:
        print("ОШИБКА: не найден Node.js, он нужен, чтобы выполнить topAwait из features.js")
        return 1
    pages = sorted(ROOT.glob("*.html")) + sorted((ROOT / "kk").glob("*.html")) + sorted((ROOT / "en").glob("*.html"))
    blocks = []
    for page in pages:
        for block in read(page):
            if block["run"] and block["lang"] == "python" and "asyncio.run(" in block["code"]:
                blocks.append((page.relative_to(ROOT).as_posix(), block["label"], block["code"]))
    codes = [code for code, _ in CASES] + [code for _, _, code in blocks]
    with tempfile.TemporaryDirectory() as folder:
        data = Path(folder) / "codes.json"
        script = Path(folder) / "top.js"
        data.write_text(json.dumps(codes, ensure_ascii=False), encoding="utf-8")
        script.write_text(NODE, encoding="utf-8")
        result = subprocess.run([node, str(script), str(ROOT / "features.js"), str(data)],
                                capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        print("ОШИБКА запуска Node.js:\n" + result.stderr[-1500:])
        return 1
    changed = json.loads(result.stdout)
    failed = 0
    for (code, expected), got in zip(CASES, changed):
        if got != expected:
            failed += 1
            print(f"ОШИБКА: topAwait({code!r}) = {got!r}, ожидалось {expected!r}")
    for (page, label, code), got in zip(blocks, changed[len(CASES):]):
        where = f"{page}, «{label}»"
        if "asyncio.run(" in got:
            failed += 1
            print(f"ОШИБКА: {where}: asyncio.run( остался после замены — в браузере без JSPI пример не запустится")
            continue
        with tempfile.TemporaryDirectory() as folder:
            plain = normal(run_plain(code, folder))
        with tempfile.TemporaryDirectory() as folder:
            top = normal(run_top_level(got, folder))
        if plain != top:
            failed += 1
            print(f"ОШИБКА: {where}: вывод с await на верхнем уровне отличается\n--- python\n{plain}--- браузер\n{top}")
    print(f"Случаев topAwait: {len(CASES)}, блоков с asyncio.run: {len(blocks)}, ошибок: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
