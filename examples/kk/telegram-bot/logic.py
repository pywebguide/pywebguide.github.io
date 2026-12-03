import json

FILE = "tasks.json"


def load():
    try:
        with open(FILE, encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


def save(tasks):
    with open(FILE, "w", encoding="utf-8") as file:
        json.dump(tasks, file, ensure_ascii=False, indent=2)


def add_task(tasks, user, text):
    text = text.strip()
    if not text:
        return "Командадан кейін істі жазыңыз: /add нан сатып алу"
    if user not in tasks:
        tasks[user] = []
    tasks[user].append(text)
    return f"Қосылды: {text}"


def list_tasks(tasks, user):
    items = tasks.get(user, [])
    if not items:
        return "Тізім бос. Іс қосыңыз: /add нан сатып алу"
    answer = "Сіздің істеріңіз:"
    for number, text in enumerate(items, 1):
        answer += f"\n{number}. {text}"
    return answer


def done_task(tasks, user, number):
    items = tasks.get(user, [])
    if not number.isdigit() or not 1 <= int(number) <= len(items):
        return "Мұндай нөмірлі іс жоқ. Нөмірлерді қараңыз: /list"
    text = items.pop(int(number) - 1)
    return f"Орындалды: {text}"
