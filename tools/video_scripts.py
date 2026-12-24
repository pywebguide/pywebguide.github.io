"""Сценарии видео к урокам курса: course/video-scripts/lesson-01.md … lesson-40.md.

Код из сценария запускается по-настоящему, вывод на экране сверяется с запуском. Длительность считается по числу
слов; её, время сцен и шамдары (номер урока в двоичной записи) скрипт вписывает в файл сам. Формат — в README рядом.

    python tools/video_scripts.py             # проверить и вписать время сцен
    python tools/video_scripts.py 1 2 3       # только эти уроки
    python tools/video_scripts.py --check     # только проверить (для CI)
"""
import re
import sys
from pathlib import Path

import build_course

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "course" / "video-scripts"
POSES = ("сәлем", "көрсетеді", "ойланады", "қателесті", "қуанады", "тыңдайды")
LABELS = ("Кадрда", "Байт", "Код", "Экранда", "Енгіземіз", "Кесте")
FIRST, LAST = "Кіріспе", "Қорытынды"
NEEDED = ("Өмірден", "Байттың қатесі", "Өзіңіз көріңіз")
# Темп: голос kk_KZ-issai-high читает 118 слов в минуту без пауз между фразами, с паузами выходит около 110
WORDS_PER_MINUTE = 110
SECONDS_PER_CODE_LINE = 0.5
SECONDS_BETWEEN_SCENES = 1.5
SHORTEST, LONGEST = 180, 300
MAX_LINES, MAX_WIDTH, MAX_SENTENCE = 18, 64, 24

SCENE = re.compile(r"^## (\d+)\. (.+?)(?: \(\d+:\d\d–\d+:\d\d\))?$")
LABEL = re.compile(r"^\*\*(Кадрда|Байт|Код|Экранда|Енгіземіз|Кесте|Файл `([\w.]+)`):\*\* ?(.*)$")
STAGE = re.compile(r"\*\([^)]*\)\*")
PAUSE = re.compile(r"\((\d+) секунд")


def parse(text):
    """Сцены по порядку: {"title", "parts": [(подпись, имя файла, текст, язык блока)]}"""
    scenes, part, fence = [], None, None
    for line in text.split("\n"):
        if fence is None and (match := SCENE.match(line)):
            scenes.append({"number": int(match.group(1)), "title": match.group(2), "parts": []})
            part = None
        elif not scenes:
            continue
        elif line.startswith("```"):
            fence = None if fence is not None else line[3:].strip()
            if part is not None and fence is not None:
                part["fence"] = fence
        elif fence is None and (match := LABEL.match(line)):
            part = {"label": match.group(1).split(" ")[0], "file": match.group(2), "text": match.group(3), "fence": None}
            scenes[-1]["parts"].append(part)
        elif part is not None:
            part["text"] += "\n" + line
    for scene in scenes:
        for part in scene["parts"]:
            part["text"] = part["text"].strip("\n") if part["fence"] is not None else " ".join(part["text"].split())
    return scenes


def speech(scene):
    return " ".join(part["text"] for part in scene["parts"] if part["label"] == "Байт")


def seconds(scene):
    said = speech(scene)
    pauses = sum(int(n) for n in PAUSE.findall(said))
    lines = sum(part["text"].count("\n") + 1 for part in scene["parts"] if part["label"] == "Код")
    words = len(STAGE.sub(" ", said).split())
    return words / WORDS_PER_MINUTE * 60 + pauses + lines * SECONDS_PER_CODE_LINE + SECONDS_BETWEEN_SCENES


def clock(value):
    return f"{int(value) // 60}:{int(value) % 60:02}"


def timed(n, text, scenes):
    """Файл с временем сцен и строкой о ролике под заголовком."""
    marks, now = {}, 0.0
    for scene in scenes:
        marks[scene["number"]] = f"({clock(now)}–{clock(now + seconds(scene))})"
        now += seconds(scene)
    info = f"Ұзақтығы: {clock(now)} · Байттың шамдары: `{n:08b}` · Сабақ беті: [school-{n}.html](../../kk/school-{n}.html)"
    lines, seen = [], False
    for line in text.rstrip("\n").split("\n"):
        if line.startswith("Ұзақтығы:"):
            continue
        if (match := SCENE.match(line)) and int(match.group(1)) in marks:
            line = f"## {match.group(1)}. {match.group(2)} {marks[int(match.group(1))]}"
        lines.append(line)
        if line.startswith("# ") and not seen:
            lines += ["", info]
            seen = True
    result = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)) + "\n"
    return result, now


def check_scene(where, scene, errors, jobs):
    labels = [part["label"] for part in scene["parts"]]
    frame = next((part["text"] for part in scene["parts"] if part["label"] == "Кадрда"), "")
    pose = re.match(r"\[(\w+)\] \S", frame)
    if not pose or pose.group(1) not in POSES:
        errors.append(f"{where}: «Кадрда» начинается с позы Байта в скобках: {', '.join(POSES)}")
    said = STAGE.sub(" ", speech(scene))
    if len(said.split()) < 12:
        errors.append(f"{where}: Байт почти ничего не говорит")
    if found := sorted(set(re.findall(r"[^\w\s.,!?:;—–\-«»()…]|_", said))):
        errors.append(f"{where}: в речи есть знаки, которые не прочесть вслух: {' '.join(found)}")
    for sentence in re.split(r"(?<=[.!?…])\s+", said):
        if len(sentence.split()) > MAX_SENTENCE:
            errors.append(f"{where}: фраза длиннее {MAX_SENTENCE} слов: {sentence[:70]}…")
    files, typed = {}, []
    for i, part in enumerate(scene["parts"]):
        if part["label"] == "Файл":
            files[part["file"]] = part["text"] + "\n"
        elif part["label"] == "Енгіземіз":
            typed = [value.strip() for value in part["text"].split(";")]
        elif part["label"] == "Код":
            lines = part["text"].split("\n")
            if part["fence"] != "python":
                errors.append(f"{where}: код стоит в блоке ```python")
            if len(lines) > MAX_LINES or max(map(len, lines)) > MAX_WIDTH:
                errors.append(f"{where}: код не поместится на экран: не больше {MAX_LINES} строк по {MAX_WIDTH} знака")
            # «Енгіземіз» пишется после кода, до вывода
            rest = scene["parts"][i + 1:]
            after = [p for p in rest[:2] if p["label"] in ("Енгіземіз", "Экранда")]
            if after and after[0]["label"] == "Енгіземіз":
                typed = [value.strip() for value in after[0]["text"].split(";")]
            shown = next((p for p in after if p["label"] == "Экранда"), None)
            if shown is None:
                errors.append(f"{where}: после кода нет блока «Экранда»")
            else:
                jobs.append((where, part["text"], typed, dict(files), shown["text"]))
            typed = []
    if "Кадрда" not in labels or "Байт" not in labels:
        errors.append(f"{where}: нужны «Кадрда» и «Байт»")


def shown_output(out, error):
    """То, что ученик увидит на экране: вывод и последняя строка сообщения об ошибке."""
    lines = out.rstrip("\n").split("\n") if out else []
    if error:
        lines.append(error.strip().split("\n")[-1])
    return "\n".join(line.rstrip() for line in lines)


def check(n, text, errors, jobs):
    where = f"урок {n}"
    title = f"# {n}-сабақ. {build_course.lessons()[n]['title'][0]}"
    if text.split("\n")[0] != title:
        errors.append(f"{where}: первая строка должна быть «{title}»")
    scenes = parse(text)
    names = [scene["title"] for scene in scenes]
    if not 6 <= len(scenes) <= 9:
        errors.append(f"{where}: сцен {len(scenes)}, нужно от 6 до 9")
        return scenes
    if [scene["number"] for scene in scenes] != list(range(1, len(scenes) + 1)):
        errors.append(f"{where}: сцены пронумерованы не по порядку")
    if names[0] != FIRST or names[-1] != LAST:
        errors.append(f"{where}: первая сцена «{FIRST}», последняя «{LAST}»")
    for need in NEEDED:
        if not any(name.startswith(need) for name in names):
            errors.append(f"{where}: нет сцены «{need}»")
    if not any(PAUSE.search(speech(scene)) for scene in scenes if scene["title"].startswith(NEEDED[-1])):
        errors.append(f"{where}: в сцене «{NEEDED[-1]}» нужна пауза *(5 секунд үзіліс)*")
    if not any(part["label"] == "Код" for scene in scenes for part in scene["parts"]):
        errors.append(f"{where}: в сценарии нет кода")
    for scene in scenes:
        check_scene(f"{where}, сцена {scene['number']}", scene, errors, jobs)
    return scenes


def main():
    numbers = [int(a) for a in sys.argv[1:] if a.isdigit()] or list(range(1, 41))
    errors, jobs, total = [], [], 0.0
    for n in numbers:
        path = FOLDER / f"lesson-{n:02}.md"
        if not path.exists():
            errors.append(f"урок {n}: нет файла {path.relative_to(ROOT).as_posix()}")
            continue
        text = path.read_text(encoding="utf-8")
        scenes = check(n, text, errors, jobs)
        fresh, length = timed(n, text, scenes)
        total += length
        if not SHORTEST <= length <= LONGEST:
            errors.append(f"урок {n}: ролик длится {clock(length)}, нужно от {clock(SHORTEST)} до {clock(LONGEST)}")
        if fresh != text:
            if "--check" in sys.argv:
                errors.append(f"урок {n}: время сцен устарело, запустите python tools/video_scripts.py")
            else:
                path.write_text(fresh, encoding="utf-8", newline="\n")
    results = build_course.run_jobs([(code, typed, files) for _, code, typed, files, _ in jobs])
    for (where, code, _, _, shown), (out, error) in zip(jobs, results):
        real = shown_output(out, error)
        # Случайный выбор каждый раз другой: такой код только запускаем
        if "random" not in code and real != "\n".join(line.rstrip() for line in shown.split("\n")).strip("\n"):
            errors.append(f"{where}: на экране будет\n{real}\n    а в сценарии\n{shown}")
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    print(f"Сценариев: {len(numbers)}, вместе {clock(total)}, кусков кода проверено: {len(jobs)}")


if __name__ == "__main__":
    main()
