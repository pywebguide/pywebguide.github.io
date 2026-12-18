"""Собирает задачи на странице practice.html (и переводах kk/, en/) из описания ниже.

Задачи вписываются между метками <!-- tasks:start --> и <!-- tasks:end -->.
Текст может быть строкой (общей для всех языков) или словарем {"ru": ..., "kk": ..., "en": ...};
если перевода нет, берётся русский. Тесты пишутся через case(выражение, ожидаемое, подсказка),
см. assets/checker.py. После правки:

    python tools/build_practice.py            # переписать страницы
    python tools/build_practice.py --check    # только проверить (для CI)
    python tools/layout.py           # число задач на главной, во «Всём курсе», в прогрессе, title и README.md
    python tools/check_tasks.py      # решения проходят тесты, стартовый код — нет
"""
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LEVELS = {
    "easy": {"ru": "Лёгкая", "kk": "Жеңіл", "en": "Easy"},
    "medium": {"ru": "Средняя", "kk": "Орташа", "en": "Medium"},
    "hard": {"ru": "Сложная", "kk": "Күрделі", "en": "Hard"},
}

UI = {
    "check": {"ru": "Проверить", "kk": "Тексеру", "en": "Check"},
    "reset": {"ru": "Сбросить", "kk": "Тастау", "en": "Reset"},
    "solution": {"ru": "Показать решение", "kk": "Шешімін көрсету", "en": "Show solution"},
    "hint": {"ru": "Подсказка", "kk": "Кеңес", "en": "Hint"},
    "hints": {"ru": "Подсказки", "kk": "Кеңестер", "en": "Hints"},
    "answer": {"ru": "Решение", "kk": "Шешім", "en": "Solution"},
    "level": {"ru": "Уровень", "kk": "Деңгейі", "en": "Level"},
    "sections": {"ru": "Разделы задач", "kk": "Есеп бөлімдері", "en": "Exercise sections"},
}

SECTIONS = [
    {
        "id": "basics",
        "title": {"ru": "Основы Python", "kk": "Python негіздері", "en": "Python basics"},
        "lead": {"ru": "Функции, строки и словари: на них держится любой обработчик запросов. Про коллекции подробно — <a href=\"lists.html\">«Списки и словари»</a>.",
                 "kk": "Функциялар, жолдар және сөздіктер: кез келген сұрау өңдегіші осыларға сүйенеді. Жинақтар туралы толығырақ — <a href=\"lists.html\">«Тізімдер мен сөздіктер»</a>.",
                 "en": "Functions, strings and dictionaries: every request handler is built on them. Collections in depth — <a href=\"lists.html\">“Lists and dicts”</a>."},
        "tasks": ["greet", "words", "strong", "slug", "total", "evens", "truncate", "longest", "unique", "initials"],
    },
    {
        "id": "http",
        "title": {"ru": "HTTP и маршруты", "kk": "HTTP және маршруттар", "en": "HTTP and routes"},
        "lead": {"ru": "То, что фреймворк делает за вас, легко написать в простом виде.",
                 "kk": "Фреймворк сіз үшін істейтін нәрсені қарапайым түрде жазу оңай.",
                 "en": "What a framework does for you is easy to write in a simple form."},
        "tasks": ["query", "router", "validate", "json", "render", "paginate", "status", "mime", "build_url", "cookie", "redirect"],
    },
    {
        "id": "forms",
        "title": {"ru": "Формы и проверка данных", "kk": "Формалар және деректерді тексеру", "en": "Forms and data checks"},
        "lead": {"ru": "Всё, что прислал пользователь, сервер проверяет сам.", "kk": "Пайдаланушы жіберген нәрсенің бәрін сервер өзі тексереді.", "en": "The server checks everything a user sends on its own."},
        "tasks": ["clean", "to_int", "missing", "escape", "email"],
    },
    {
        "id": "sql",
        "title": {"ru": "SQL", "kk": "SQL", "en": "SQL"},
        "lead": {"ru": "Настоящая база SQLite работает прямо в браузере.",
                 "kk": "Нағыз SQLite дерекқоры тікелей браузерде жұмыс істейді.",
                 "en": "A real SQLite database runs right in the browser."},
        "tasks": ["add_task", "select", "count", "delete_done", "mark_done", "search"],
    },
    {
        "id": "flask",
        "title": {"ru": "Flask", "kk": "Flask", "en": "Flask"},
        "lead": {"ru": "Настоящий Flask. Первая проверка дополнительно загрузит пакет с PyPI.",
                 "kk": "Нағыз Flask. Алғашқы тексеру PyPI-дан пакетті қосымша жүктейді.",
                 "en": "Real Flask. The first check also downloads the package from PyPI."},
        "tasks": ["route", "filter", "post", "detail", "health", "square", "search_q", "remove"],
    },
    {
        "id": "net",
        "title": {"ru": "Данные из сети: API и HTML", "kk": "Желіден деректер: API және HTML", "en": "Data from the web: APIs and HTML"},
        "lead": {"ru": "Ответы API, ссылки и таблицы — без интернета: данные уже лежат в строке или словаре.",
                 "kk": "API жауаптары, сілтемелер мен кестелер — интернетсіз: деректер жолда немесе сөздікте дайын тұр.",
                 "en": "API responses, links and tables — without the internet: the data is already in a string or a dictionary."},
        "tasks": ["open_titles", "retry", "price", "dig", "collect", "abs_links", "to_csv", "robots", "find_links"],
    },
    {
        "id": "classes",
        "title": {"ru": "Классы и декораторы", "kk": "Кластар және декораторлар", "en": "Classes and decorators"},
        "lead": {"ru": "Объекты со своими данными и методами, наследование и функции-обёртки — на них построены фреймворки. После основ — урок <a href=\"oop.html\">«Классы: следующий шаг»</a>.",
                 "kk": "Өз деректері мен әдістері бар объектілер, мұрагерлік және орауыш функциялар — фреймворктер солардан құралған. Негіздерден кейін — <a href=\"oop.html\">«Кластар: келесі қадам»</a> сабағы.",
                 "en": "Objects with their own data and methods, inheritance and wrapper functions — frameworks are built on them. After the basics — the lesson <a href=\"oop.html\">“Classes: the next step”</a>."},
        "tasks": ["counter", "task_str", "cart", "account", "shapes", "book", "temperature", "count_calls", "retry_deco"],
    },
    {
        "id": "data",
        "title": {"ru": "Обработка данных", "kk": "Деректерді өңдеу", "en": "Working with data"},
        "lead": {"ru": "Сортировка, группировка, разбор текста и дат — этим сервер занят между запросом и ответом. Пригодятся <a href=\"idioms.html\">«Приёмы Python»</a>.",
                 "kk": "Сұрыптау, топтау, мәтін мен күндерді талдау — сервер сұрау мен жауап арасында осымен айналысады. <a href=\"idioms.html\">«Python тәсілдері»</a> пайдалы болады.",
                 "en": "Sorting, grouping, parsing text and dates — this is what a server does between a request and a response. <a href=\"idioms.html\">“Python idioms”</a> will come in handy."},
        "tasks": ["top", "chunks", "merge", "read_config", "group_titles", "status_counts", "days_until", "top_words", "flatten"],
    },
    {
        "id": "regex",
        "title": {"ru": "Регулярные выражения", "kk": "Тұрақты өрнектер", "en": "Regular expressions"},
        "lead": {"ru": "Короткие шаблоны для поиска и замены в тексте: телефоны, даты, адреса почты, строки логов. Как их писать — в уроке <a href=\"regex.html\">«Регулярные выражения»</a>.",
                 "kk": "Мәтінде іздеу мен ауыстыруға арналған қысқа үлгілер: телефондар, күндер, пошта мекенжайлары, лог жолдары. Оларды қалай жазу керегі — <a href=\"regex.html\">«Тұрақты өрнектер»</a> сабағында.",
                 "en": "Short patterns for finding and replacing text: phone numbers, dates, email addresses, log lines. How to write them — in the lesson <a href=\"regex.html\">“Regular expressions”</a>."},
        "tasks": ["numbers", "hashtags", "phone", "snake", "parse_date", "norm_phone", "mask_email", "parse_log", "tokens"],
    },
    {
        "id": "exceptions",
        "title": {"ru": "Ошибки и исключения", "kk": "Қателер мен ерекше жағдайлар", "en": "Errors and exceptions"},
        "lead": {"ru": "Сервер не должен падать из-за одного плохого запроса: ловим нужные ошибки, свои описываем классами, ресурсы закрываем всегда. Теория — в уроке <a href=\"exceptions.html\">«Исключения»</a>.",
                 "kk": "Сервер бір нашар сұрау үшін құламауы керек: қажетті қателерді ұстаймыз, өз қателерімізді кластармен сипаттаймыз, ресурстарды әрқашан жабамыз. Теориясы — <a href=\"exceptions.html\">«Ерекше жағдайлар»</a> сабағында.",
                 "en": "A server must not crash because of one bad request: catch the errors you expect, describe your own with classes, always close resources. Theory — in the lesson <a href=\"exceptions.html\">“Exceptions”</a>."},
        "tasks": ["safe_div", "parse_age", "split_numbers", "not_found", "app_errors", "respond", "run_query", "config_error", "transaction"],
    },
    {
        "id": "algo",
        "title": {"ru": "Алгоритмы и структуры данных", "kk": "Алгоритмдер мен деректер құрылымдары", "en": "Algorithms and data structures"},
        "lead": {"ru": "Стек, очередь, словарь и рекурсия: на них держатся кэши, ограничение запросов и обход ссылок сайта. Теория — в уроке <a href=\"algorithms.html\">«Алгоритмы»</a>.",
                 "kk": "Стек, кезек, сөздік және рекурсия: кэштер, сұрауларды шектеу және сайт сілтемелерін аралау солардың үстінде тұр. Теориясы — <a href=\"algorithms.html\">«Алгоритмдер»</a> сабағында.",
                 "en": "A stack, a queue, a dictionary and recursion: caches, rate limits and walking a site’s links rest on them. The theory is in the lesson <a href=\"algorithms.html\">“Algorithms”</a>."},
        "tasks": ["brackets", "tail", "versions", "compress", "find_pair", "comments", "rate_limit", "shortest_path", "lru"],
    },
    {
        "id": "security",
        "title": {"ru": "Безопасность", "kk": "Қауіпсіздік", "en": "Security"},
        "lead": {"ru": "Хеши, подписи, токены и проверка путей: маленькие функции, которые не дают подделать сессию и утащить файлы с сервера.",
                 "kk": "Хештер, қолтаңбалар, токендер және жолдарды тексеру: сессияны жасауға және серверден файлдарды ұрлауға жол бермейтін шағын функциялар.",
                 "en": "Hashes, signatures, tokens and path checks: small functions that stop people from forging a session or stealing files from the server."},
        "tasks": ["checksum", "new_token", "csrf", "redact", "safe_filename", "safe_join", "signed", "login_guard", "verify_token"],
    },
    {
        "id": "generators",
        "title": {"ru": "Генераторы и итераторы", "kk": "Генераторлар мен итераторлар", "en": "Generators and iterators"},
        "lead": {"ru": "yield выдаёт данные по одному: так читают большие файлы, постраничные API и длинные потоки, не загружая всё в память. Теория — в уроке <a href=\"generators.html\">«Генераторы и итераторы»</a>.",
                 "kk": "yield деректерді бір-бірден береді: үлкен файлдарды, бет-беттік API-ді және ұзын ағындарды бәрін жадқа жүктемей осылай оқиды. Теориясы — <a href=\"generators.html\">«Генераторлар мен итераторлар»</a> сабағында.",
                 "en": "yield hands out data one piece at a time: this is how big files, paged APIs and long streams are read without loading everything into memory. Theory — in the lesson <a href=\"generators.html\">“Generators and iterators”</a>."},
        "tasks": ["countdown", "clean_lines", "first_match", "running_total", "batches", "deltas", "all_items", "merge_streams", "walk"],
    },
    {
        "id": "sql2",
        "title": {"ru": "SQL: связи и отчёты", "kk": "SQL: байланыстар мен есептер", "en": "SQL: relations and reports"},
        "lead": {"ru": "JOIN, GROUP BY и транзакции: собираем отчёт из нескольких таблиц и не теряем данные на полпути.",
                 "kk": "JOIN, GROUP BY және транзакциялар: бірнеше кестеден есеп жинаймыз және деректерді жарты жолда жоғалтпаймыз.",
                 "en": "JOIN, GROUP BY and transactions: build a report from several tables and do not lose data halfway."},
        "tasks": ["join_authors", "post_stats", "posts_page", "post_counts", "top_authors", "upsert", "add_posts", "by_tag", "related"],
    },
    {
        "id": "dates",
        "title": {"ru": "Даты и время", "kk": "Күндер мен уақыт", "en": "Dates and time"},
        "lead": {"ru": "Возраст, «5 минут назад», часовые пояса и рабочие дни: модуль datetime в задачах, которые есть почти на каждом сайте. Теория — в уроке <a href=\"dates.html\">«Даты и время»</a>.",
                 "kk": "Жас, «5 минут бұрын», уақыт белдеулері және жұмыс күндері: datetime модулі әр сайтта дерлік кездесетін есептерде. Теориясы — <a href=\"dates.html\">«Күн мен уақыт»</a> сабағында.",
                 "en": "Age, “5 minutes ago”, time zones and working days: the datetime module in tasks that almost every site has. Theory — in the lesson <a href=\"dates.html\">“Dates and times”</a>."},
        "tasks": ["is_weekend", "human_date", "duration", "age", "time_ago", "to_local", "month_end", "add_workdays", "free_slots"],
    },
    {
        "id": "functions",
        "title": {"ru": "Функции: аргументы и замыкания", "kk": "Функциялар: аргументтер мен тұйықталулар", "en": "Functions: arguments and closures"},
        "lead": {"ru": "*args и **kwargs, функции, которые возвращают функции, и одна классическая ловушка со значением по умолчанию. Теория — в уроке <a href=\"functions.html\">«Функции подробнее»</a>.",
                 "kk": "*args пен **kwargs, функция қайтаратын функциялар және әдепкі мәнмен байланысты бір классикалық тұзақ. Теориясы — <a href=\"functions.html\">«Функциялар тереңірек»</a> сабағында.",
                 "en": "*args and **kwargs, functions that return functions, and one classic trap with a default value. Theory — in the lesson <a href=\"functions.html\">“Functions in depth”</a>."},
        "tasks": ["sum_prices", "make_price", "default_arg", "shortcuts", "make_counter", "html_tag", "pipeline", "natural_sort", "validator"],
    },
    {
        "id": "jsondata",
        "title": {"ru": "JSON и данные API", "kk": "JSON және API деректері", "en": "JSON and API data"},
        "lead": {"ru": "Ответ API редко приходит в том виде, который нужен: поля отбирают, ключи переименовывают, вложенность раскрывают и проверяют типы. Теория — в уроке <a href=\"json.html\">«JSON подробнее»</a>.",
                 "kk": "API жауабы сирек қажетті түрде келеді: өрістерді іріктейді, кілттердің атын өзгертеді, ұя салуды ашады және түрлерін тексереді. Теориясы — <a href=\"json.html\">«JSON тереңірек»</a> сабағында.",
                 "en": "An API response rarely arrives in the shape you need: fields are picked, keys renamed, nesting unfolded and types checked. Theory — in the lesson <a href=\"json.html\">“JSON in depth”</a>."},
        "tasks": ["pick", "safe_loads", "to_json", "flatten_keys", "unflatten", "snake_keys", "check_schema", "diff_keys", "merge_patch"],
    },
    {
        "id": "text",
        "title": {"ru": "Строки и текст", "kk": "Жолдар мен мәтін", "en": "Strings and text"},
        "lead": {"ru": "Сайт — это в основном текст: цены, отрывки в поиске, подсветка найденного, письма по шаблону и подсказка «Вы имели в виду…». Теория — в уроке <a href=\"strings.html\">«Строки подробнее»</a>.",
                 "kk": "Сайт — негізінен мәтін: бағалар, іздеудегі үзінділер, табылған сөзді бөлектеу, үлгі бойынша хаттар және «Мүмкін, сіз … деп айтқыңыз келді ме» кеңесі. Теориясы — <a href=\"strings.html\">«Жолдар тереңірек»</a> сабағында.",
                 "en": "A website is mostly text: prices, search snippets, highlighted matches, template emails and the “Did you mean…” hint. Theory — in the lesson <a href=\"strings.html\">“Strings in depth”</a>."},
        "tasks": ["wrap_text", "money", "palindrome", "excerpt", "highlight", "did_you_mean", "text_table", "fill_template", "line_diff"],
    },
    {
        "id": "bugs",
        "title": {"ru": "Найдите ошибку", "kk": "Қатені табыңыз", "en": "Find the bug"},
        "lead": {"ru": "В каждой задаче уже есть код, и в нём типичная ошибка новичка. Запустите проверку, прочитайте, что не так, и исправьте. Как искать ошибки — в уроке <a href=\"debugging.html\">«Как найти ошибку»</a>.",
                 "kk": "Әр есепте код бар, және онда жаңадан бастаушылардың әдеттегі қатесі бар. Тексеруді іске қосып, не дұрыс емес екенін оқып, түзетіңіз. Қатені қалай іздеу керегі — <a href=\"debugging.html\">«Қатені қалай табуға болады»</a> сабағында.",
                 "en": "Every exercise already has code with a typical beginner's bug in it. Run the check, read what is wrong and fix it. How to look for bugs — in the lesson <a href=\"debugging.html\">“How to find a bug”</a>."},
        "tasks": ["fix_return", "fix_strings", "fix_range", "fix_newline", "fix_remove", "fix_or", "fix_grid", "fix_float", "fix_lambda"],
    },
    {
        "id": "typing",
        "title": {"ru": "Аннотации типов и dataclass", "kk": "Түр аннотациялары және dataclass", "en": "Type hints and dataclasses"},
        "lead": {"ru": "Аннотации подсказывают, какие данные ждёт функция, а dataclass по ним собирает класс. Так описывают данные в FastAPI и Pydantic. Теория — в уроке <a href=\"types.html\">«Аннотации типов»</a>.",
                 "kk": "Аннотациялар функция қандай деректер күтетінін көрсетеді, ал dataclass солар бойынша класс құрастырады. FastAPI мен Pydantic-те деректер осылай сипатталады. Теориясы — <a href=\"types.html\">«Түр аннотациялары»</a> сабағында.",
                 "en": "Type hints say what data a function expects, and a dataclass builds a class from them. This is how data is described in FastAPI and Pydantic. The theory is in the lesson <a href=\"types.html\">“Type hints”</a>."},
        "tasks": ["hint_vat", "hint_none", "dc_product", "dc_cart", "dc_playlist", "dc_version", "dc_validate", "dc_frozen", "dc_from_dict"],
    },
    {
        "id": "collections",
        "title": {"ru": "Списки, словари и множества", "kk": "Тізімдер, сөздіктер және жиындар", "en": "Lists, dicts and sets"},
        "lead": {"ru": "Склад, теги, оценки и изменения в списках: здесь важно не испортить исходные данные и выбрать подходящую коллекцию. Теория — в уроке <a href=\"lists.html\">«Списки и словари»</a>.",
                 "kk": "Қойма, тегтер, бағалар және тізімдердегі өзгерістер: мұнда бастапқы деректерді бүлдірмеу және лайықты жинақты таңдау маңызды. Теориясы — <a href=\"lists.html\">«Тізімдер мен сөздіктер»</a> сабағында.",
                 "en": "A warehouse, tags, grades and changes in lists: here it matters not to spoil the original data and to choose the right collection. The theory is in the lesson <a href=\"lists.html\">“Lists and dicts”</a>."},
        "tasks": ["merge_stock", "first_repeat", "remove_zero", "copy_grid", "top_prices", "common_tags", "list_changes", "by_value"],
    },
    {
        "id": "settings",
        "title": {"ru": "Настройки и секреты", "kk": "Баптаулар мен құпиялар", "en": "Settings and secrets"},
        "lead": {"ru": "Программа получает настройки из переменных окружения и файла <code>.env</code> — строками. Здесь вместо <code>os.environ</code> обычный словарь, чтобы задачи проверялись в браузере. Теория — в уроке <a href=\"env.html\">«Переменные окружения»</a>.",
                 "kk": "Бағдарлама баптауларды орта айнымалыларынан және <code>.env</code> файлынан — жол түрінде алады. Мұнда есептер браузерде тексерілуі үшін <code>os.environ</code> орнына қарапайым сөздік қолданылады. Теориясы — <a href=\"env.html\">«Орта айнымалылары»</a> сабағында.",
                 "en": "A program gets its settings from environment variables and the <code>.env</code> file — as strings. Here a plain dictionary is used instead of <code>os.environ</code> so the tasks can be checked in the browser. The theory is in the lesson <a href=\"env.html\">“Environment variables”</a>."},
        "tasks": ["env_bool", "missing_vars", "mask_secret", "parse_env"],
    },
    {
        "id": "ent",
        "title": {
                "ru": "Подготовка к ЕНТ",
                "kk": "ҰБТ-ға дайындық",
                "en": "ENT exam prep"
        },
        "lead": {
                "ru": "Типовые задания ЕНТ по информатике: системы счисления, цифры числа, делители, строки, сортировка, рекурсия и графы. Разбор — на странице <a href=\"ent.html\">«Python для ЕНТ»</a>.",
                "kk": "Информатикадан ҰБТ-ның типтік тапсырмалары: санау жүйелері, санның цифрлары, бөлгіштер, жолдар, сұрыптау, рекурсия және графтар. Талдауы — <a href=\"ent.html\">«ҰБТ-ға арналған Python»</a> бетінде.",
                "en": "Typical tasks of Kazakhstan’s ENT informatics exam: number systems, digits of a number, divisors, strings, sorting, recursion and graphs. Explained on the page <a href=\"ent.html\">“Python for the ENT”</a>."
        },
        "tasks": [
                "ent_binary",
                "ent_digits",
                "ent_divisors",
                "ent_gcd",
                "ent_palindrome",
                "ent_from_base",
                "ent_bubble",
                "ent_second",
                "ent_power",
                "ent_path"
        ]
    },
]

TASKS = {
    "greet": {
        "level": "easy",
        "title": {"ru": "Приветствие"},
        "text": {"ru": "Напишите функцию <code>greet(name)</code>, которая возвращает строку <code>Привет, Имя!</code>. Лишние пробелы вокруг имени нужно убрать. Если имя пустое, верните <code>Привет, гость!</code>."},
        "starter": "def greet(name):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Склеить текст с переменной проще всего f-строкой: <code>f\"Привет, {name}!\"</code>.",
            "Пробелы по краям убирает <code>name.strip()</code>.",
            "Пустая строка в условии считается ложью: <code>name or 'гость'</code> вернёт «гость», если имя пустое.",
        ]},
        "solution": "def greet(name):\n    name = name.strip()\n    return f\"Привет, {name or 'гость'}!\"",
        "tests": "case('greet(\"Анна\")', \"Привет, Анна!\")\n"
                 "case('greet(\"  Ерлан \")', \"Привет, Ерлан!\", \"Уберите пробелы вокруг имени: подойдёт .strip()\")\n"
                 "case('greet(\"\")', \"Привет, гость!\", \"Для пустого имени нужен ответ «Привет, гость!»\")\n"
                 "case('greet(\"   \")', \"Привет, гость!\", \"Имя из одних пробелов тоже считается пустым\")",
    },
    "words": {
        "level": "easy",
        "title": {"ru": "Подсчёт слов"},
        "text": {"ru": "Напишите <code>count_words(text)</code>: верните словарь, где ключ — слово в нижнем регистре, а значение — сколько раз оно встретилось."},
        "starter": "def count_words(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Начните с пустого словаря <code>counts = {}</code> и пройдите циклом по словам.",
            "<code>text.lower().split()</code> переводит текст в нижний регистр и делит его по любым пробелам и переносам строк.",
            "<code>counts.get(word, 0) + 1</code> увеличивает счётчик, даже если слова ещё нет в словаре.",
        ]},
        "solution": "def count_words(text):\n    counts = {}\n    for word in text.lower().split():\n        counts[word] = counts.get(word, 0) + 1\n    return counts",
        "tests": "case('count_words(\"\")', {}, \"Для пустой строки нужен пустой словарь\")\n"
                 "case('count_words(\"Да да нет\")', {\"да\": 2, \"нет\": 1}, \"Приведите слова к нижнему регистру\")\n"
                 "case('count_words(\"a  b\\\\nb\")', {\"a\": 1, \"b\": 2}, \"Разделяйте через .split() без аргументов\")",
    },
    "strong": {
        "level": "easy",
        "title": {"ru": "Надёжный пароль"},
        "text": {"ru": "Напишите <code>is_strong(password)</code>. Пароль надёжный, если в нём не меньше 8 символов, есть хотя бы одна цифра и хотя бы одна буква. Верните <code>True</code> или <code>False</code>."},
        "starter": "def is_strong(password):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Длину строки даёт <code>len(password)</code>.",
            "<code>any(ch.isdigit() for ch in password)</code> вернёт <code>True</code>, если в пароле есть цифра.",
            "Для букв есть <code>ch.isalpha()</code>. Соедините три условия через <code>and</code>.",
        ]},
        "solution": "def is_strong(password):\n    has_digit = any(ch.isdigit() for ch in password)\n    has_letter = any(ch.isalpha() for ch in password)\n    return len(password) >= 8 and has_digit and has_letter",
        "tests": "case('is_strong(\"qwerty12\")', True)\n"
                 "case('is_strong(\"qwe12\")', False, \"Нужно не меньше 8 символов\")\n"
                 "case('is_strong(\"12345678\")', False, \"Без букв пароль не надёжный\")\n"
                 "case('is_strong(\"password\")', False, \"Без цифр пароль не надёжный\")\n"
                 "case('is_strong(\"пароль2026\")', True, \"Русские буквы тоже буквы: .isalpha()\")",
    },
    "slug": {
        "level": "medium",
        "title": {"ru": "Адрес из заголовка"},
        "text": {"ru": "Сайты превращают заголовок статьи в часть адреса: <code>My First Site</code> → <code>my-first-site</code>. Напишите <code>slugify(title)</code> для латиницы: оставьте буквы и цифры в нижнем регистре, всё остальное замените дефисом. Несколько дефисов подряд склейте в один, дефисы по краям уберите."},
        "starter": "def slugify(title):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Пройдите по символам <code>title.lower()</code>: буква или цифра (<code>ch.isalnum()</code>) остаётся, остальное становится <code>\"-\"</code>.",
            "Склеить части без лишних дефисов поможет <code>\"-\".join(...)</code> по непустым кускам после <code>split(\"-\")</code>.",
            "Если пишете через модуль <code>re</code>: <code>re.sub(r\"[^a-z0-9]+\", \"-\", title.lower()).strip(\"-\")</code>.",
        ]},
        "solution": "def slugify(title):\n    chars = [ch if ch.isalnum() else \"-\" for ch in title.lower()]\n    parts = \"\".join(chars).split(\"-\")\n    return \"-\".join(part for part in parts if part)",
        "tests": "case('slugify(\"Hello World\")', \"hello-world\")\n"
                 "case('slugify(\"  Flask & Django: 2 frameworks! \")', \"flask-django-2-frameworks\", \"Несколько знаков подряд дают один дефис\")\n"
                 "case('slugify(\"---\")', \"\", \"Дефисы по краям нужно убрать\")\n"
                 "case('slugify(\"Python3\")', \"python3\", \"Цифры остаются\")",
    },
    "query": {
        "level": "medium",
        "title": {"ru": "Разбор адреса"},
        "text": {"ru": "Напишите <code>parse_query(query)</code>. Она превращает строку <code>a=1&amp;b=2</code> в словарь <code>{\"a\": \"1\", \"b\": \"2\"}</code>. Части без знака <code>=</code> пропускайте. Значение может содержать <code>=</code>."},
        "starter": "def parse_query(query):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Сначала разделите строку на пары: <code>query.split(\"&amp;\")</code>.",
            "Пару без <code>=</code> пропустите проверкой <code>if \"=\" in part</code>.",
            "<code>part.split(\"=\", 1)</code> делит только по первому знаку <code>=</code>, остальные остаются в значении.",
        ]},
        "solution": "def parse_query(query):\n    result = {}\n    for part in query.split(\"&\"):\n        if \"=\" in part:\n            key, value = part.split(\"=\", 1)\n            result[key] = value\n    return result",
        "tests": "case('parse_query(\"\")', {}, \"Для пустой строки нужен пустой словарь\")\n"
                 "case('parse_query(\"a=1&b=2\")', {\"a\": \"1\", \"b\": \"2\"})\n"
                 "case('parse_query(\"flag&x=1\")', {\"x\": \"1\"}, \"Часть без = нужно пропустить\")\n"
                 "case('parse_query(\"token=a=b\")', {\"token\": \"a=b\"}, \"Делите только по первому =: split('=', 1)\")",
    },
    "router": {
        "level": "medium",
        "title": {"ru": "Простой маршрутизатор"},
        "text": {"ru": "Допишите <code>handle(method, path)</code>. Она ищет обработчик в словаре <code>ROUTES</code> и возвращает пару «код, текст». Если адреса нет, верните <code>(404, \"Not Found\")</code>. Если адрес есть, но метод не подходит, верните <code>(405, \"Method Not Allowed\")</code>."},
        "starter": "ROUTES = {\n    \"/\": {\"GET\": \"Главная\"},\n    \"/tasks\": {\"GET\": \"Список задач\", \"POST\": \"Задача создана\"},\n}\n\ndef handle(method, path):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Проверьте по порядку: сначала есть ли адрес, потом есть ли метод.",
            "<code>path not in ROUTES</code> означает, что такого адреса нет: это 404.",
            "Методы адреса лежат в <code>ROUTES[path]</code>. Если метода там нет — 405, иначе верните <code>200</code> и текст.",
        ]},
        "solution": "ROUTES = {\n    \"/\": {\"GET\": \"Главная\"},\n    \"/tasks\": {\"GET\": \"Список задач\", \"POST\": \"Задача создана\"},\n}\n\ndef handle(method, path):\n    if path not in ROUTES:\n        return 404, \"Not Found\"\n    if method not in ROUTES[path]:\n        return 405, \"Method Not Allowed\"\n    return 200, ROUTES[path][method]",
        "tests": "case('handle(\"GET\", \"/\")', (200, \"Главная\"))\n"
                 "case('handle(\"POST\", \"/tasks\")', (200, \"Задача создана\"))\n"
                 "case('handle(\"GET\", \"/nope\")', (404, \"Not Found\"), \"Для неизвестного адреса нужен код 404\")\n"
                 "case('handle(\"DELETE\", \"/\")', (405, \"Method Not Allowed\"), \"Для неподходящего метода нужен код 405\")",
    },
    "validate": {
        "level": "hard",
        "title": {"ru": "Проверка данных формы"},
        "text": {"ru": "Напишите <code>validate_user(data)</code>. Функция принимает словарь и возвращает список ошибок. Поле <code>name</code> обязательно, поле <code>age</code> должно быть целым числом от 1 до 120. Тексты ошибок: <code>\"name\"</code> и <code>\"age\"</code>. Если всё верно, верните пустой список."},
        "starter": "def validate_user(data):\n    errors = []\n    # ваш код\n    return errors",
        "hints": {"ru": [
            "Поля может не быть: <code>data.get(\"name\", \"\")</code> вернёт пустую строку вместо ошибки.",
            "Целое число проверяет <code>isinstance(age, int)</code>, диапазон — <code>1 &lt;= age &lt;= 120</code>.",
            "В Python <code>True</code> тоже считается <code>int</code>. Отсейте его отдельно: <code>isinstance(age, bool)</code>.",
        ]},
        "solution": "def validate_user(data):\n    errors = []\n    if not str(data.get(\"name\", \"\")).strip():\n        errors.append(\"name\")\n    age = data.get(\"age\")\n    if not isinstance(age, int) or isinstance(age, bool) or not 1 <= age <= 120:\n        errors.append(\"age\")\n    return errors",
        "tests": "case('validate_user({\"name\": \"Аружан\", \"age\": 20})', [], \"Верные данные не должны давать ошибок\")\n"
                 "case('validate_user({\"age\": 20})', [\"name\"], \"Без имени должна быть ошибка name\")\n"
                 "case('validate_user({\"name\": \"  \", \"age\": 20})', [\"name\"], \"Имя из пробелов считается пустым\")\n"
                 "case('validate_user({\"name\": \"A\", \"age\": 0})', [\"age\"], \"Возраст 0 не подходит\")\n"
                 "case('validate_user({\"name\": \"A\", \"age\": \"20\"})', [\"age\"], \"Строка не считается числом\")\n"
                 "case('validate_user({\"name\": \"A\", \"age\": True})', [\"age\"], \"True в Python тоже int: проверьте это отдельно\")\n"
                 "case('validate_user({})', [\"name\", \"age\"], \"Нужно вернуть обе ошибки по порядку\")",
    },
    "json": {
        "level": "medium",
        "title": {"ru": "Ответ в JSON"},
        "text": {"ru": "Напишите <code>tasks_json(tasks)</code>. Функция получает список словарей и возвращает строку JSON только с задачами, у которых <code>done</code> равно <code>False</code>. Кириллица должна остаться читаемой. Импорт уже есть."},
        "starter": "import json\n\ndef tasks_json(tasks):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Отберите невыполненные задачи: <code>[task for task in tasks if not task[\"done\"]]</code>.",
            "Список превращается в строку JSON функцией <code>json.dumps(...)</code>.",
            "Чтобы кириллица не стала кодами вида <code>\\u041a</code>, добавьте <code>ensure_ascii=False</code>.",
        ]},
        "solution": "import json\n\ndef tasks_json(tasks):\n    active = [task for task in tasks if not task[\"done\"]]\n    return json.dumps(active, ensure_ascii=False)",
        "tests": "import json\n"
                 "data = [{\"title\": \"Код\", \"done\": False}, {\"title\": \"Сон\", \"done\": True}]\n"
                 "case('type(tasks_json(data)).__name__', \"str\", \"Нужно вернуть строку, а не список\")\n"
                 "case('json.loads(tasks_json(data))', [{\"title\": \"Код\", \"done\": False}], \"В ответе должны остаться только невыполненные задачи\")\n"
                 "case('\"Код\" in tasks_json(data)', True, \"Добавьте ensure_ascii=False, иначе кириллица превратится в коды\")\n"
                 "case('tasks_json([])', \"[]\", \"Для пустого списка нужна строка []\")",
    },
    "render": {
        "level": "medium",
        "title": {"ru": "Свой шаблон"},
        "text": {"ru": "Шаблон — текст с пропусками. Напишите <code>render(template, data)</code>: она заменяет каждый пропуск <code>{{ имя }}</code> на значение из словаря <code>data</code>. Пробелы внутри скобок могут быть или не быть. Если ключа в словаре нет, подставьте пустую строку."},
        "starter": "import re\n\ndef render(template, data):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Найти все пропуски поможет регулярное выражение <code>r\"\\{\\{\\s*(\\w+)\\s*\\}\\}\"</code>.",
            "<code>re.sub(шаблон, функция, текст)</code> вызывает функцию для каждого найденного пропуска и подставляет её ответ.",
            "Внутри функции имя пропуска лежит в <code>match.group(1)</code>, а значение достаёт <code>str(data.get(имя, \"\"))</code>.",
        ]},
        "solution": "import re\n\ndef render(template, data):\n    def value(match):\n        return str(data.get(match.group(1), \"\"))\n    return re.sub(r\"\\{\\{\\s*(\\w+)\\s*\\}\\}\", value, template)",
        "tests": "case('render(\"Привет, {{ name }}!\", {\"name\": \"Дана\"})', \"Привет, Дана!\")\n"
                 "case('render(\"{{a}}+{{ b }}={{c}}\", {\"a\": 1, \"b\": 2, \"c\": 3})', \"1+2=3\", \"Пробелы внутри скобок необязательны, числа превратите в строку\")\n"
                 "case('render(\"[{{ missing }}]\", {})', \"[]\", \"Неизвестный ключ заменяется пустой строкой\")\n"
                 "case('render(\"без пропусков\", {\"x\": 1})', \"без пропусков\")",
    },
    "paginate": {
        "level": "medium",
        "title": {"ru": "Страницы списка"},
        "text": {"ru": "Длинный список показывают по частям. Напишите <code>paginate(items, page, per_page)</code>: верните элементы страницы номер <code>page</code> (нумерация с 1). Если страницы с таким номером нет или номер меньше 1, верните пустой список."},
        "starter": "def paginate(items, page, per_page):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Первый элемент страницы стоит на месте <code>(page - 1) * per_page</code>.",
            "Срез <code>items[start:start + per_page]</code> сам обрежется, если элементов меньше.",
            "Номер страницы меньше 1 проверьте отдельно, иначе отрицательный срез вернёт лишнее.",
        ]},
        "solution": "def paginate(items, page, per_page):\n    if page < 1:\n        return []\n    start = (page - 1) * per_page\n    return items[start:start + per_page]",
        "tests": "letters = list(\"abcdefg\")\n"
                 "case('paginate(letters, 1, 3)', [\"a\", \"b\", \"c\"])\n"
                 "case('paginate(letters, 3, 3)', [\"g\"], \"На последней странице может быть меньше элементов\")\n"
                 "case('paginate(letters, 4, 3)', [], \"Такой страницы нет: нужен пустой список\")\n"
                 "case('paginate(letters, 0, 3)', [], \"Страницы с номером 0 не бывает\")",
    },
    "add_task": {
        "level": "medium",
        "title": {"ru": "Безопасная вставка"},
        "text": {"ru": "Напишите <code>add_task(db, title)</code>: она добавляет строку в таблицу <code>tasks</code> и возвращает её <code>id</code>. Используйте параметр <code>?</code>: текст с кавычкой не должен ломать запрос."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.execute(\"CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT)\")\n\ndef add_task(db, title):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Запрос на вставку: <code>INSERT INTO tasks (title) VALUES (?)</code>.",
            "Значения передаются вторым аргументом кортежем: <code>db.execute(запрос, (title,))</code>. Запятая после <code>title</code> обязательна.",
            "<code>execute</code> возвращает курсор, а номер новой строки лежит в <code>cursor.lastrowid</code>. Не забудьте <code>db.commit()</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.execute(\"CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT)\")\n\ndef add_task(db, title):\n    cursor = db.execute(\"INSERT INTO tasks (title) VALUES (?)\", (title,))\n    db.commit()\n    return cursor.lastrowid",
        "tests": "case('add_task(db, \"Первая\")', 1, \"Верните cursor.lastrowid\")\n"
                 "case('add_task(db, \"Вторая\")', 2, \"Каждая новая строка получает следующий id\")\n"
                 "evil = \"x'); DROP TABLE tasks; --\"\n"
                 "case('add_task(db, evil)', 3, \"Текст с кавычкой не должен ломать запрос: используйте ?\")\n"
                 "case('db.execute(\"SELECT title FROM tasks WHERE id = 3\").fetchone()', (evil,), \"Текст с кавычкой должен сохраниться как есть\")",
    },
    "select": {
        "level": "easy",
        "title": {"ru": "Выборка с условием"},
        "text": {"ru": "Напишите <code>active_titles(db)</code>: верните список заголовков, у которых <code>done = 0</code>, отсортированный по алфавиту."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.execute(\"CREATE TABLE tasks (title TEXT, done INTEGER)\")\ndb.executemany(\"INSERT INTO tasks VALUES (?, ?)\", [(\"Б\", 0), (\"А\", 0), (\"В\", 1)])\n\ndef active_titles(db):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Нужен запрос <code>SELECT title FROM tasks</code> с условием <code>WHERE done = 0</code>.",
            "Сортировку по алфавиту даёт <code>ORDER BY title</code> в конце запроса.",
            "Каждая строка результата — кортеж, заголовок в нём первый: <code>[row[0] for row in rows]</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.execute(\"CREATE TABLE tasks (title TEXT, done INTEGER)\")\ndb.executemany(\"INSERT INTO tasks VALUES (?, ?)\", [(\"Б\", 0), (\"А\", 0), (\"В\", 1)])\n\ndef active_titles(db):\n    rows = db.execute(\"SELECT title FROM tasks WHERE done = 0 ORDER BY title\")\n    return [row[0] for row in rows]",
        "tests": "case('active_titles(db)', [\"А\", \"Б\"], \"Добавьте WHERE и ORDER BY и верните список строк\")\n"
                 "db.execute(\"UPDATE tasks SET done = 1\")\n"
                 "case('active_titles(db)', [], \"Если подходящих строк нет, верните пустой список\")",
    },
    "route": {
        "level": "easy",
        "title": {"ru": "Первый маршрут"},
        "text": {"ru": "Добавьте маршрут <code>GET /hello/&lt;name&gt;</code>, который возвращает JSON <code>{\"message\": \"Привет, имя!\"}</code>."},
        "starter": "from flask import Flask\n\napp = Flask(__name__)\n\n# ваш маршрут",
        "hints": {"ru": [
            "Маршрут объявляют декоратором над функцией: <code>@app.get(\"/hello/&lt;name&gt;\")</code>.",
            "Имя в угловых скобках адреса и имя аргумента функции должны совпадать: <code>def hello(name):</code>.",
            "Если вернуть словарь, Flask сам превратит его в JSON: <code>return {\"message\": f\"Привет, {name}!\"}</code>.",
        ]},
        "solution": "from flask import Flask\n\napp = Flask(__name__)\n\n@app.get(\"/hello/<name>\")\ndef hello(name):\n    return {\"message\": f\"Привет, {name}!\"}",
        "tests": "client = app.test_client()\n"
                 "case('client.get(\"/hello/Python\").status_code', 200, \"Адрес /hello/Python должен открываться с кодом 200\")\n"
                 "case('client.get(\"/hello/Python\").json', {\"message\": \"Привет, Python!\"})",
    },
    "filter": {
        "level": "medium",
        "title": {"ru": "Фильтр в адресе"},
        "text": {"ru": "Сделайте <code>GET /tasks</code>, который возвращает JSON-список задач из <code>TASKS</code>. Если в адресе есть <code>?done=1</code>, верните только выполненные, если <code>?done=0</code> — только невыполненные. Без параметра верните все."},
        "starter": "from flask import Flask, request\n\napp = Flask(__name__)\nTASKS = [\n    {\"title\": \"Купить хлеб\", \"done\": True},\n    {\"title\": \"Выучить Flask\", \"done\": False},\n]\n\n# ваш маршрут",
        "hints": {"ru": [
            "Параметр из адреса читает <code>request.args.get(\"done\")</code>. Если его нет, будет <code>None</code>.",
            "Параметр приходит строкой: сравнивайте с <code>\"1\"</code>, а не с числом.",
            "Список словарей Flask превращает в JSON сам, если вернуть его из функции.",
        ]},
        "solution": "from flask import Flask, request\n\napp = Flask(__name__)\nTASKS = [\n    {\"title\": \"Купить хлеб\", \"done\": True},\n    {\"title\": \"Выучить Flask\", \"done\": False},\n]\n\n@app.get(\"/tasks\")\ndef tasks():\n    done = request.args.get(\"done\")\n    if done is None:\n        return TASKS\n    return [task for task in TASKS if task[\"done\"] == (done == \"1\")]",
        "tests": "client = app.test_client()\n"
                 "case('len(client.get(\"/tasks\").json)', 2, \"Без параметра нужны все задачи\")\n"
                 "case('client.get(\"/tasks?done=1\").json', [{\"title\": \"Купить хлеб\", \"done\": True}], \"?done=1 — только выполненные\")\n"
                 "case('client.get(\"/tasks?done=0\").json', [{\"title\": \"Выучить Flask\", \"done\": False}], \"?done=0 — только невыполненные: параметр приходит строкой\")",
    },
    "post": {
        "level": "hard",
        "title": {"ru": "Создание записи"},
        "text": {"ru": "Сделайте <code>POST /items</code>. Он читает JSON с полем <code>title</code>. Если поля нет, оно пустое или в теле запроса вообще не JSON, верните <code>{\"error\": \"title\"}</code> с кодом 400. Иначе добавьте заголовок в список <code>items</code> и верните <code>{\"title\": ...}</code> с кодом 201."},
        "starter": "from flask import Flask, request\n\napp = Flask(__name__)\nitems = []\n\n# ваш маршрут",
        "hints": {"ru": [
            "Маршрут для отправки данных объявляют через <code>@app.post(\"/items\")</code>.",
            "<code>request.get_json(silent=True) or {}</code> не падает, если прислали не JSON, а даёт пустой словарь.",
            "Код ответа ставится вторым значением: <code>return {\"error\": \"title\"}, 400</code>.",
        ]},
        "solution": "from flask import Flask, request\n\napp = Flask(__name__)\nitems = []\n\n@app.post(\"/items\")\ndef create_item():\n    data = request.get_json(silent=True) or {}\n    title = str(data.get(\"title\", \"\")).strip()\n    if not title:\n        return {\"error\": \"title\"}, 400\n    items.append(title)\n    return {\"title\": title}, 201",
        "tests": "client = app.test_client()\n"
                 "case('client.post(\"/items\", json={}).status_code', 400, \"Без title нужен код 400\")\n"
                 "case('client.post(\"/items\", json={\"title\": \"  \"}).status_code', 400, \"Пустой title тоже даёт 400\")\n"
                 "case('client.post(\"/items\", data=\"не json\").status_code', 400, \"Неверный JSON не должен приводить к падению: get_json(silent=True)\")\n"
                 "case('client.post(\"/items\", json={\"title\": \"Книга\"}).status_code', 201, \"При успехе нужен код 201: return {...}, 201\")\n"
                 "case('items', [\"Книга\"], \"Заголовок должен попасть в список items\")\n"
                 "case('client.post(\"/items\", json={\"title\": \"Ручка\"}).json', {\"title\": \"Ручка\"})",
    },
    "detail": {
        "level": "hard",
        "title": {"ru": "Одна запись или 404"},
        "text": {"ru": "Сделайте <code>GET /tasks/&lt;int:task_id&gt;</code>. Если задача с таким номером есть в словаре <code>TASKS</code>, верните её JSON. Если нет, верните <code>{\"error\": \"not found\"}</code> с кодом 404."},
        "starter": "from flask import Flask\n\napp = Flask(__name__)\nTASKS = {\n    1: {\"id\": 1, \"title\": \"Купить хлеб\"},\n    2: {\"id\": 2, \"title\": \"Выучить Flask\"},\n}\n\n# ваш маршрут",
        "hints": {"ru": [
            "<code>&lt;int:task_id&gt;</code> в адресе превращает часть пути в число и передаёт его в функцию.",
            "<code>TASKS.get(task_id)</code> вернёт <code>None</code>, если такой задачи нет.",
            "Для отсутствующей задачи: <code>return {\"error\": \"not found\"}, 404</code>.",
        ]},
        "solution": "from flask import Flask\n\napp = Flask(__name__)\nTASKS = {\n    1: {\"id\": 1, \"title\": \"Купить хлеб\"},\n    2: {\"id\": 2, \"title\": \"Выучить Flask\"},\n}\n\n@app.get(\"/tasks/<int:task_id>\")\ndef task_detail(task_id):\n    task = TASKS.get(task_id)\n    if task is None:\n        return {\"error\": \"not found\"}, 404\n    return task",
        "tests": "client = app.test_client()\n"
                 "case('client.get(\"/tasks/2\").json', {\"id\": 2, \"title\": \"Выучить Flask\"})\n"
                 "case('client.get(\"/tasks/99\").status_code', 404, \"Для несуществующей задачи нужен код 404\")\n"
                 "case('client.get(\"/tasks/99\").json', {\"error\": \"not found\"})\n"
                 "case('client.get(\"/tasks/abc\").status_code', 404, \"<int:...> пропускает только числа\")",
    },
    "total": {
        "level": "easy",
        "title": {"ru": "Сумма покупок"},
        "text": {"ru": "Напишите <code>total(prices)</code>: функция получает список цен и возвращает их сумму. Для пустого списка верните <code>0</code>."},
        "starter": "def total(prices):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Заведите переменную <code>result = 0</code> и прибавляйте к ней каждую цену в цикле <code>for</code>.",
            "Короткий путь: встроенная функция <code>sum(prices)</code> делает то же самое.",
        ]},
        "solution": "def total(prices):\n    result = 0\n    for price in prices:\n        result += price\n    return result",
        "tests": "case('total([100, 250, 50])', 400)\ncase('total([])', 0)\ncase('total([1.5, 2.5])', 4.0)",
    },
    "evens": {
        "level": "easy",
        "title": {"ru": "Только чётные"},
        "text": {"ru": "Напишите <code>only_even(numbers)</code>: верните новый список, в котором остались только чётные числа в том же порядке."},
        "starter": "def only_even(numbers):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Число чётное, если остаток от деления на 2 равен нулю: <code>n % 2 == 0</code>.",
            "Начните с пустого списка и добавляйте подходящие числа через <code>.append(n)</code>.",
        ]},
        "solution": "def only_even(numbers):\n    return [n for n in numbers if n % 2 == 0]",
        "tests": "case('only_even([1, 2, 3, 4])', [2, 4])\ncase('only_even([7, 9])', [])\ncase('only_even([0, -2, 5])', [0, -2])",
    },
    "truncate": {
        "level": "easy",
        "title": {"ru": "Короткий анонс"},
        "text": {"ru": "Напишите <code>truncate(text, limit)</code>. Если текст не длиннее <code>limit</code> символов, верните его как есть. Иначе верните первые <code>limit</code> символов и три точки <code>...</code>."},
        "starter": "def truncate(text, limit):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Первые символы строки даёт срез: <code>text[:limit]</code>.",
            "Сначала проверьте длину: <code>if len(text) &lt;= limit</code>.",
        ]},
        "solution": "def truncate(text, limit):\n    if len(text) <= limit:\n        return text\n    return text[:limit] + \"...\"",
        "tests": "case('truncate(\"Python\", 10)', \"Python\")\ncase('truncate(\"Python for the web\", 6)', \"Python...\")\ncase('truncate(\"Flask\", 5)', \"Flask\")",
    },
    "longest": {
        "level": "medium",
        "title": {"ru": "Самое длинное слово"},
        "text": {"ru": "Напишите <code>longest(words)</code>: верните самое длинное слово из списка. Если таких несколько, верните первое из них. Для пустого списка верните пустую строку."},
        "starter": "def longest(words):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Храните лучшее слово в переменной <code>best = \"\"</code> и сравнивайте длины через <code>len()</code>.",
            "Чтобы при равной длине осталось первое слово, сравнивайте строго: <code>len(word) &gt; len(best)</code>.",
        ]},
        "solution": "def longest(words):\n    best = \"\"\n    for word in words:\n        if len(word) > len(best):\n            best = word\n    return best",
        "tests": "case('longest([\"api\", \"python\", \"web\"])', \"python\")\ncase('longest([\"html\", \"json\"])', \"html\")\ncase('longest([])', \"\")",
    },
    "unique": {
        "level": "medium",
        "title": {"ru": "Без повторов"},
        "text": {"ru": "Напишите <code>unique(items)</code>: верните список без повторов. Порядок первых появлений должен сохраниться."},
        "starter": "def unique(items):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Проверить, есть ли элемент в списке, можно через <code>item not in result</code>.",
            "Через <code>set()</code> повторы уйдут, но порядок может измениться, поэтому здесь нужен цикл.",
        ]},
        "solution": "def unique(items):\n    result = []\n    for item in items:\n        if item not in result:\n            result.append(item)\n    return result",
        "tests": "case('unique([\"a\", \"b\", \"a\", \"c\", \"b\"])', [\"a\", \"b\", \"c\"])\ncase('unique([3, 3, 3])', [3])\ncase('unique([])', [])",
    },
    "initials": {
        "level": "medium",
        "title": {"ru": "Инициалы"},
        "text": {"ru": "Напишите <code>initials(full_name)</code>: из имени и фамилии сделайте инициалы. Из <code>Aru Bekova</code> должно получиться <code>A. B.</code> Буквы делайте заглавными, лишние пробелы не учитывайте."},
        "starter": "def initials(full_name):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>full_name.split()</code> делит строку на слова и сам убирает лишние пробелы.",
            "Первая буква слова — <code>part[0]</code>, заглавной её делает <code>.upper()</code>. Соберите части через <code>\" \".join(...)</code>.",
        ]},
        "solution": "def initials(full_name):\n    parts = full_name.split()\n    return \" \".join(part[0].upper() + \".\" for part in parts)",
        "tests": "case('initials(\"Aru Bekova\")', \"A. B.\")\ncase('initials(\"  dana   ali \")', \"D. A.\")\ncase('initials(\"Python\")', \"P.\")",
    },
    "status": {
        "level": "easy",
        "title": {"ru": "Текст статуса"},
        "text": {"ru": "Напишите <code>status_text(code)</code>: по коду ответа верните его название. <code>200</code> — <code>OK</code>, <code>201</code> — <code>Created</code>, <code>404</code> — <code>Not Found</code>, <code>500</code> — <code>Internal Server Error</code>. Для остальных кодов верните <code>Unknown</code>."},
        "starter": "def status_text(code):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Удобно хранить пары в словаре: <code>{200: \"OK\", 404: \"Not Found\"}</code>.",
            "<code>names.get(code, \"Unknown\")</code> вернёт запасное значение, если кода нет в словаре.",
        ]},
        "solution": "def status_text(code):\n    names = {200: \"OK\", 201: \"Created\", 404: \"Not Found\", 500: \"Internal Server Error\"}\n    return names.get(code, \"Unknown\")",
        "tests": "case('status_text(200)', \"OK\")\ncase('status_text(201)', \"Created\")\ncase('status_text(404)', \"Not Found\")\ncase('status_text(500)', \"Internal Server Error\")\ncase('status_text(418)', \"Unknown\")",
    },
    "mime": {
        "level": "medium",
        "title": {"ru": "Тип файла"},
        "text": {"ru": "Сервер сообщает браузеру тип файла в заголовке <code>Content-Type</code>. Напишите <code>content_type(filename)</code>: для <code>.html</code> верните <code>text/html</code>, для <code>.css</code> — <code>text/css</code>, для <code>.js</code> — <code>text/javascript</code>, для <code>.json</code> — <code>application/json</code>, для остальных — <code>application/octet-stream</code>. Регистр букв в имени не важен."},
        "starter": "def content_type(filename):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Расширение — это часть после последней точки: <code>filename.rsplit(\".\", 1)[-1]</code>.",
            "Приведите имя к нижнему регистру через <code>.lower()</code> и возьмите тип из словаря через <code>.get()</code> с запасным значением.",
        ]},
        "solution": "def content_type(filename):\n    types = {\"html\": \"text/html\", \"css\": \"text/css\", \"js\": \"text/javascript\", \"json\": \"application/json\"}\n    extension = filename.lower().rsplit(\".\", 1)[-1]\n    return types.get(extension, \"application/octet-stream\")",
        "tests": "case('content_type(\"index.html\")', \"text/html\")\ncase('content_type(\"styles.css\")', \"text/css\")\ncase('content_type(\"app.min.js\")', \"text/javascript\")\ncase('content_type(\"DATA.JSON\")', \"application/json\")\ncase('content_type(\"photo.png\")', \"application/octet-stream\")",
    },
    "build_url": {
        "level": "medium",
        "title": {"ru": "Адрес с параметрами"},
        "text": {"ru": "Напишите <code>build_url(path, params)</code>: добавьте к пути параметры из словаря. Из <code>\"/search\"</code> и <code>{\"q\": \"flask\", \"page\": 2}</code> должно получиться <code>/search?q=flask&amp;page=2</code>. Если словарь пустой, верните путь без знака вопроса."},
        "starter": "def build_url(path, params):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Пары ключ и значение даёт <code>params.items()</code>. Каждую превратите в строку <code>f\"{key}={value}\"</code>.",
            "Соедините пары через <code>\"&amp;\".join(pairs)</code> и добавьте к пути после знака <code>?</code>.",
        ]},
        "solution": "def build_url(path, params):\n    if not params:\n        return path\n    pairs = [f\"{key}={value}\" for key, value in params.items()]\n    return path + \"?\" + \"&\".join(pairs)",
        "tests": "case('build_url(\"/search\", {\"q\": \"flask\", \"page\": 2})', \"/search?q=flask&page=2\")\ncase('build_url(\"/tasks\", {})', \"/tasks\")\ncase('build_url(\"/\", {\"lang\": \"kk\"})', \"/?lang=kk\")",
    },
    "cookie": {
        "level": "medium",
        "title": {"ru": "Разбор cookie"},
        "text": {"ru": "Напишите <code>parse_cookie(header)</code>: превратите строку заголовка <code>theme=dark; lang=kk</code> в словарь <code>{\"theme\": \"dark\", \"lang\": \"kk\"}</code>. Для пустой строки верните пустой словарь. В значении может встретиться знак <code>=</code>."},
        "starter": "def parse_cookie(header):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Сначала разделите строку по <code>;</code>, затем у каждой части уберите пробелы через <code>.strip()</code>.",
            "<code>part.split(\"=\", 1)</code> делит только по первому знаку равно, поэтому значение <code>a=b</code> останется целым.",
        ]},
        "solution": "def parse_cookie(header):\n    result = {}\n    for part in header.split(\";\"):\n        if \"=\" in part:\n            key, value = part.strip().split(\"=\", 1)\n            result[key] = value\n    return result",
        "tests": "case('parse_cookie(\"theme=dark; lang=kk\")', {\"theme\": \"dark\", \"lang\": \"kk\"})\ncase('parse_cookie(\"\")', {})\ncase('parse_cookie(\"token=a=b\")', {\"token\": \"a=b\"})",
    },
    "redirect": {
        "level": "medium",
        "title": {"ru": "Безопасный переход"},
        "text": {"ru": "После входа сайт возвращает человека на адрес из параметра <code>next</code>. Напишите <code>is_safe_redirect(url)</code>: верните <code>True</code>, только если адрес ведёт на этот же сайт: начинается с одной косой черты <code>/</code>, за которой нет второй. Адрес <code>//evil.example</code> браузер считает чужим сайтом. Обратную косую черту <code>\\</code> браузер читает как <code>/</code>, а табуляцию и переносы строк выбрасывает, поэтому <code>/\\evil.example</code> тоже ведёт на чужой сайт. Если в адресе есть <code>\\</code>, табуляция (<code>\\t</code>), <code>\\r</code> или <code>\\n</code>, верните <code>False</code>."},
        "starter": "def is_safe_redirect(url):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Начало строки проверяет <code>url.startswith(\"/\")</code>.",
            "Добавьте второе условие через <code>and not</code>: адрес не должен начинаться с <code>//</code>.",
            "Опасные символы переберите циклом: <code>for bad in (\"\\\\\", \"\\t\", \"\\r\", \"\\n\"):</code>, и если <code>bad in url</code>, сразу верните <code>False</code>.",
        ]},
        "solution": "def is_safe_redirect(url):\n    for bad in (\"\\\\\", \"\\t\", \"\\r\", \"\\n\"):\n        if bad in url:\n            return False\n    return url.startswith(\"/\") and not url.startswith(\"//\")",
        "tests": "case('is_safe_redirect(\"/profile\")', True)\ncase('is_safe_redirect(\"/tasks?page=2\")', True)\ncase('is_safe_redirect(\"https://evil.example\")', False)\ncase('is_safe_redirect(\"//evil.example\")', False)\ncase('is_safe_redirect(\"/\\\\\\\\evil.example\")', False, \"Браузер читает обратную косую черту как /: такой адрес ведёт на чужой сайт\")\ncase('is_safe_redirect(\"/\\\\t/evil.example\")', False, \"Табуляцию браузер выбрасывает, и остаётся //evil.example\")\ncase('is_safe_redirect(\"/ok\\\\r\\\\nevil\")', False, \"Переносы строк \\\\r и \\\\n в адресе тоже запрещены\")\ncase('is_safe_redirect(\"\")', False)",
    },
    "clean": {
        "level": "easy",
        "title": {"ru": "Чистый заголовок"},
        "text": {"ru": "Напишите <code>clean_title(value)</code>: уберите пробелы по краям, а несколько пробелов подряд внутри замените одним. Из <code>\"  Buy   bread \"</code> должно получиться <code>Buy bread</code>."},
        "starter": "def clean_title(value):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>value.split()</code> без аргументов делит строку по любым пробелам и отбрасывает пустые части.",
            "Соберите слова обратно через <code>\" \".join(...)</code>.",
        ]},
        "solution": "def clean_title(value):\n    return \" \".join(value.split())",
        "tests": "case('clean_title(\"  Buy   bread \")', \"Buy bread\")\ncase('clean_title(\"Flask\")', \"Flask\")\ncase('clean_title(\"   \")', \"\")",
    },
    "to_int": {
        "level": "medium",
        "title": {"ru": "Число из формы"},
        "text": {"ru": "Поля формы всегда приходят строками. Напишите <code>to_int(value, default)</code>: превратите строку в целое число. Пробелы по краям не мешают. Если в строке не число, верните <code>default</code>."},
        "starter": "def to_int(value, default):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>int(\"abc\")</code> вызывает ошибку <code>ValueError</code>. Её ловит блок <code>try</code> / <code>except ValueError</code>.",
            "В блоке <code>except</code> просто верните запасное значение: <code>return default</code>.",
        ]},
        "solution": "def to_int(value, default):\n    try:\n        return int(value.strip())\n    except ValueError:\n        return default",
        "tests": "case('to_int(\"42\", 0)', 42)\ncase('to_int(\" 7 \", 0)', 7)\ncase('to_int(\"abc\", 1)', 1)\ncase('to_int(\"\", 5)', 5)\ncase('to_int(\"-3\", 0)', -3)",
    },
    "missing": {
        "level": "medium",
        "title": {"ru": "Обязательные поля"},
        "text": {"ru": "Напишите <code>missing_fields(data, required)</code>. <code>data</code> — словарь с данными формы, <code>required</code> — список обязательных полей. Верните список тех полей, которых нет в словаре или которые пустые. Строка из одних пробелов тоже пустая. Порядок — как в <code>required</code>."},
        "starter": "def missing_fields(data, required):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>data.get(name, \"\")</code> вернёт пустую строку, если поля нет.",
            "Пустоту проверяет <code>not value.strip()</code>: у строки из пробелов после <code>.strip()</code> ничего не остаётся.",
        ]},
        "solution": "def missing_fields(data, required):\n    return [name for name in required if not str(data.get(name, \"\")).strip()]",
        "tests": "case('missing_fields({\"name\": \"Aru\", \"email\": \"\"}, [\"name\", \"email\"])', [\"email\"])\ncase('missing_fields({}, [\"name\", \"email\"])', [\"name\", \"email\"])\ncase('missing_fields({\"name\": \"  \"}, [\"name\"])', [\"name\"])\ncase('missing_fields({\"name\": \"Aru\"}, [\"name\"])', [])",
    },
    "escape": {
        "level": "medium",
        "title": {"ru": "Безопасный вывод"},
        "text": {"ru": "Напишите <code>escape_html(text)</code>: замените знак <code>&amp;</code> на <code>&amp;amp;</code>, <code>&lt;</code> на <code>&amp;lt;</code>, <code>&gt;</code> на <code>&amp;gt;</code>. Тогда текст пользователя покажется на странице как текст и не станет тегом."},
        "starter": "def escape_html(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Замену делает <code>text.replace(\"&lt;\", \"&amp;lt;\")</code>. Результат нужно сохранить: строки не меняются на месте.",
            "Начните со знака <code>&amp;</code>. Иначе он заменится второй раз внутри уже готовых <code>&amp;lt;</code>.",
        ]},
        "solution": "def escape_html(text):\n    text = text.replace(\"&\", \"&amp;\")\n    text = text.replace(\"<\", \"&lt;\")\n    return text.replace(\">\", \"&gt;\")",
        "tests": "case('escape_html(\"<b>hi</b>\")', \"&lt;b&gt;hi&lt;/b&gt;\")\ncase('escape_html(\"Tom & Jerry\")', \"Tom &amp; Jerry\")\ncase('escape_html(\"a < b\")', \"a &lt; b\")\ncase('escape_html(\"&lt;\")', \"&amp;lt;\")",
    },
    "email": {
        "level": "hard",
        "title": {"ru": "Похоже на почту"},
        "text": {"ru": "Напишите <code>is_email(value)</code>: грубая проверка адреса почты. В адресе нет пробелов, ровно один знак <code>@</code>, перед ним есть хотя бы один символ, а после него есть точка, которая стоит не в начале и не в конце."},
        "starter": "def is_email(value):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Сколько раз встречается символ, считает <code>value.count(\"@\")</code>.",
            "Разделите адрес на две части: <code>name, domain = value.split(\"@\")</code>, и проверьте каждую отдельно.",
        ]},
        "solution": "def is_email(value):\n    if \" \" in value or value.count(\"@\") != 1:\n        return False\n    name, domain = value.split(\"@\")\n    if not name or \".\" not in domain:\n        return False\n    return not domain.startswith(\".\") and not domain.endswith(\".\")",
        "tests": "case('is_email(\"aru@example.com\")', True)\ncase('is_email(\"aru.example.com\")', False)\ncase('is_email(\"a@b@example.com\")', False)\ncase('is_email(\"@example.com\")', False)\ncase('is_email(\"aru@example\")', False)\ncase('is_email(\"aru @example.com\")', False)\ncase('is_email(\"aru@example.\")', False)",
    },
    "count": {
        "level": "easy",
        "title": {"ru": "Сколько осталось"},
        "text": {"ru": "Напишите <code>count_active(db)</code>: верните число задач, у которых <code>done = 0</code>. Считать должна база, а не Python."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.execute(\"CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT, done INTEGER)\")\ndb.executemany(\"INSERT INTO tasks (title, done) VALUES (?, ?)\", [(\"Buy bread\", 1), (\"Learn Flask\", 0), (\"Write tests\", 0)])\n\ndef count_active(db):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Строки считает запрос <code>SELECT COUNT(*) FROM tasks WHERE done = 0</code>.",
            "<code>.fetchone()</code> вернёт одну строку-кортеж, число в ней первое: <code>row[0]</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.execute(\"CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT, done INTEGER)\")\ndb.executemany(\"INSERT INTO tasks (title, done) VALUES (?, ?)\", [(\"Buy bread\", 1), (\"Learn Flask\", 0), (\"Write tests\", 0)])\n\ndef count_active(db):\n    row = db.execute(\"SELECT COUNT(*) FROM tasks WHERE done = 0\").fetchone()\n    return row[0]",
        "tests": "case('count_active(db)', 2)\ndb.execute(\"UPDATE tasks SET done = 1\")\ncase('count_active(db)', 0)",
    },
    "delete_done": {
        "level": "easy",
        "title": {"ru": "Удалить выполненные"},
        "text": {"ru": "Напишите <code>delete_done(db)</code>: удалите все выполненные задачи (<code>done = 1</code>) и верните, сколько строк удалено."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.execute(\"CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT, done INTEGER)\")\ndb.executemany(\"INSERT INTO tasks (title, done) VALUES (?, ?)\", [(\"Buy bread\", 1), (\"Learn Flask\", 0), (\"Write tests\", 0)])\n\ndef delete_done(db):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Запрос на удаление: <code>DELETE FROM tasks WHERE done = 1</code>.",
            "Число удалённых строк лежит в <code>cursor.rowcount</code>. Не забудьте <code>db.commit()</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.execute(\"CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT, done INTEGER)\")\ndb.executemany(\"INSERT INTO tasks (title, done) VALUES (?, ?)\", [(\"Buy bread\", 1), (\"Learn Flask\", 0), (\"Write tests\", 0)])\n\ndef delete_done(db):\n    cursor = db.execute(\"DELETE FROM tasks WHERE done = 1\")\n    db.commit()\n    return cursor.rowcount",
        "tests": "case('delete_done(db)', 1)\ncase('db.execute(\"SELECT COUNT(*) FROM tasks\").fetchone()', (2,))\ncase('delete_done(db)', 0)",
    },
    "mark_done": {
        "level": "medium",
        "title": {"ru": "Отметить выполненной"},
        "text": {"ru": "Напишите <code>mark_done(db, task_id)</code>: поставьте задаче с этим номером <code>done = 1</code>. Верните <code>True</code>, если такая задача была, и <code>False</code>, если её нет. Остальные задачи менять нельзя."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.execute(\"CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT, done INTEGER)\")\ndb.executemany(\"INSERT INTO tasks (title, done) VALUES (?, ?)\", [(\"Buy bread\", 1), (\"Learn Flask\", 0), (\"Write tests\", 0)])\n\ndef mark_done(db, task_id):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Запрос на изменение: <code>UPDATE tasks SET done = 1 WHERE id = ?</code>. Без <code>WHERE</code> изменятся все строки.",
            "Сколько строк изменилось, показывает <code>cursor.rowcount</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.execute(\"CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT, done INTEGER)\")\ndb.executemany(\"INSERT INTO tasks (title, done) VALUES (?, ?)\", [(\"Buy bread\", 1), (\"Learn Flask\", 0), (\"Write tests\", 0)])\n\ndef mark_done(db, task_id):\n    cursor = db.execute(\"UPDATE tasks SET done = 1 WHERE id = ?\", (task_id,))\n    db.commit()\n    return cursor.rowcount == 1",
        "tests": "case('mark_done(db, 2)', True)\ncase('db.execute(\"SELECT done FROM tasks WHERE id = 2\").fetchone()', (1,))\ncase('db.execute(\"SELECT done FROM tasks WHERE id = 3\").fetchone()', (0,))\ncase('mark_done(db, 99)', False)",
    },
    "search": {
        "level": "hard",
        "title": {"ru": "Поиск по тексту"},
        "text": {"ru": "Напишите <code>search(db, text)</code>: верните заголовки задач, в которых встречается <code>text</code>, в порядке <code>id</code>. Текст передавайте через параметр <code>?</code>, чтобы кавычка в поиске не сломала запрос."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.execute(\"CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT, done INTEGER)\")\ndb.executemany(\"INSERT INTO tasks (title, done) VALUES (?, ?)\", [(\"Buy bread\", 1), (\"Learn Flask\", 0), (\"Write tests\", 0)])\n\ndef search(db, text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Поиск по части строки делает <code>WHERE title LIKE ?</code>, а знак <code>%</code> означает «любые символы».",
            "Знаки процента добавьте к значению, а не к запросу: <code>(\"%\" + text + \"%\",)</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.execute(\"CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT, done INTEGER)\")\ndb.executemany(\"INSERT INTO tasks (title, done) VALUES (?, ?)\", [(\"Buy bread\", 1), (\"Learn Flask\", 0), (\"Write tests\", 0)])\n\ndef search(db, text):\n    rows = db.execute(\"SELECT title FROM tasks WHERE title LIKE ? ORDER BY id\", (\"%\" + text + \"%\",))\n    return [row[0] for row in rows]",
        "tests": "case('search(db, \"Flask\")', [\"Learn Flask\"])\ncase('search(db, \"e\")', [\"Buy bread\", \"Learn Flask\", \"Write tests\"])\ncase('search(db, \"django\")', [])\ncase('search(db, \"x\\'; DROP TABLE tasks; --\")', [])\ncase('db.execute(\"SELECT COUNT(*) FROM tasks\").fetchone()', (3,))",
    },
    "health": {
        "level": "easy",
        "title": {"ru": "Проверка связи"},
        "text": {"ru": "Добавьте маршрут <code>GET /health</code>, который возвращает JSON <code>{\"status\": \"ok\"}</code>. Такой адрес делают, чтобы проверять, жив ли сервер. На <code>POST</code> он отвечать не должен."},
        "starter": "from flask import Flask\n\napp = Flask(__name__)\n\n# ваш маршрут",
        "hints": {"ru": [
            "Маршрут только для GET объявляют так: <code>@app.get(\"/health\")</code>.",
            "Верните из функции словарь: Flask сам превратит его в JSON.",
        ]},
        "solution": "from flask import Flask\n\napp = Flask(__name__)\n\n@app.get(\"/health\")\ndef health():\n    return {\"status\": \"ok\"}",
        "tests": "client = app.test_client()\ncase('client.get(\"/health\").status_code', 200)\ncase('client.get(\"/health\").json', {\"status\": \"ok\"})\ncase('client.post(\"/health\").status_code', 405)",
    },
    "square": {
        "level": "easy",
        "title": {"ru": "Число в адресе"},
        "text": {"ru": "Сделайте <code>GET /square/&lt;int:n&gt;</code>: верните JSON с числом и его квадратом, например <code>{\"n\": 4, \"square\": 16}</code>. Адрес <code>/square/abc</code> должен давать 404."},
        "starter": "from flask import Flask\n\napp = Flask(__name__)\n\n# ваш маршрут",
        "hints": {"ru": [
            "<code>&lt;int:n&gt;</code> в адресе пропускает только числа и передаёт в функцию уже число, а не строку.",
            "Функция должна принимать аргумент с тем же именем: <code>def square(n):</code>.",
        ]},
        "solution": "from flask import Flask\n\napp = Flask(__name__)\n\n@app.get(\"/square/<int:n>\")\ndef square(n):\n    return {\"n\": n, \"square\": n * n}",
        "tests": "client = app.test_client()\ncase('client.get(\"/square/4\").json', {\"n\": 4, \"square\": 16})\ncase('client.get(\"/square/0\").json', {\"n\": 0, \"square\": 0})\ncase('client.get(\"/square/abc\").status_code', 404)",
    },
    "search_q": {
        "level": "medium",
        "title": {"ru": "Обязательный параметр"},
        "text": {"ru": "Сделайте <code>GET /search</code>. Если в адресе есть непустой параметр <code>q</code>, верните <code>{\"q\": значение}</code>. Если параметра нет или он из одних пробелов, верните <code>{\"error\": \"q\"}</code> с кодом 400."},
        "starter": "from flask import Flask, request\n\napp = Flask(__name__)\n\n# ваш маршрут",
        "hints": {"ru": [
            "Параметр читает <code>request.args.get(\"q\", \"\")</code>: второе значение вернётся, если параметра нет.",
            "Код ответа ставится вторым значением: <code>return {\"error\": \"q\"}, 400</code>.",
        ]},
        "solution": "from flask import Flask, request\n\napp = Flask(__name__)\n\n@app.get(\"/search\")\ndef search():\n    q = request.args.get(\"q\", \"\").strip()\n    if not q:\n        return {\"error\": \"q\"}, 400\n    return {\"q\": q}",
        "tests": "client = app.test_client()\ncase('client.get(\"/search?q=flask\").json', {\"q\": \"flask\"})\ncase('client.get(\"/search\").status_code', 400)\ncase('client.get(\"/search\").json', {\"error\": \"q\"})\ncase('client.get(\"/search?q=%20\").status_code', 400)",
    },
    "remove": {
        "level": "hard",
        "title": {"ru": "Удаление по номеру"},
        "text": {"ru": "Сделайте <code>DELETE /tasks/&lt;int:task_id&gt;</code>. Если задача есть в словаре <code>TASKS</code>, удалите её и верните пустой ответ с кодом 204. Если её нет, верните <code>{\"error\": \"not found\"}</code> с кодом 404."},
        "starter": "from flask import Flask\n\napp = Flask(__name__)\nTASKS = {1: \"Buy bread\", 2: \"Learn Flask\"}\n\n# ваш маршрут",
        "hints": {"ru": [
            "Маршрут для удаления объявляют через <code>@app.delete(...)</code>. Из словаря элемент убирает <code>del TASKS[task_id]</code>.",
            "Пустой ответ с кодом: <code>return \"\", 204</code>.",
        ]},
        "solution": "from flask import Flask\n\napp = Flask(__name__)\nTASKS = {1: \"Buy bread\", 2: \"Learn Flask\"}\n\n@app.delete(\"/tasks/<int:task_id>\")\ndef delete_task(task_id):\n    if task_id not in TASKS:\n        return {\"error\": \"not found\"}, 404\n    del TASKS[task_id]\n    return \"\", 204",
        "tests": "client = app.test_client()\ncase('client.delete(\"/tasks/1\").status_code', 204)\ncase('TASKS', {2: \"Learn Flask\"})\ncase('client.delete(\"/tasks/1\").status_code', 404)\ncase('client.delete(\"/tasks/9\").json', {\"error\": \"not found\"})\ncase('client.get(\"/tasks/2\").status_code', 405)",
    },
    "open_titles": {
        "level": "easy",
        "title": {"ru": "Задачи из ответа API"},
        "text": {"ru": "Ответ API пришёл строкой в формате JSON: список задач вида <code>{\"title\": ..., \"done\": ...}</code>. Напишите <code>open_titles(text)</code>: верните список названий невыполненных задач в том же порядке."},
        "starter": "import json\n\ndef open_titles(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Строку JSON превращает в список Python <code>json.loads(text)</code>.",
            "В JSON <code>false</code>, а в Python — <code>False</code>: после <code>json.loads</code> проверяйте <code>not task[\"done\"]</code>.",
            "Список названий удобно собрать генератором: <code>[task[\"title\"] for task in tasks if ...]</code>.",
        ]},
        "solution": "import json\n\ndef open_titles(text):\n    tasks = json.loads(text)\n    return [task[\"title\"] for task in tasks if not task[\"done\"]]",
        "tests": "DATA = '[{\"title\": \"Flask\", \"done\": true}, {\"title\": \"Django\", \"done\": false}, {\"title\": \"FastAPI\", \"done\": false}]'\n"
                 "case('open_titles(DATA)', [\"Django\", \"FastAPI\"])\n"
                 "case('open_titles(\"[]\")', [], \"Для пустого списка задач нужен пустой список\")\n"
                 "case('open_titles(\\'[{\"title\": \"Git\", \"done\": true}]\\')', [], \"Выполненные задачи в ответ не попадают\")",
    },
    "retry": {
        "level": "easy",
        "title": {"ru": "Повторить запрос?"},
        "text": {"ru": "Не каждую ошибку стоит повторять. Напишите <code>should_retry(status)</code>: верните <code>True</code> для кода <code>429</code> (слишком много запросов) и для всех ошибок сервера <code>500</code>–<code>599</code>. Для остальных кодов — <code>False</code>."},
        "starter": "def should_retry(status):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Два условия соединяет <code>or</code>: код равен 429 или лежит в диапазоне ошибок сервера.",
            "Диапазон проверяет двойное сравнение: <code>500 &lt;= status &lt;= 599</code>.",
        ]},
        "solution": "def should_retry(status):\n    return status == 429 or 500 <= status <= 599",
        "tests": "case('should_retry(503)', True)\n"
                 "case('should_retry(429)', True, \"429 Too Many Requests: сервер просит подождать и повторить\")\n"
                 "case('should_retry(404)', False, \"404 не исправится повтором: такого адреса нет\")\n"
                 "case('should_retry(200)', False)\n"
                 "case('should_retry(599)', True, \"Все коды 5xx — ошибки сервера\")\n"
                 "case('should_retry(600)', False, \"Код 600 уже не ошибка сервера\")",
    },
    "price": {
        "level": "easy",
        "title": {"ru": "Цена со страницы"},
        "text": {"ru": "Парсер достал цену текстом: <code>4 500 ₸</code>. Напишите <code>parse_price(text)</code>, которая возвращает число <code>4500</code>. Между цифрами может стоять и обычный пробел, и неразрывный (<code>\\xa0</code>)."},
        "starter": "def parse_price(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Проще оставить только цифры: <code>ch.isdigit()</code> отвечает, цифра ли символ.",
            "<code>\"\".join(ch for ch in text if ch.isdigit())</code> склеит цифры в строку, а <code>int(...)</code> превратит её в число.",
        ]},
        "solution": "def parse_price(text):\n    digits = \"\".join(ch for ch in text if ch.isdigit())\n    return int(digits)",
        "tests": "case('parse_price(\"4 500 ₸\")', 4500)\n"
                 "case('parse_price(\"990 ₸\")', 990)\n"
                 "case('parse_price(\"12\\xa0900 ₸\")', 12900, \"Неразрывный пробел тоже нужно убрать: оставьте только цифры\")\n"
                 "case('parse_price(\"1 250 000 ₸\")', 1250000)",
    },
    "dig": {
        "level": "medium",
        "title": {"ru": "Значение по пути"},
        "text": {"ru": "В ответах API словари вложены друг в друга. Напишите <code>dig(data, path)</code>: путь <code>\"user.address.city\"</code> означает <code>data[\"user\"][\"address\"][\"city\"]</code>. Если какого-то ключа нет, верните <code>None</code> вместо ошибки."},
        "starter": "def dig(data, path):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Разбейте путь на ключи: <code>path.split(\".\")</code>, и идите по ним циклом, спускаясь на уровень ниже.",
            "Перед каждым шагом проверьте, что текущее значение — словарь (<code>isinstance(value, dict)</code>) и ключ в нём есть.",
            "Если проверка не прошла, сразу верните <code>None</code>.",
        ]},
        "solution": "def dig(data, path):\n    value = data\n    for key in path.split(\".\"):\n        if not isinstance(value, dict) or key not in value:\n            return None\n        value = value[key]\n    return value",
        "tests": "DATA = {\"user\": {\"name\": \"Aruzhan\", \"address\": {\"city\": \"Almaty\"}}}\n"
                 "case('dig(DATA, \"user.address.city\")', \"Almaty\")\n"
                 "case('dig(DATA, \"user.name\")', \"Aruzhan\")\n"
                 "case('dig(DATA, \"user.phone\")', None, \"Ключа нет — верните None, а не ошибку\")\n"
                 "case('dig(DATA, \"user.name.first\")', None, \"Внутрь строки идти нельзя: проверьте, что значение — словарь\")\n"
                 "case('dig(DATA, \"user\")', {\"name\": \"Aruzhan\", \"address\": {\"city\": \"Almaty\"}})",
    },
    "collect": {
        "level": "medium",
        "title": {"ru": "Все страницы API"},
        "text": {"ru": "API отдаёт список частями: в ответе есть <code>results</code> и адрес следующей части <code>next</code> (на последней — <code>None</code>). Ответы уже лежат в словаре <code>pages</code>: адрес → ответ. Напишите <code>collect(pages, url)</code>: начните с адреса <code>url</code>, пройдите по <code>next</code> до конца и верните все <code>results</code> одним списком."},
        "starter": "def collect(pages, url):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Цикл <code>while url:</code> идёт, пока адрес не стал <code>None</code>.",
            "Внутри цикла: <code>page = pages[url]</code>, добавьте <code>page[\"results\"]</code> в общий список через <code>extend</code>, потом <code>url = page[\"next\"]</code>.",
        ]},
        "solution": "def collect(pages, url):\n    items = []\n    while url:\n        page = pages[url]\n        items.extend(page[\"results\"])\n        url = page[\"next\"]\n    return items",
        "tests": "PAGES = {\n"
                 "    \"/items?page=1\": {\"results\": [1, 2], \"next\": \"/items?page=2\"},\n"
                 "    \"/items?page=2\": {\"results\": [3], \"next\": \"/items?page=3\"},\n"
                 "    \"/items?page=3\": {\"results\": [], \"next\": None},\n"
                 "}\n"
                 "case('collect(PAGES, \"/items?page=1\")', [1, 2, 3])\n"
                 "case('collect(PAGES, \"/items?page=2\")', [3], \"Начинайте с переданного адреса\")\n"
                 "case('collect(PAGES, \"/items?page=3\")', [], \"Пустая последняя страница — пустой список\")",
    },
    "abs_links": {
        "level": "medium",
        "title": {"ru": "Полные адреса ссылок"},
        "text": {"ru": "На странице ссылки записаны коротко: <code>books-2.html</code>, <code>/about</code>. Напишите <code>absolute_links(page_url, hrefs)</code>: верните список полных адресов относительно страницы <code>page_url</code>. Якоря (начинаются с <code>#</code>), ссылки на почту (<code>mailto:</code>) и пустые ссылки пропустите."},
        "starter": "from urllib.parse import urljoin\n\ndef absolute_links(page_url, hrefs):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>urljoin(page_url, href)</code> достраивает короткую ссылку до полного адреса, а полный адрес оставляет как есть.",
            "Пропустить ненужное помогает <code>if not href or href.startswith((\"#\", \"mailto:\")): continue</code>.",
        ]},
        "solution": "from urllib.parse import urljoin\n\ndef absolute_links(page_url, hrefs):\n    links = []\n    for href in hrefs:\n        if not href or href.startswith((\"#\", \"mailto:\")):\n            continue\n        links.append(urljoin(page_url, href))\n    return links",
        "tests": "BASE = \"https://example.com/shop/books.html\"\n"
                 "case('absolute_links(BASE, [\"books-2.html\"])', [\"https://example.com/shop/books-2.html\"])\n"
                 "case('absolute_links(BASE, [\"/about\", \"https://python.org/\"])', [\"https://example.com/about\", \"https://python.org/\"], \"Адрес от корня сайта и полный адрес urljoin тоже понимает\")\n"
                 "case('absolute_links(BASE, [\"../index.html\"])', [\"https://example.com/index.html\"])\n"
                 "case('absolute_links(BASE, [\"#top\", \"mailto:hi@example.com\", \"\"])', [], \"Якоря, почту и пустые ссылки нужно пропустить\")",
    },
    "to_csv": {
        "level": "medium",
        "title": {"ru": "Таблица CSV строкой"},
        "text": {"ru": "Напишите <code>to_csv(rows)</code>: список словарей с одинаковыми ключами превратите в текст CSV. Первая строка — названия столбцов в порядке ключей первого словаря, каждая строка заканчивается <code>\\n</code>. Для пустого списка верните пустую строку."},
        "starter": "import csv\nimport io\n\ndef to_csv(rows):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>io.StringIO()</code> — «файл» в памяти: <code>csv.DictWriter</code> пишет в него, а <code>getvalue()</code> возвращает текст.",
            "Столбцы — <code>fieldnames=list(rows[0])</code>, а конец строки задаёт <code>lineterminator=\"\\n\"</code>.",
            "Запятую внутри значения модуль <code>csv</code> сам возьмёт в кавычки — склеивать строки вручную не нужно.",
        ]},
        "solution": "import csv\nimport io\n\ndef to_csv(rows):\n    if not rows:\n        return \"\"\n    out = io.StringIO()\n    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator=\"\\n\")\n    writer.writeheader()\n    writer.writerows(rows)\n    return out.getvalue()",
        "tests": "case('to_csv([{\"title\": \"Flask\", \"price\": 3900}])', \"title,price\\nFlask,3900\\n\")\n"
                 "case('to_csv([{\"a\": 1, \"b\": 2}, {\"a\": 3, \"b\": 4}])', \"a,b\\n1,2\\n3,4\\n\")\n"
                 "case('to_csv([{\"title\": \"Hello, world\", \"price\": 1}])', 'title,price\\n\"Hello, world\",1\\n', \"Запятую внутри значения нужно взять в кавычки — это делает модуль csv\")\n"
                 "case('to_csv([])', \"\", \"Для пустого списка — пустая строка\")",
    },
    "robots": {
        "level": "medium",
        "title": {"ru": "Можно ли скачивать"},
        "text": {"ru": "Напишите <code>allowed(robots_text, url)</code>: по тексту файла <code>robots.txt</code> ответьте, можно ли любой программе (<code>User-agent: *</code>) скачивать адрес <code>url</code>. Пригодится <code>RobotFileParser</code> из стандартной библиотеки."},
        "starter": "from urllib.robotparser import RobotFileParser\n\ndef allowed(robots_text, url):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Создайте <code>rules = RobotFileParser()</code> и передайте ему строки файла: <code>rules.parse(robots_text.splitlines())</code>.",
            "<code>rules.can_fetch(\"*\", url)</code> вернёт <code>True</code> или <code>False</code>.",
        ]},
        "solution": "from urllib.robotparser import RobotFileParser\n\ndef allowed(robots_text, url):\n    rules = RobotFileParser()\n    rules.parse(robots_text.splitlines())\n    return rules.can_fetch(\"*\", url)",
        "tests": "ROBOTS = \"User-agent: *\\nDisallow: /admin/\\nDisallow: /tmp/\"\n"
                 "case('allowed(ROBOTS, \"https://example.com/books.html\")', True)\n"
                 "case('allowed(ROBOTS, \"https://example.com/admin/users\")', False, \"Всё, что начинается с /admin/, закрыто\")\n"
                 "case('allowed(ROBOTS, \"https://example.com/tmp/report.csv\")', False)\n"
                 "case('allowed(\"\", \"https://example.com/admin/\")', True, \"Пустой robots.txt ничего не запрещает\")",
    },
    "find_links": {
        "level": "hard",
        "title": {"ru": "Ссылки из HTML"},
        "text": {"ru": "Без Beautiful Soup тоже можно: в стандартной библиотеке есть <code>HTMLParser</code>. Напишите <code>find_links(html)</code>: верните значения <code>href</code> всех тегов <code>&lt;a&gt;</code> по порядку. Теги <code>&lt;a&gt;</code> без <code>href</code> пропустите."},
        "starter": "from html.parser import HTMLParser\n\ndef find_links(html):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Создайте свой класс от <code>HTMLParser</code> и переопределите метод <code>handle_starttag(self, tag, attrs)</code>: его вызывают для каждого открывающего тега.",
            "<code>attrs</code> — список пар <code>(имя, значение)</code>, словарь из него делает <code>dict(attrs)</code>. Имена тегов и атрибутов уже в нижнем регистре.",
            "Ссылки копите в списке внутри объекта: <code>self.links = []</code> в <code>__init__</code> (не забудьте <code>super().__init__()</code>), потом <code>parser.feed(html)</code>.",
        ]},
        "solution": "from html.parser import HTMLParser\n\n\nclass LinkParser(HTMLParser):\n    def __init__(self):\n        super().__init__()\n        self.links = []\n\n    def handle_starttag(self, tag, attrs):\n        if tag == \"a\":\n            href = dict(attrs).get(\"href\")\n            if href:\n                self.links.append(href)\n\n\ndef find_links(html):\n    parser = LinkParser()\n    parser.feed(html)\n    return parser.links",
        "tests": "case('find_links(\\'<p><a href=\"/a\">A</a> <a name=\"b\">B</a> <A HREF=\"/c\">C</A></p>\\')', [\"/a\", \"/c\"], \"Тег без href пропустите; большие буквы в тегах HTMLParser приводит к маленьким\")\n"
                 "case('find_links(\"<p>No links</p>\")', [])\n"
                 "case('find_links(\\'<a href=\"x.html\"><img src=\"i.png\"></a>\\')', [\"x.html\"], \"Нужны только href тегов a, не src картинок\")",
    },
    "counter": {
        "level": "easy",
        "title": {"ru": "Счётчик посещений"},
        "text": {"ru": "Напишите класс <code>Counter</code>. У нового объекта атрибут <code>count</code> равен 0. Метод <code>hit()</code> увеличивает счётчик на 1 и возвращает новое значение, метод <code>reset()</code> обнуляет счётчик."},
        "starter": "class Counter:\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Начальное значение задаётся в <code>__init__(self)</code>: <code>self.count = 0</code>.",
            "В методе меняйте атрибут через <code>self</code>: <code>self.count += 1</code>, потом <code>return self.count</code>.",
        ]},
        "solution": "class Counter:\n    def __init__(self):\n        self.count = 0\n\n    def hit(self):\n        self.count += 1\n        return self.count\n\n    def reset(self):\n        self.count = 0",
        "tests": "case('(c := Counter()).count', 0, \"В __init__ задайте self.count = 0\")\n"
                 "case('c.hit()', 1)\n"
                 "case('c.hit()', 2, \"hit() увеличивает счётчик и возвращает новое значение\")\n"
                 "case('(c.reset(), c.count)[1]', 0, \"reset() обнуляет счётчик\")\n"
                 "case('Counter().count', 0, \"У каждого объекта свой счётчик\")",
    },
    "task_str": {
        "level": "easy",
        "title": {"ru": "Задача в списке"},
        "text": {"ru": "Напишите класс <code>Task</code>: объект создаётся с названием, <code>done</code> сначала равно <code>False</code>. Метод <code>finish()</code> отмечает задачу выполненной. <code>str(задача)</code> возвращает <code>[ ] Название</code> или <code>[x] Название</code>."},
        "starter": "class Task:\n    # ваш код\n    pass",
        "hints": {"ru": [
            "В <code>__init__(self, title)</code> сохраните <code>self.title</code> и <code>self.done = False</code>.",
            "Что вернёт <code>str(объект)</code>, решает метод <code>__str__(self)</code>.",
            "Отметку выберите условием: <code>mark = \"x\" if self.done else \" \"</code>.",
        ]},
        "solution": "class Task:\n    def __init__(self, title):\n        self.title = title\n        self.done = False\n\n    def finish(self):\n        self.done = True\n\n    def __str__(self):\n        mark = \"x\" if self.done else \" \"\n        return f\"[{mark}] {self.title}\"",
        "tests": "case('str(Task(\"Flask\"))', \"[ ] Flask\", \"Метод __str__ возвращает строку вида [ ] Название\")\n"
                 "case('Task(\"SQL\").done', False)\n"
                 "case('(t := Task(\"Git\"), t.finish(), str(t))[2]', \"[x] Git\", \"finish() ставит done = True\")",
    },
    "cart": {
        "level": "medium",
        "title": {"ru": "Корзина"},
        "text": {"ru": "Напишите класс <code>Cart</code>. Метод <code>add(name, price, qty=1)</code> кладёт товар в корзину; если такой товар уже есть, количество складывается. <code>total()</code> возвращает стоимость всей корзины, <code>count()</code> — сколько всего штук в ней."},
        "starter": "class Cart:\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Храните товары в словаре: <code>self.items = {}</code>, ключ — название, значение — <code>[цена, количество]</code>.",
            "Если товар уже есть, увеличьте его количество, иначе добавьте новую запись.",
            "<code>total()</code> — сумма <code>цена * количество</code> по всем товарам, <code>count()</code> — сумма количеств.",
        ]},
        "solution": "class Cart:\n    def __init__(self):\n        self.items = {}\n\n    def add(self, name, price, qty=1):\n        if name in self.items:\n            self.items[name][1] += qty\n        else:\n            self.items[name] = [price, qty]\n\n    def total(self):\n        return sum(price * qty for price, qty in self.items.values())\n\n    def count(self):\n        return sum(qty for price, qty in self.items.values())",
        "tests": "case('(cart := Cart()).total()', 0, \"Пустая корзина стоит 0\")\n"
                 "case('(cart.add(\"Хлеб\", 200), cart.total())[1]', 200)\n"
                 "case('(cart.add(\"Молоко\", 450, 2), cart.total())[1]', 1100, \"Цена умножается на количество\")\n"
                 "case('(cart.add(\"Хлеб\", 200), cart.count())[1]', 4, \"Тот же товар второй раз увеличивает количество\")\n"
                 "case('cart.total()', 1300)",
    },
    "account": {
        "level": "medium",
        "title": {"ru": "Счёт без минуса"},
        "text": {"ru": "Напишите класс <code>Account</code> с атрибутом <code>balance</code> (сначала 0). <code>deposit(amount)</code> пополняет счёт, <code>withdraw(amount)</code> снимает деньги; оба метода возвращают новый баланс. Если сумма не больше нуля или снять нужно больше, чем есть, бросьте <code>ValueError</code>, а баланс не меняйте."},
        "starter": "class Account:\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Ошибку бросает <code>raise ValueError(\"текст\")</code>. Проверку делайте до изменения баланса.",
            "В <code>withdraw</code> две проверки: <code>amount &lt;= 0</code> и <code>amount &gt; self.balance</code>.",
        ]},
        "solution": "class Account:\n    def __init__(self):\n        self.balance = 0\n\n    def deposit(self, amount):\n        if amount <= 0:\n            raise ValueError(\"amount\")\n        self.balance += amount\n        return self.balance\n\n    def withdraw(self, amount):\n        if amount <= 0 or amount > self.balance:\n            raise ValueError(\"amount\")\n        self.balance -= amount\n        return self.balance",
        "tests": "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "case('(a := Account()).balance', 0)\n"
                 "case('a.deposit(1000)', 1000, \"deposit возвращает новый баланс\")\n"
                 "case('a.withdraw(300)', 700)\n"
                 "case('raises(lambda: a.withdraw(5000))', \"ValueError\", \"Снять больше, чем есть, нельзя: raise ValueError(...)\")\n"
                 "case('raises(lambda: a.deposit(0))', \"ValueError\", \"Сумма должна быть больше нуля\")\n"
                 "case('a.balance', 700, \"После ошибки баланс не меняется\")",
    },
    "shapes": {
        "level": "medium",
        "title": {"ru": "Фигуры и наследование"},
        "text": {"ru": "Класс <code>Shape</code> уже готов. Допишите <code>Rect(width, height)</code> — наследника <code>Shape</code> с названием <code>прямоугольник</code> и площадью <code>width * height</code>, и <code>Square(side)</code> — наследника <code>Rect</code> с названием <code>квадрат</code>. Метод <code>describe()</code> переписывать не нужно."},
        "starter": "class Shape:\n    name = \"фигура\"\n\n    def area(self):\n        return 0\n\n    def describe(self):\n        return f\"{self.name}, площадь {self.area()}\"\n\n\n# ваш код: классы Rect и Square",
        "hints": {"ru": [
            "Наследника объявляют так: <code>class Rect(Shape):</code>. Название — атрибут класса: <code>name = \"прямоугольник\"</code>.",
            "Свой <code>area(self)</code> в <code>Rect</code> заменит метод из <code>Shape</code>.",
            "Квадрат — прямоугольник с равными сторонами: в <code>Square.__init__</code> вызовите <code>super().__init__(side, side)</code>.",
        ]},
        "solution": "class Shape:\n    name = \"фигура\"\n\n    def area(self):\n        return 0\n\n    def describe(self):\n        return f\"{self.name}, площадь {self.area()}\"\n\n\nclass Rect(Shape):\n    name = \"прямоугольник\"\n\n    def __init__(self, width, height):\n        self.width = width\n        self.height = height\n\n    def area(self):\n        return self.width * self.height\n\n\nclass Square(Rect):\n    name = \"квадрат\"\n\n    def __init__(self, side):\n        super().__init__(side, side)",
        "tests": "case('Rect(2, 3).area()', 6)\n"
                 "case('Rect(2, 3).describe()', \"прямоугольник, площадь 6\", \"describe() возьмёт name и area() из вашего класса\")\n"
                 "case('Square(4).area()', 16, \"Square(4) — прямоугольник 4 на 4\")\n"
                 "case('isinstance(Square(1), Rect)', True, \"Square наследует Rect: class Square(Rect)\")\n"
                 "case('Square(3).describe()', \"квадрат, площадь 9\")",
    },
    "book": {
        "level": "medium",
        "title": {"ru": "Карточка книги"},
        "text": {"ru": "Сделайте <code>Book</code> датаклассом с полями <code>title</code>, <code>price</code> и <code>tags</code> (по умолчанию пустой список, у каждой книги свой). Добавьте метод <code>discounted(percent)</code>: цена со скидкой, целое число."},
        "starter": "from dataclasses import dataclass, field\n\n# ваш код: класс Book",
        "hints": {"ru": [
            "Над классом поставьте <code>@dataclass</code> и перечислите поля с типами: <code>title: str</code>, <code>price: int</code>.",
            "Список по умолчанию задают так: <code>tags: list = field(default_factory=list)</code> — иначе он будет общий у всех книг.",
            "Скидка: <code>self.price * (100 - percent) // 100</code>.",
        ]},
        "solution": "from dataclasses import dataclass, field\n\n\n@dataclass\nclass Book:\n    title: str\n    price: int\n    tags: list = field(default_factory=list)\n\n    def discounted(self, percent):\n        return self.price * (100 - percent) // 100",
        "tests": "case('Book(\"Python\", 4500) == Book(\"Python\", 4500)', True, \"Датакласс сам сравнивает объекты по полям\")\n"
                 "case('repr(Book(\"Git\", 2100))', \"Book(title='Git', price=2100, tags=[])\")\n"
                 "case('(b := Book(\"SQL\", 2800), b.tags.append(\"db\"), Book(\"Flask\", 3900).tags)[2]', [], \"У каждой книги свой список: field(default_factory=list)\")\n"
                 "case('Book(\"Python\", 4500).discounted(10)', 4050)",
    },
    "temperature": {
        "level": "medium",
        "title": {"ru": "Свойство с проверкой"},
        "text": {"ru": "Напишите класс <code>Temperature(celsius)</code>. Свойство <code>celsius</code> можно читать и менять, но значение ниже <code>-273.15</code> вызывает <code>ValueError</code>. Свойство <code>fahrenheit</code> только читается: <code>celsius * 9 / 5 + 32</code>."},
        "starter": "class Temperature:\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Значение храните в «внутреннем» атрибуте <code>self._celsius</code>, а читайте через <code>@property def celsius(self)</code>.",
            "Изменение перехватывает <code>@celsius.setter</code>: в нём проверка и <code>raise ValueError</code>. В <code>__init__</code> пишите <code>self.celsius = celsius</code> — тогда проверка сработает и при создании.",
            "<code>fahrenheit</code> — второй <code>@property</code> без setter.",
        ]},
        "solution": "class Temperature:\n    def __init__(self, celsius):\n        self.celsius = celsius\n\n    @property\n    def celsius(self):\n        return self._celsius\n\n    @celsius.setter\n    def celsius(self, value):\n        if value < -273.15:\n            raise ValueError(\"below absolute zero\")\n        self._celsius = value\n\n    @property\n    def fahrenheit(self):\n        return self.celsius * 9 / 5 + 32",
        "tests": "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "case('Temperature(100).fahrenheit', 212.0)\n"
                 "case('(t := Temperature(0)).celsius', 0)\n"
                 "case('(setattr(t, \"celsius\", 25), t.fahrenheit)[1]', 77.0, \"После изменения celsius fahrenheit считается заново\")\n"
                 "case('raises(lambda: Temperature(-300))', \"ValueError\", \"Проверка нужна и при создании объекта\")\n"
                 "case('raises(lambda: setattr(t, \"celsius\", -500))', \"ValueError\", \"Проверку делает setter свойства\")\n"
                 "case('t.celsius', 25, \"После ошибки значение не меняется\")",
    },
    "count_calls": {
        "level": "hard",
        "title": {"ru": "Сколько раз вызвали"},
        "text": {"ru": "Напишите декоратор <code>count_calls</code>. Обёрнутая функция работает как раньше, но у неё есть атрибут <code>calls</code> — сколько раз её вызвали. Имя функции (<code>__name__</code>) должно сохраниться."},
        "starter": "import functools\n\ndef count_calls(func):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Внутри декоратора объявите <code>wrapper(*args, **kwargs)</code>: она увеличивает счётчик и возвращает <code>func(*args, **kwargs)</code>.",
            "Атрибут можно повесить прямо на функцию: <code>wrapper.calls = 0</code> до <code>return wrapper</code>, а внутри — <code>wrapper.calls += 1</code>.",
            "Имя сохраняет <code>@functools.wraps(func)</code> над <code>def wrapper</code>.",
        ]},
        "solution": "import functools\n\ndef count_calls(func):\n    @functools.wraps(func)\n    def wrapper(*args, **kwargs):\n        wrapper.calls += 1\n        return func(*args, **kwargs)\n\n    wrapper.calls = 0\n    return wrapper",
        "tests": "@count_calls\n"
                 "def shout(word):\n"
                 "    return word.upper()\n"
                 "\n"
                 "case('shout.calls', 0, \"Счётчик начинается с нуля: wrapper.calls = 0\")\n"
                 "case('shout(\"hi\")', \"HI\", \"Обёртка должна вернуть результат функции\")\n"
                 "case('(shout(\"ok\"), shout.calls)[1]', 2)\n"
                 "case('shout.__name__', \"shout\", \"Имя функции сохраняет @functools.wraps(func)\")",
    },
    "retry_deco": {
        "level": "hard",
        "title": {"ru": "Повтор при сбое сети"},
        "text": {"ru": "Напишите декоратор с параметром <code>retry(times)</code>. Если функция бросила <code>ConnectionError</code>, её нужно вызвать снова, всего не больше <code>times</code> раз. Если все попытки неудачны, пробросьте последнюю ошибку. Другие ошибки не повторяйте."},
        "starter": "import functools\n\ndef retry(times):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Декоратор с параметром — три вложенные функции: <code>retry(times)</code> возвращает <code>decorator(func)</code>, а тот — <code>wrapper(*args, **kwargs)</code>.",
            "В <code>wrapper</code> цикл <code>for attempt in range(times):</code>, внутри <code>try: return func(*args, **kwargs)</code> и <code>except ConnectionError</code>.",
            "На последней попытке ошибку не глотайте: <code>if attempt == times - 1: raise</code>.",
        ]},
        "solution": "import functools\n\ndef retry(times):\n    def decorator(func):\n        @functools.wraps(func)\n        def wrapper(*args, **kwargs):\n            for attempt in range(times):\n                try:\n                    return func(*args, **kwargs)\n                except ConnectionError:\n                    if attempt == times - 1:\n                        raise\n        return wrapper\n    return decorator",
        "tests": "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "attempts = []\n"
                 "\n"
                 "@retry(3)\n"
                 "def flaky():\n"
                 "    attempts.append(1)\n"
                 "    if len(attempts) < 3:\n"
                 "        raise ConnectionError(\"offline\")\n"
                 "    return \"ok\"\n"
                 "\n"
                 "calls = []\n"
                 "\n"
                 "@retry(5)\n"
                 "def bad():\n"
                 "    calls.append(1)\n"
                 "    raise ValueError(\"bad data\")\n"
                 "\n"
                 "@retry(2)\n"
                 "def down():\n"
                 "    raise ConnectionError(\"offline\")\n"
                 "\n"
                 "case('flaky()', \"ok\", \"Функция упала два раза, третья попытка удачна\")\n"
                 "case('len(attempts)', 3)\n"
                 "case('raises(down)', \"ConnectionError\", \"Когда попытки кончились, пробросьте ошибку дальше: raise\")\n"
                 "case('(raises(bad), len(calls))', (\"ValueError\", 1), \"Другие ошибки повторять не нужно — ловите только ConnectionError\")",
    },
    "top": {
        "level": "easy",
        "title": {"ru": "Лучшие результаты"},
        "text": {"ru": "В словаре <code>scores</code> — имя и очки участника. Напишите <code>top(scores, n)</code>: верните имена <code>n</code> лучших по убыванию очков. При равных очках имена идут по алфавиту."},
        "starter": "def top(scores, n):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>sorted(scores)</code> перебирает ключи словаря, то есть имена.",
            "Порядок задаёт <code>key</code>: <code>key=lambda name: (-scores[name], name)</code> — сначала очки по убыванию, потом имя.",
            "Первые <code>n</code> элементов списка — срез <code>[:n]</code>.",
        ]},
        "solution": "def top(scores, n):\n    return sorted(scores, key=lambda name: (-scores[name], name))[:n]",
        "tests": "S = {\"Ali\": 90, \"Dana\": 95, \"Erlan\": 90, \"Mira\": 70}\n"
                 "case('top(S, 2)', [\"Dana\", \"Ali\"], \"При равных очках — по алфавиту\")\n"
                 "case('top(S, 3)', [\"Dana\", \"Ali\", \"Erlan\"])\n"
                 "case('top(S, 10)', [\"Dana\", \"Ali\", \"Erlan\", \"Mira\"], \"Если n больше числа участников, верните всех\")\n"
                 "case('top({}, 3)', [])",
    },
    "chunks": {
        "level": "easy",
        "title": {"ru": "Порции по n"},
        "text": {"ru": "Записи удобно отправлять в базу порциями. Напишите <code>chunks(items, size)</code>: разбейте список на части по <code>size</code> элементов, последняя часть может быть короче."},
        "starter": "def chunks(items, size):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>range(0, len(items), size)</code> даёт начала частей: 0, size, 2·size…",
            "Часть — срез <code>items[i:i + size]</code>. Срез за границей списка ошибки не даёт, просто будет короче.",
        ]},
        "solution": "def chunks(items, size):\n    return [items[i:i + size] for i in range(0, len(items), size)]",
        "tests": "case('chunks([1, 2, 3, 4, 5], 2)', [[1, 2], [3, 4], [5]])\n"
                 "case('chunks([1, 2, 3], 3)', [[1, 2, 3]])\n"
                 "case('chunks([1, 2, 3], 5)', [[1, 2, 3]], \"Если элементов меньше size — одна часть\")\n"
                 "case('chunks([], 4)', [], \"Для пустого списка частей нет\")",
    },
    "merge": {
        "level": "easy",
        "title": {"ru": "Настройки по умолчанию"},
        "text": {"ru": "Напишите <code>merge(defaults, user)</code>: верните новый словарь, где значения из <code>defaults</code> заменены значениями из <code>user</code>. Значение <code>None</code> в <code>user</code> означает «не задано» — его пропустите. Исходный <code>defaults</code> не меняйте."},
        "starter": "def merge(defaults, user):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Копия словаря: <code>result = dict(defaults)</code>. Её можно менять, исходный останется прежним.",
            "Пройдите по <code>user.items()</code> и записывайте в копию только значения, которые <code>is not None</code>.",
        ]},
        "solution": "def merge(defaults, user):\n    result = dict(defaults)\n    for key, value in user.items():\n        if value is not None:\n            result[key] = value\n    return result",
        "tests": "D = {\"theme\": \"light\", \"lang\": \"ru\", \"size\": 14}\n"
                 "case('merge(D, {\"theme\": \"dark\"})', {\"theme\": \"dark\", \"lang\": \"ru\", \"size\": 14})\n"
                 "case('merge(D, {\"size\": None})', {\"theme\": \"light\", \"lang\": \"ru\", \"size\": 14}, \"None значит «не задано»: такое значение пропустите\")\n"
                 "case('merge(D, {\"zoom\": 2})', {\"theme\": \"light\", \"lang\": \"ru\", \"size\": 14, \"zoom\": 2}, \"Новые ключи тоже попадают в результат\")\n"
                 "case('(merge(D, {\"lang\": \"kk\"}), D[\"lang\"])[1]', \"ru\", \"Исходный словарь менять нельзя: сделайте копию dict(defaults)\")",
    },
    "read_config": {
        "level": "medium",
        "title": {"ru": "Файл настроек"},
        "text": {"ru": "Настройки записаны строками <code>ключ = значение</code>. Напишите <code>read_config(text)</code>: верните словарь. Пустые строки и строки, которые начинаются с <code>#</code>, пропустите; пробелы вокруг ключа и значения уберите. В значении может быть знак <code>=</code>."},
        "starter": "def read_config(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>text.splitlines()</code> делит текст на строки. Каждую сначала очистите: <code>line.strip()</code>.",
            "Пропуск: <code>if not line or line.startswith(\"#\"): continue</code>.",
            "<code>line.split(\"=\", 1)</code> делит только по первому <code>=</code>, а <code>strip()</code> убирает пробелы у каждой части.",
        ]},
        "solution": "def read_config(text):\n    config = {}\n    for line in text.splitlines():\n        line = line.strip()\n        if not line or line.startswith(\"#\"):\n            continue\n        key, value = line.split(\"=\", 1)\n        config[key.strip()] = value.strip()\n    return config",
        "tests": "CONF = \"# настройки\\nname = PyWeb\\n\\nport = 8000\\nurl = https://example.com/?a=1\\n\"\n"
                 "case('read_config(CONF)', {\"name\": \"PyWeb\", \"port\": \"8000\", \"url\": \"https://example.com/?a=1\"}, \"Делите строку только по первому =: split(\\\"=\\\", 1)\")\n"
                 "case('read_config(\"  debug   =   on  \")', {\"debug\": \"on\"}, \"Уберите пробелы вокруг ключа и значения: strip()\")\n"
                 "case('read_config(\"# debug = on\")', {}, \"Строки с # — комментарии, их пропускают\")\n"
                 "case('read_config(\"\")', {})",
    },
    "group_titles": {
        "level": "medium",
        "title": {"ru": "Группы по ключу"},
        "text": {"ru": "Напишите <code>group_titles(items, key)</code>: из списка словарей с полем <code>title</code> соберите словарь «значение поля <code>key</code> → список названий». Названия в списках идут в исходном порядке."},
        "starter": "def group_titles(items, key):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Начните с пустого словаря <code>groups = {}</code> и пройдите по <code>items</code>.",
            "<code>groups.setdefault(item[key], [])</code> вернёт список группы, а если её ещё нет — создаст пустой. К нему добавьте <code>item[\"title\"]</code>.",
        ]},
        "solution": "def group_titles(items, key):\n    groups = {}\n    for item in items:\n        groups.setdefault(item[key], []).append(item[\"title\"])\n    return groups",
        "tests": "BOOKS = [\n"
                 "    {\"title\": \"Flask\", \"lang\": \"python\"},\n"
                 "    {\"title\": \"React\", \"lang\": \"js\"},\n"
                 "    {\"title\": \"Django\", \"lang\": \"python\"},\n"
                 "]\n"
                 "case('group_titles(BOOKS, \"lang\")', {\"python\": [\"Flask\", \"Django\"], \"js\": [\"React\"]})\n"
                 "case('list(group_titles(BOOKS, \"lang\"))', [\"python\", \"js\"], \"Группы идут в порядке первого появления\")\n"
                 "case('group_titles(BOOKS, \"title\")', {\"Flask\": [\"Flask\"], \"React\": [\"React\"], \"Django\": [\"Django\"]}, \"Поле для группировки передаётся аргументом key\")\n"
                 "case('group_titles([], \"lang\")', {})",
    },
    "status_counts": {
        "level": "medium",
        "title": {"ru": "Статистика по логу"},
        "text": {"ru": "Сервер пишет в лог строки вида <code>GET /tasks 200</code>: метод, адрес и код ответа. Напишите <code>status_counts(log)</code>: верните словарь «код (число) → сколько раз встретился». Пустые строки пропустите."},
        "starter": "def status_counts(log):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Код — последнее слово строки: <code>line.split()[-1]</code>. Превратите его в число через <code>int</code>.",
            "Счётчик в словаре: <code>counts[code] = counts.get(code, 0) + 1</code>.",
        ]},
        "solution": "def status_counts(log):\n    counts = {}\n    for line in log.splitlines():\n        if not line.strip():\n            continue\n        code = int(line.split()[-1])\n        counts[code] = counts.get(code, 0) + 1\n    return counts",
        "tests": "LOG = \"GET / 200\\nGET /tasks 200\\nPOST /tasks 201\\nGET /nope 404\\n\\nGET /tasks 200\"\n"
                 "case('status_counts(LOG)', {200: 3, 201: 1, 404: 1}, \"Ключи — числа: int(...)\")\n"
                 "case('status_counts(\"DELETE /tasks/1 204\")', {204: 1})\n"
                 "case('status_counts(\"\")', {}, \"Для пустого лога — пустой словарь\")",
    },
    "days_until": {
        "level": "medium",
        "title": {"ru": "Сколько дней до срока"},
        "text": {"ru": "Даты пришли строками <code>ГГГГ-ММ-ДД</code>. Напишите <code>days_until(today, deadline)</code>: сколько дней осталось до срока. Если срок прошёл, число отрицательное."},
        "starter": "from datetime import date\n\ndef days_until(today, deadline):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>date.fromisoformat(\"2026-12-04\")</code> превращает строку в дату.",
            "Разность двух дат — промежуток времени, число дней в нём — атрибут <code>.days</code>.",
        ]},
        "solution": "from datetime import date\n\ndef days_until(today, deadline):\n    return (date.fromisoformat(deadline) - date.fromisoformat(today)).days",
        "tests": "case('days_until(\"2026-12-04\", \"2026-12-31\")', 27)\n"
                 "case('days_until(\"2026-12-31\", \"2027-01-01\")', 1, \"Переход через год date считает сам\")\n"
                 "case('days_until(\"2026-12-04\", \"2026-12-01\")', -3, \"Если срок прошёл, число отрицательное\")\n"
                 "case('days_until(\"2028-02-28\", \"2028-03-01\")', 2, \"2028 — високосный год, в феврале 29 дней\")",
    },
    "top_words": {
        "level": "medium",
        "title": {"ru": "Частые слова"},
        "text": {"ru": "Напишите <code>top_words(text, n)</code>: верните <code>n</code> самых частых слов в виде пар <code>(слово, сколько раз)</code>. Регистр не важен, знаки препинания и цифры словом не считаются. Слова с одинаковой частотой идут в порядке появления."},
        "starter": "import re\nfrom collections import Counter\n\ndef top_words(text, n):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Слова из одних букв достаёт <code>re.findall(r\"[^\\W\\d_]+\", text.lower())</code>.",
            "<code>Counter(words)</code> считает повторы, а <code>.most_common(n)</code> возвращает <code>n</code> самых частых пар — при равенстве в порядке появления.",
        ]},
        "solution": "import re\nfrom collections import Counter\n\ndef top_words(text, n):\n    words = re.findall(r\"[^\\W\\d_]+\", text.lower())\n    return Counter(words).most_common(n)",
        "tests": "TEXT = \"Python, python! Flask and Python. Flask? Django 2026\"\n"
                 "case('top_words(TEXT, 2)', [(\"python\", 3), (\"flask\", 2)], \"Регистр не важен, знаки препинания — не часть слова\")\n"
                 "case('top_words(TEXT, 3)', [(\"python\", 3), (\"flask\", 2), (\"and\", 1)], \"При равной частоте — в порядке появления\")\n"
                 "case('top_words(\"Ёлка ёлка\", 1)', [(\"ёлка\", 2)], \"Русские буквы тоже буквы\")\n"
                 "case('top_words(\"\", 3)', [])",
    },
    "flatten": {
        "level": "hard",
        "title": {"ru": "Вложенные списки"},
        "text": {"ru": "Напишите <code>flatten(items)</code>: список, в котором могут быть списки любой глубины, превратите в плоский список значений в том же порядке."},
        "starter": "def flatten(items):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Пройдите по элементам: если элемент — список (<code>isinstance(item, list)</code>), его нужно разобрать, иначе добавить как есть.",
            "Список внутри списка разбирает та же функция: <code>result.extend(flatten(item))</code>. Функция, которая вызывает сама себя, называется рекурсивной.",
        ]},
        "solution": "def flatten(items):\n    result = []\n    for item in items:\n        if isinstance(item, list):\n            result.extend(flatten(item))\n        else:\n            result.append(item)\n    return result",
        "tests": "case('flatten([1, [2, 3], [4, [5, [6]]]])', [1, 2, 3, 4, 5, 6])\n"
                 "case('flatten([])', [])\n"
                 "case('flatten([[], [[]], 7])', [7], \"Пустые списки ничего не добавляют\")\n"
                 "case('flatten([\"ab\", [\"cd\"]])', [\"ab\", \"cd\"], \"Строки не разбирайте на буквы: проверяйте isinstance(item, list)\")",
    },
    "numbers": {
        "level": "easy",
        "title": {"ru": "Все числа из текста"},
        "text": {"ru": "Напишите <code>numbers(text)</code>: найдите в тексте все целые числа и верните их списком <code>int</code> в том порядке, в каком они встречаются."},
        "starter": "import re\n\ndef numbers(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>\\d</code> — любая цифра, <code>+</code> — «один раз или больше». Шаблон <code>\\d+</code> ловит число целиком.",
            "<code>re.findall(r\"\\d+\", text)</code> возвращает список найденных строк. Каждую превратите в число: <code>int(...)</code>.",
        ]},
        "solution": "import re\n\ndef numbers(text):\n    return [int(number) for number in re.findall(r\"\\d+\", text)]",
        "tests": "case('numbers(\"Заказ 15: 3 книги по 4500 тенге\")', [15, 3, 4500])\n"
                 "case('numbers(\"Код 007\")', [7], \"Нужны числа, а не строки: int(\\\"007\\\") даёт 7\")\n"
                 "case('numbers(\"чисел нет\")', [])",
    },
    "hashtags": {
        "level": "easy",
        "title": {"ru": "Хэштеги"},
        "text": {"ru": "Напишите <code>hashtags(text)</code>: верните хэштеги из текста без знака <code>#</code>, в нижнем регистре и без повторов, в порядке первого появления. Хэштег — это <code>#</code> и сразу за ним буквы, цифры или <code>_</code>."},
        "starter": "import re\n\ndef hashtags(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>\\w</code> — буква, цифра или <code>_</code>. Скобки в шаблоне выделяют группу: <code>re.findall(r\"#(\\w+)\", text)</code> вернёт только то, что в скобках.",
            "Повторы убирайте сами: идите по тегам и добавляйте в список только те, которых там ещё нет.",
        ]},
        "solution": "import re\n\ndef hashtags(text):\n    result = []\n    for tag in re.findall(r\"#(\\w+)\", text):\n        tag = tag.lower()\n        if tag not in result:\n            result.append(tag)\n    return result",
        "tests": "case('hashtags(\"Учу #Python и #django, снова #python\")', [\"python\", \"django\"], \"#Python и #python — один и тот же тег\")\n"
                 "case('hashtags(\"#python3_tips!\")', [\"python3_tips\"], \"Цифры и _ входят в тег, а ! — уже нет\")\n"
                 "case('hashtags(\"тегов нет, только знак # и пробел\")', [], \"После # должна идти хотя бы одна буква\")",
    },
    "phone": {
        "level": "easy",
        "title": {"ru": "Проверка телефона"},
        "text": {"ru": "Форма принимает телефон строго в виде <code>+7 701 123 45 67</code>: <code>+7</code>, пробел, три цифры, пробел, три цифры, пробел, две, пробел, две. Напишите <code>is_phone(value)</code>: верните <code>True</code>, если строка целиком в этом формате, иначе <code>False</code>."},
        "starter": "import re\n\ndef is_phone(value):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>\\d{3}</code> — ровно три цифры. Знак <code>+</code> в шаблоне особый, поэтому сам плюс пишут как <code>\\+</code>.",
            "<code>re.fullmatch</code> проверяет всю строку целиком, <code>re.match</code> — только её начало.",
            "<code>re.fullmatch</code> возвращает совпадение или <code>None</code>. Чтобы вернуть <code>True</code> или <code>False</code>, сравните результат с <code>None</code>.",
        ]},
        "solution": "import re\n\ndef is_phone(value):\n    return re.fullmatch(r\"\\+7 \\d{3} \\d{3} \\d{2} \\d{2}\", value) is not None",
        "tests": "case('is_phone(\"+7 701 123 45 67\")', True)\n"
                 "case('is_phone(\"+7 701 123 45 678\")', False, \"Лишняя цифра в конце: проверяйте строку целиком, re.fullmatch\")\n"
                 "case('is_phone(\"8 701 123 45 67\")', False, \"Номер начинается с +7\")\n"
                 "case('is_phone(\"+7 701 1234567\")', False, \"Пробелы должны стоять на своих местах\")\n"
                 "case('is_phone(\"+7 7O1 123 45 67\")', False, \"Вместо цифры 0 здесь буква O\")",
    },
    "snake": {
        "level": "medium",
        "title": {"ru": "Из camelCase в snake_case"},
        "text": {"ru": "В JSON из JavaScript ключи часто пишут как <code>userName</code>, а в Python принято <code>user_name</code>. Напишите <code>to_snake(name)</code>: перед каждой заглавной латинской буквой, кроме первой буквы строки, поставьте <code>_</code> и сделайте всю строку строчной."},
        "starter": "import re\n\ndef to_snake(name):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>re.sub(шаблон, замена, строка)</code> заменяет все совпадения. В замене <code>\\1</code> — текст первой группы: <code>re.sub(r\"([A-Z])\", r\"_\\1\", name)</code>.",
            "Так <code>_</code> появится и перед первой буквой. Проверку «не в начале строки» делает <code>(?&lt;!^)</code>: <code>re.sub(r\"(?&lt;!^)([A-Z])\", r\"_\\1\", name)</code>.",
            "В конце — <code>.lower()</code>.",
        ]},
        "solution": "import re\n\ndef to_snake(name):\n    return re.sub(r\"(?<!^)([A-Z])\", r\"_\\1\", name).lower()",
        "tests": "case('to_snake(\"userName\")', \"user_name\")\n"
                 "case('to_snake(\"getUserById\")', \"get_user_by_id\", \"Замените все заглавные буквы, а не только первую\")\n"
                 "case('to_snake(\"Total\")', \"total\", \"Перед первой буквой строки _ не ставят\")\n"
                 "case('to_snake(\"already_snake\")', \"already_snake\")",
    },
    "parse_date": {
        "level": "medium",
        "title": {"ru": "Дата из текста"},
        "text": {"ru": "Напишите <code>parse_date(text)</code>: найдите в тексте дату вида <code>ДД.ММ.ГГГГ</code> и верните кортеж чисел <code>(год, месяц, день)</code>. Если даты нет, верните <code>None</code>."},
        "starter": "import re\n\ndef parse_date(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Точка в шаблоне значит «любой символ». Саму точку пишут как <code>\\.</code>: <code>(\\d{2})\\.(\\d{2})\\.(\\d{4})</code>.",
            "<code>re.search</code> ищет совпадение в любом месте строки и возвращает его или <code>None</code>.",
            "<code>match.groups()</code> даёт строки из скобок по порядку: день, месяц, год. Переставьте их и превратите в числа.",
        ]},
        "solution": "import re\n\ndef parse_date(text):\n    match = re.search(r\"(\\d{2})\\.(\\d{2})\\.(\\d{4})\", text)\n    if match is None:\n        return None\n    day, month, year = match.groups()\n    return int(year), int(month), int(day)",
        "tests": "case('parse_date(\"04.12.2026\")', (2026, 12, 4))\n"
                 "case('parse_date(\"Срок: 31.01.2027, не позже\")', (2027, 1, 31), \"Дату ищут в любом месте строки: re.search\")\n"
                 "case('parse_date(\"04-12-2026\")', None, \"Точка без обратной косой черты совпадает с любым символом, даже с -\")\n"
                 "case('parse_date(\"4.12.2026\")', None, \"День и месяц — ровно по две цифры\")",
    },
    "norm_phone": {
        "level": "medium",
        "title": {"ru": "Телефон к одному виду"},
        "text": {"ru": "Люди вводят номер по-разному: <code>8 (701) 123-45-67</code>, <code>+7 701 123 45 67</code>. Напишите <code>normalize_phone(value)</code>: оставьте только цифры. Если их ровно 11 и первая — <code>7</code> или <code>8</code>, верните номер в виде <code>+77011234567</code>. Иначе верните <code>None</code>."},
        "starter": "import re\n\ndef normalize_phone(value):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>\\D</code> — любой символ, кроме цифры. <code>re.sub(r\"\\D\", \"\", value)</code> удалит всё лишнее.",
            "Дальше обычные проверки: <code>len(digits) == 11</code> и <code>digits[0] in \"78\"</code>.",
            "Первую цифру заменяет <code>\"+7\" + digits[1:]</code>.",
        ]},
        "solution": "import re\n\ndef normalize_phone(value):\n    digits = re.sub(r\"\\D\", \"\", value)\n    if len(digits) != 11 or digits[0] not in \"78\":\n        return None\n    return \"+7\" + digits[1:]",
        "tests": "case('normalize_phone(\"8 (701) 123-45-67\")', \"+77011234567\")\n"
                 "case('normalize_phone(\"+7 701 123 45 67\")', \"+77011234567\")\n"
                 "case('normalize_phone(\"тел.: 8-701-123-45-67\")', \"+77011234567\", \"Уберите всё, кроме цифр\")\n"
                 "case('normalize_phone(\"701 123 45 67\")', None, \"Нужно ровно 11 цифр\")\n"
                 "case('normalize_phone(\"+1 701 123 45 67\")', None, \"Номер начинается с 7 или 8\")",
    },
    "mask_email": {
        "level": "medium",
        "title": {"ru": "Скрыть адреса почты"},
        "text": {"ru": "Перед публикацией отзыва адреса почты прячут. Напишите <code>mask_emails(text)</code>: в каждом адресе оставьте первый символ имени до <code>@</code>, остальные символы имени замените звёздочками <code>*</code> (столько же, сколько их было). Часть после <code>@</code> не меняйте. В имени бывают буквы, цифры и знаки <code>_ . + -</code>."},
        "starter": "import re\n\ndef mask_emails(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Шаблон имени с двумя группами: первый символ и остальные, а за ними <code>@</code>: <code>r\"([\\w.+-])([\\w.+-]*)@\"</code>.",
            "Вторым аргументом <code>re.sub</code> можно передать функцию. Она получает совпадение и возвращает строку на замену.",
            "В функции: <code>match.group(1) + \"*\" * len(match.group(2)) + \"@\"</code>.",
        ]},
        "solution": "import re\n\ndef mask_emails(text):\n    def hide(match):\n        return match.group(1) + \"*\" * len(match.group(2)) + \"@\"\n    return re.sub(r\"([\\w.+-])([\\w.+-]*)@\", hide, text)",
        "tests": "case('mask_emails(\"Пишите на ali@mail.kz\")', \"Пишите на a**@mail.kz\")\n"
                 "case('mask_emails(\"dana.k@site.com и ali@mail.kz\")', \"d*****@site.com и a**@mail.kz\", \"Замените все адреса в тексте\")\n"
                 "case('mask_emails(\"x@y.kz\")', \"x@y.kz\", \"Звёздочек столько, сколько скрыто символов: здесь ноль\")\n"
                 "case('mask_emails(\"адресов нет\")', \"адресов нет\")",
    },
    "parse_log": {
        "level": "medium",
        "title": {"ru": "Строка лога сервера"},
        "text": {"ru": "Веб-сервер пишет каждый запрос строкой: <code>192.168.0.5 - - [04/Dec/2026:10:15:32 +0500] \"GET /about HTTP/1.1\" 200 512</code>. Напишите <code>parse_log(line)</code>: верните словарь с ключами <code>ip</code>, <code>method</code>, <code>path</code> и <code>status</code> (число). Если строка не похожа на запись лога, верните <code>None</code>."},
        "starter": "import re\n\ndef parse_log(line):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Группе можно дать имя: <code>(?P&lt;ip&gt;\\S+)</code>. <code>\\S</code> — любой символ, кроме пробела.",
            "Шаблон целиком: <code>r'(?P&lt;ip&gt;\\S+) .*?\"(?P&lt;method&gt;[A-Z]+) (?P&lt;path&gt;\\S+) [^\"]*\" (?P&lt;status&gt;\\d{3})'</code>. <code>.*?</code> пропускает дату, захватывая как можно меньше.",
            "<code>match.groupdict()</code> возвращает словарь из именованных групп. Статус в нём строка — превратите его в <code>int</code>.",
        ]},
        "solution": "import re\n\nPATTERN = re.compile(r'(?P<ip>\\S+) .*?\"(?P<method>[A-Z]+) (?P<path>\\S+) [^\"]*\" (?P<status>\\d{3})')\n\ndef parse_log(line):\n    match = PATTERN.match(line)\n    if match is None:\n        return None\n    data = match.groupdict()\n    data[\"status\"] = int(data[\"status\"])\n    return data",
        "tests": "A = '192.168.0.5 - - [04/Dec/2026:10:15:32 +0500] \"GET /about HTTP/1.1\" 200 512'\n"
                 "B = '10.0.0.1 - - [04/Dec/2026:10:16:01 +0500] \"POST /login?next=/ HTTP/1.1\" 302 0'\n"
                 "case('parse_log(A)', {\"ip\": \"192.168.0.5\", \"method\": \"GET\", \"path\": \"/about\", \"status\": 200})\n"
                 "case('parse_log(B)', {\"ip\": \"10.0.0.1\", \"method\": \"POST\", \"path\": \"/login?next=/\", \"status\": 302}, \"Путь — всё до пробела, вместе с ?next=/\")\n"
                 "case('parse_log(A)[\"status\"]', 200, \"Статус — число: int(...)\")\n"
                 "case('parse_log(\"это не строка лога\")', None)",
    },
    "tokens": {
        "level": "hard",
        "title": {"ru": "Разбор выражения на токены"},
        "text": {"ru": "Калькулятор сначала режет выражение на токены. Напишите <code>tokenize(expr)</code>: верните список строк — чисел (целых или с точкой, например <code>2.5</code>), знаков <code>+ - * /</code> и скобок. Пробелы пропускайте. Если встретился любой другой символ, бросьте <code>ValueError</code>."},
        "starter": "import re\n\ndef tokenize(expr):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Число с необязательной дробной частью: <code>\\d+(?:\\.\\d+)?</code>. Скобки <code>(?:...)</code> группируют, но не создают группу — иначе <code>findall</code> вернул бы только её.",
            "Шаблоны соединяет <code>|</code>: <code>\\d+(?:\\.\\d+)?|[-+*/()]|\\S</code>. Последний вариант <code>\\S</code> ловит любой непробельный символ, в том числе лишний.",
            "Пройдите по токенам: если токен не число и не знак (<code>re.fullmatch</code>), бросьте <code>raise ValueError(token)</code>.",
        ]},
        "solution": "import re\n\nNUMBER = r\"\\d+(?:\\.\\d+)?\"\nSIGN = r\"[-+*/()]\"\n\ndef tokenize(expr):\n    tokens = re.findall(NUMBER + \"|\" + SIGN + r\"|\\S\", expr)\n    for token in tokens:\n        if not re.fullmatch(NUMBER + \"|\" + SIGN, token):\n            raise ValueError(token)\n    return tokens",
        "tests": "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "case('tokenize(\"12+(3*4)\")', [\"12\", \"+\", \"(\", \"3\", \"*\", \"4\", \")\"])\n"
                 "case('tokenize(\" 2.5 / 10 - 1 \")', [\"2.5\", \"/\", \"10\", \"-\", \"1\"], \"Пробелы пропускайте, 2.5 — один токен\")\n"
                 "case('raises(lambda: tokenize(\"2 + x\"))', \"ValueError\", \"Незнакомый символ: raise ValueError\")\n"
                 "case('raises(lambda: tokenize(\"1.2.3\"))', \"ValueError\", \"У числа не бывает двух точек\")\n"
                 "case('tokenize(\"\")', [])",
    },
    "safe_div": {
        "level": "easy",
        "title": {"ru": "Деление без падения"},
        "text": {"ru": "Напишите <code>safe_div(a, b)</code>: верните <code>a / b</code>. При делении на ноль Python бросает <code>ZeroDivisionError</code> — перехватите её и верните <code>None</code>."},
        "starter": "def safe_div(a, b):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Код, который может упасть, кладут в блок <code>try:</code>, а реакцию на ошибку — в <code>except ZeroDivisionError:</code>.",
            "Ловите только ту ошибку, которую ждёте. Голый <code>except:</code> спрячет и опечатки в вашем коде.",
        ]},
        "solution": "def safe_div(a, b):\n    try:\n        return a / b\n    except ZeroDivisionError:\n        return None",
        "tests": "case('safe_div(10, 4)', 2.5)\n"
                 "case('safe_div(1, 0)', None, \"Деление на ноль: except ZeroDivisionError\")\n"
                 "case('safe_div(0, 5)', 0.0)",
    },
    "parse_age": {
        "level": "easy",
        "title": {"ru": "Возраст из формы"},
        "text": {"ru": "Напишите <code>parse_age(text)</code>: превратите строку в целое число и верните его. Если это не число, <code>int()</code> сам бросит <code>ValueError</code> — пусть она уходит дальше. Если число меньше 0 или больше 150, бросьте <code>ValueError</code> сами."},
        "starter": "def parse_age(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Ошибку бросают так: <code>raise ValueError(\"age out of range\")</code>. Функция на этом заканчивается.",
            "Ловить ошибку от <code>int()</code> здесь не нужно: вызывающий код сам решит, что с ней делать.",
        ]},
        "solution": "def parse_age(text):\n    age = int(text)\n    if age < 0 or age > 150:\n        raise ValueError(\"age out of range\")\n    return age",
        "tests": "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "case('parse_age(\"25\")', 25)\n"
                 "case('parse_age(\" 7 \")', 7, \"int() сам убирает пробелы по краям\")\n"
                 "case('parse_age(\"150\")', 150, \"150 ещё можно\")\n"
                 "case('raises(lambda: parse_age(\"abc\"))', \"ValueError\", \"Не число — ValueError от int(), её не нужно ловить\")\n"
                 "case('raises(lambda: parse_age(\"-1\"))', \"ValueError\", \"Отрицательный возраст: raise ValueError(...)\")\n"
                 "case('raises(lambda: parse_age(\"200\"))', \"ValueError\", \"Больше 150 — тоже ошибка\")",
    },
    "split_numbers": {
        "level": "easy",
        "title": {"ru": "Хорошие и плохие строки"},
        "text": {"ru": "Из файла пришли строки. Напишите <code>split_numbers(items)</code>: верните пару <code>(numbers, bad)</code>, где <code>numbers</code> — целые числа из строк, которые <code>int()</code> смог разобрать, а <code>bad</code> — строки, которые не смог. Порядок сохраняйте."},
        "starter": "def split_numbers(items):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Заведите два пустых списка и пройдите по <code>items</code>. Внутри цикла — <code>try</code> / <code>except ValueError</code>.",
            "Ошибка в одной строке не должна останавливать цикл: <code>except</code> стоит внутри <code>for</code>, а не снаружи.",
            "Пару возвращают так: <code>return numbers, bad</code>.",
        ]},
        "solution": "def split_numbers(items):\n    numbers, bad = [], []\n    for item in items:\n        try:\n            numbers.append(int(item))\n        except ValueError:\n            bad.append(item)\n    return numbers, bad",
        "tests": "case('split_numbers([\"1\", \"x\", \"20\", \"3.5\", \"-4\"])', ([1, 20, -4], [\"x\", \"3.5\"]), \"3.5 — не целое число, int() его не примет\")\n"
                 "case('split_numbers([\"7\"])', ([7], []))\n"
                 "case('split_numbers([])', ([], []), \"Для пустого списка — два пустых списка\")",
    },
    "not_found": {
        "level": "medium",
        "title": {"ru": "Своя ошибка"},
        "text": {"ru": "Создайте класс ошибки <code>NotFound</code> — наследник <code>Exception</code>. Затем напишите <code>find_user(users, user_id)</code>: в списке словарей с ключами <code>id</code> и <code>name</code> найдите и верните пользователя с нужным <code>id</code>. Если такого нет, бросьте <code>NotFound</code> с текстом <code>user 7 not found</code> (вместо 7 — искомый id)."},
        "starter": "def find_user(users, user_id):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Своя ошибка — обычный класс: <code>class NotFound(Exception):</code> и внутри <code>pass</code>.",
            "Текст передают при создании ошибки: <code>raise NotFound(f\"user {user_id} not found\")</code>.",
            "<code>raise</code> ставьте после цикла: до него дело дойдёт, только если <code>return</code> в цикле не сработал.",
        ]},
        "solution": "class NotFound(Exception):\n    pass\n\n\ndef find_user(users, user_id):\n    for user in users:\n        if user[\"id\"] == user_id:\n            return user\n    raise NotFound(f\"user {user_id} not found\")",
        "tests": "U = [{\"id\": 1, \"name\": \"Ali\"}, {\"id\": 2, \"name\": \"Dana\"}]\n"
                 "def error_text(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__ + \": \" + str(error)\n"
                 "    return \"no error\"\n"
                 "case('find_user(U, 2)', {\"id\": 2, \"name\": \"Dana\"})\n"
                 "case('error_text(lambda: find_user(U, 7))', \"NotFound: user 7 not found\", \"Нужен класс NotFound и текст user 7 not found\")\n"
                 "case('issubclass(NotFound, Exception)', True, \"NotFound — наследник Exception\")",
    },
    "app_errors": {
        "level": "medium",
        "title": {"ru": "Ошибки с HTTP-кодом"},
        "text": {"ru": "У ошибок веб-приложения есть HTTP-код. Базовый класс <code>AppError</code> уже есть, у него <code>status = 500</code>. Добавьте наследников <code>NotFoundError</code> со <code>status = 404</code> и <code>ValidationError</code> со <code>status = 400</code>. Затем напишите <code>status_for(error)</code>: для любой ошибки приложения верните её <code>status</code>, для всех остальных исключений — <code>500</code>."},
        "starter": "class AppError(Exception):\n    status = 500\n\n\ndef status_for(error):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Наследник переопределяет атрибут класса: <code>class NotFoundError(AppError):</code> и внутри <code>status = 404</code>.",
            "<code>isinstance(error, AppError)</code> вернёт <code>True</code> и для наследников <code>AppError</code>.",
            "Не проверяйте, есть ли у ошибки атрибут <code>status</code>: у чужого исключения он тоже может быть.",
        ]},
        "solution": "class AppError(Exception):\n    status = 500\n\n\nclass NotFoundError(AppError):\n    status = 404\n\n\nclass ValidationError(AppError):\n    status = 400\n\n\ndef status_for(error):\n    if isinstance(error, AppError):\n        return error.status\n    return 500",
        "tests": "class Teapot(Exception):\n"
                 "    status = 418\n"
                 "case('status_for(NotFoundError(\"no page\"))', 404)\n"
                 "case('status_for(ValidationError(\"bad email\"))', 400)\n"
                 "case('status_for(AppError(\"oops\"))', 500)\n"
                 "case('issubclass(NotFoundError, AppError) and issubclass(ValidationError, AppError)', True, \"Оба класса — наследники AppError\")\n"
                 "case('status_for(KeyError(\"x\"))', 500, \"Чужие ошибки — 500\")\n"
                 "case('status_for(Teapot())', 500, \"Проверяйте isinstance(error, AppError), а не наличие status\")",
    },
    "respond": {
        "level": "medium",
        "title": {"ru": "Ответ вместо падения"},
        "text": {"ru": "Напишите <code>respond(handler)</code>: вызовите <code>handler()</code> без аргументов. Если всё хорошо, верните <code>{\"status\": 200, \"data\": результат}</code>. Если брошена <code>AppError</code> или её наследник, верните <code>{\"status\": код ошибки, \"error\": текст ошибки}</code>. При любом другом исключении верните <code>{\"status\": 500, \"error\": \"Internal Server Error\"}</code>: подробности чужих ошибок пользователю не показывают."},
        "starter": "class AppError(Exception):\n    status = 500\n\n\nclass NotFoundError(AppError):\n    status = 404\n\n\ndef respond(handler):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "У одного <code>try</code> может быть несколько <code>except</code>. Python проверяет их сверху вниз, поэтому <code>except AppError as error:</code> ставьте раньше <code>except Exception:</code>.",
            "<code>as error</code> даёт сам объект ошибки: код — <code>error.status</code>, текст — <code>str(error)</code>.",
        ]},
        "solution": "class AppError(Exception):\n    status = 500\n\n\nclass NotFoundError(AppError):\n    status = 404\n\n\ndef respond(handler):\n    try:\n        result = handler()\n    except AppError as error:\n        return {\"status\": error.status, \"error\": str(error)}\n    except Exception:\n        return {\"status\": 500, \"error\": \"Internal Server Error\"}\n    return {\"status\": 200, \"data\": result}",
        "tests": "def ok():\n"
                 "    return [1, 2]\n"
                 "def missing():\n"
                 "    raise NotFoundError(\"no such page\")\n"
                 "def broken():\n"
                 "    return 1 / 0\n"
                 "case('respond(ok)', {\"status\": 200, \"data\": [1, 2]})\n"
                 "case('respond(missing)', {\"status\": 404, \"error\": \"no such page\"}, \"Текст ошибки — str(error)\")\n"
                 "case('respond(broken)', {\"status\": 500, \"error\": \"Internal Server Error\"}, \"Чужие ошибки: except Exception, без подробностей\")",
    },
    "run_query": {
        "level": "medium",
        "title": {"ru": "Закрыть в любом случае"},
        "text": {"ru": "Соединение с базой нужно закрыть, даже если запрос упал. Напишите <code>run_query(conn, sql)</code>: вызовите <code>conn.open()</code>, затем верните результат <code>conn.execute(sql)</code>. <code>conn.close()</code> должен выполниться в любом случае, а ошибка запроса — уйти дальше к вызывающему коду."},
        "starter": "def run_query(conn, sql):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Блок <code>finally:</code> выполняется всегда: и после <code>return</code>, и после ошибки.",
            "<code>except</code> здесь не нужен: <code>try</code> / <code>finally</code> закрывает соединение и не глушит ошибку.",
        ]},
        "solution": "def run_query(conn, sql):\n    conn.open()\n    try:\n        return conn.execute(sql)\n    finally:\n        conn.close()",
        "tests": "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "class Conn:\n"
                 "    def __init__(self):\n"
                 "        self.log = []\n"
                 "    def open(self):\n"
                 "        self.log.append(\"open\")\n"
                 "    def execute(self, sql):\n"
                 "        if sql == \"BAD\":\n"
                 "            raise RuntimeError(\"syntax error\")\n"
                 "        self.log.append(\"execute\")\n"
                 "        return [(\"Ali\",)]\n"
                 "    def close(self):\n"
                 "        self.log.append(\"close\")\n"
                 "c = Conn()\n"
                 "d = Conn()\n"
                 "case('run_query(c, \"SELECT name FROM users\")', [(\"Ali\",)])\n"
                 "case('c.log', [\"open\", \"execute\", \"close\"])\n"
                 "case('raises(lambda: run_query(d, \"BAD\"))', \"RuntimeError\", \"Ошибку не глушите: она должна уйти дальше\")\n"
                 "case('d.log', [\"open\", \"close\"], \"close() вызывается и при ошибке: try / finally\")",
    },
    "config_error": {
        "level": "medium",
        "title": {"ru": "Ошибка с причиной"},
        "text": {"ru": "Создайте класс <code>ConfigError</code> — наследник <code>Exception</code>. Напишите <code>load_config(text)</code>: разберите JSON-строку через <code>json.loads</code> и верните результат. Если JSON сломан, бросьте <code>ConfigError(\"bad config\")</code> так, чтобы исходная ошибка <code>json.JSONDecodeError</code> сохранилась как причина."},
        "starter": "import json\n\n\ndef load_config(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Ошибку разбора ловит <code>except json.JSONDecodeError as error:</code>.",
            "<code>raise ConfigError(\"bad config\") from error</code> бросает новую ошибку и записывает старую в её <code>__cause__</code>. В трассировке будут видны обе.",
        ]},
        "solution": "import json\n\n\nclass ConfigError(Exception):\n    pass\n\n\ndef load_config(text):\n    try:\n        return json.loads(text)\n    except json.JSONDecodeError as error:\n        raise ConfigError(\"bad config\") from error",
        "tests": "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "def cause(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error.__cause__).__name__\n"
                 "    return \"no error\"\n"
                 "GOOD = '{\"debug\": true, \"port\": 8000}'\n"
                 "BAD = '{\"debug\": tru'\n"
                 "case('load_config(GOOD)', {\"debug\": True, \"port\": 8000})\n"
                 "case('raises(lambda: load_config(BAD))', \"ConfigError\", \"Поймайте json.JSONDecodeError и бросьте ConfigError\")\n"
                 "case('cause(lambda: load_config(BAD))', \"JSONDecodeError\", \"Причину сохраняет raise ... from error\")",
    },
    "transaction": {
        "level": "hard",
        "title": {"ru": "Откат изменений"},
        "text": {"ru": "Напишите контекстный менеджер <code>Transaction(store)</code>, где <code>store</code> — словарь. Код внутри <code>with Transaction(store):</code> меняет <code>store</code>. Если блок закончился ошибкой, верните словарь в состояние, каким он был при входе в <code>with</code>, а ошибку пропустите дальше. Если ошибки не было, изменения остаются."},
        "starter": "class Transaction:\n    def __init__(self, store):\n        self.store = store\n\n    # ваш код",
        "hints": {"ru": [
            "<code>with</code> вызывает у объекта <code>__enter__(self)</code> при входе и <code>__exit__(self, exc_type, exc, tb)</code> при выходе.",
            "В <code>__enter__</code> сохраните копию: <code>self.snapshot = dict(self.store)</code>.",
            "Если <code>exc_type is not None</code>, была ошибка: <code>self.store.clear()</code>, затем <code>self.store.update(self.snapshot)</code>. Менять нужно тот же словарь, а не создавать новый.",
            "<code>__exit__</code> возвращает <code>False</code> — тогда ошибка идёт дальше. <code>True</code> её бы заглушил.",
        ]},
        "solution": "class Transaction:\n    def __init__(self, store):\n        self.store = store\n\n    def __enter__(self):\n        self.snapshot = dict(self.store)\n        return self.store\n\n    def __exit__(self, exc_type, exc, tb):\n        if exc_type is not None:\n            self.store.clear()\n            self.store.update(self.snapshot)\n        return False",
        "tests": "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "S = {\"Ali\": 100, \"Dana\": 50}\n"
                 "def transfer(store, src, dst, amount):\n"
                 "    with Transaction(store):\n"
                 "        store[src] -= amount\n"
                 "        if store[src] < 0:\n"
                 "            raise ValueError(\"not enough money\")\n"
                 "        store[dst] += amount\n"
                 "case('(transfer(S, \"Ali\", \"Dana\", 30), S)[1]', {\"Ali\": 70, \"Dana\": 80}, \"Без ошибки изменения остаются\")\n"
                 "case('raises(lambda: transfer(S, \"Dana\", \"Ali\", 500))', \"ValueError\", \"__exit__ возвращает False, чтобы ошибка ушла дальше\")\n"
                 "case('S', {\"Ali\": 70, \"Dana\": 80}, \"После ошибки словарь возвращается к копии из __enter__\")\n"
                 "case('raises(lambda: transfer(S, \"Ali\", \"Erlan\", 10))', \"KeyError\")\n"
                 "case('S', {\"Ali\": 70, \"Dana\": 80}, \"Откат нужен при любой ошибке, не только ValueError\")",
    },
    "brackets": {
        "level": "easy",
        "title": {"ru": "Скобки на месте"},
        "text": {"ru": "Редактор кода подсвечивает лишние скобки. Напишите <code>is_balanced(text)</code>: верните <code>True</code>, если каждая скобка <code>( [ {</code> закрыта своей парой в правильном порядке, иначе <code>False</code>. Остальные символы не важны."},
        "starter": "def is_balanced(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Стек — список, где добавляют <code>append</code> и забирают <code>pop</code> с одного конца. Открывающую скобку кладите в стек.",
            "Закрывающая скобка должна совпасть с последней открытой. Пары удобно хранить словарём: <code>{\")\": \"(\", \"]\": \"[\", \"}\": \"{\"}</code>.",
            "Если стек пуст, а пришла закрывающая, — ошибка. В конце стек тоже должен быть пуст.",
        ]},
        "solution": "def is_balanced(text):\n    pairs = {\")\": \"(\", \"]\": \"[\", \"}\": \"{\"}\n    stack = []\n    for ch in text:\n        if ch in \"([{\":\n            stack.append(ch)\n        elif ch in pairs:\n            if not stack or stack.pop() != pairs[ch]:\n                return False\n    return not stack",
        "tests": "case('is_balanced(\"print(len([1, 2]))\")', True)\n"
                 "case('is_balanced(\"{[()]}\")', True)\n"
                 "case('is_balanced(\"([)]\")', False, \"Закрывается не та скобка: одного счётчика мало, нужен стек\")\n"
                 "case('is_balanced(\"(()\")', False, \"В конце все скобки должны быть закрыты\")\n"
                 "case('is_balanced(\"())(\")', False, \"Закрывающая скобка без открывающей\")\n"
                 "case('is_balanced(\"\")', True)",
    },
    "tail": {
        "level": "easy",
        "title": {"ru": "Последние строки лога"},
        "text": {"ru": "Лог бывает огромным, и строки из файла приходят по одной. Напишите <code>tail(lines, n)</code>: верните список последних <code>n</code> строк. <code>lines</code> может быть списком, итератором или генератором, поэтому весь лог в память не загружайте."},
        "starter": "from collections import deque\n\ndef tail(lines, n):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Срез <code>lines[-n:]</code> у генератора не работает: его можно только перебирать.",
            "<code>deque(lines, maxlen=n)</code> перебирает строки и хранит только последние <code>n</code>: старые выпадают сами.",
            "Верните список: <code>list(...)</code>.",
        ]},
        "solution": "from collections import deque\n\ndef tail(lines, n):\n    return list(deque(lines, maxlen=n))",
        "tests": "case('tail([\"a\", \"b\", \"c\", \"d\"], 2)', [\"c\", \"d\"])\n"
                 "case('tail(iter([\"a\", \"b\", \"c\"]), 5)', [\"a\", \"b\", \"c\"], \"Строк может прийти меньше n\")\n"
                 "case('tail((f\"line {i}\" for i in range(100000)), 3)', [\"line 99997\", \"line 99998\", \"line 99999\"], \"Строки приходят по одной, как из файла: срез [-n:] здесь не работает\")\n"
                 "case('tail([\"a\"], 0)', [])",
    },
    "versions": {
        "level": "easy",
        "title": {"ru": "Сравнить версии"},
        "text": {"ru": "Напишите <code>compare_versions(a, b)</code> для версий вида <code>1.10.2</code>: верните <code>1</code>, если <code>a</code> новее, <code>-1</code>, если старее, и <code>0</code>, если версии равны. Недостающие части считаются нулями: <code>2.0</code> и <code>2.0.0</code> — одна версия."},
        "starter": "def compare_versions(a, b):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Строки сравнивают посимвольно, и <code>\"10\" &lt; \"9\"</code>. Превратите части в числа: <code>[int(part) for part in a.split(\".\")]</code>.",
            "Допишите нули в более короткий список: <code>x += [0] * (length - len(x))</code>.",
            "Списки чисел Python сравнивает поэлементно: <code>[1, 10] &gt; [1, 9]</code>. Из двух сравнений получается ответ: <code>(x &gt; y) - (x &lt; y)</code>.",
        ]},
        "solution": "def compare_versions(a, b):\n    x = [int(part) for part in a.split(\".\")]\n    y = [int(part) for part in b.split(\".\")]\n    length = max(len(x), len(y))\n    x += [0] * (length - len(x))\n    y += [0] * (length - len(y))\n    return (x > y) - (x < y)",
        "tests": "case('compare_versions(\"1.10.0\", \"1.9.3\")', 1, \"Части сравнивают как числа: 10 больше 9\")\n"
                 "case('compare_versions(\"5.2.8\", \"6.0\")', -1)\n"
                 "case('compare_versions(\"2.0\", \"2.0.0\")', 0, \"Недостающие части считаются нулями\")\n"
                 "case('compare_versions(\"3.13.1\", \"3.13.1\")', 0)",
    },
    "compress": {
        "level": "medium",
        "title": {"ru": "Сжать повторы"},
        "text": {"ru": "Напишите <code>compress(text)</code>: замените каждую серию одинаковых символов подряд на символ и длину серии. Если символ один, число не пишите. Из <code>aaabcc</code> получается <code>a3bc2</code>."},
        "starter": "def compress(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>itertools.groupby(text)</code> разбивает строку на серии одинаковых символов подряд и выдаёт пары <code>(символ, серия)</code>.",
            "Длина серии — <code>len(list(group))</code>.",
            "Без <code>groupby</code>: идите по строке и считайте, сколько раз подряд повторился текущий символ.",
        ]},
        "solution": "from itertools import groupby\n\ndef compress(text):\n    parts = []\n    for ch, group in groupby(text):\n        count = len(list(group))\n        parts.append(ch + str(count) if count > 1 else ch)\n    return \"\".join(parts)",
        "tests": "case('compress(\"aaabcc\")', \"a3bc2\")\n"
                 "case('compress(\"abc\")', \"abc\", \"Одиночный символ — без числа\")\n"
                 "case('compress(\"aabaa\")', \"a2ba2\", \"Считаются только повторы подряд\")\n"
                 "case('compress(\"zzzzzzzzzzzz\")', \"z12\", \"Число может быть двузначным\")\n"
                 "case('compress(\"\")', \"\")",
    },
    "find_pair": {
        "level": "medium",
        "title": {"ru": "Два товара на бюджет"},
        "text": {"ru": "Напишите <code>find_pair(prices, budget)</code>: найдите два разных товара, цены которых в сумме дают ровно <code>budget</code>, и верните пару их индексов <code>(i, j)</code>, где <code>i &lt; j</code>. Если такой пары нет, верните <code>None</code>. Подходящая пара в списке не больше одной."},
        "starter": "def find_pair(prices, budget):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Два вложенных цикла работают, но для длинного списка медленно. Хватит одного прохода со словарём.",
            "Идите по <code>enumerate(prices)</code> и храните в словаре <code>seen</code> уже встреченные цены и их индексы.",
            "Для цены <code>price</code> пара — это <code>budget - price</code>. Если она уже есть в <code>seen</code>, ответ найден. Проверяйте до того, как добавить текущую цену.",
        ]},
        "solution": "def find_pair(prices, budget):\n    seen = {}\n    for j, price in enumerate(prices):\n        if budget - price in seen:\n            return seen[budget - price], j\n        seen[price] = j\n    return None",
        "tests": "case('find_pair([500, 1200, 300, 800], 1100)', (2, 3))\n"
                 "case('find_pair([400, 400], 800)', (0, 1), \"Одинаковые цены у разных товаров — подходят\")\n"
                 "case('find_pair([700], 1400)', None, \"Один товар нельзя взять дважды\")\n"
                 "case('find_pair([100, 200], 1000)', None)",
    },
    "comments": {
        "level": "medium",
        "title": {"ru": "Дерево комментариев"},
        "text": {"ru": "У комментария есть ответы, у ответов — свои ответы. Каждый комментарий — словарь с ключами <code>text</code> и <code>replies</code> (список таких же словарей). Напишите <code>count_comments(comments)</code>: посчитайте все комментарии в списке на всех уровнях."},
        "starter": "def count_comments(comments):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Ответы устроены так же, как весь список. Значит, функция может посчитать их, вызвав сама себя: <code>count_comments(comment[\"replies\"])</code>.",
            "Каждый комментарий даёт <code>1</code> плюс число комментариев в его ответах.",
            "Рекурсия останавливается сама: у пустого списка ответов цикл не делает ни шага.",
        ]},
        "solution": "def count_comments(comments):\n    total = 0\n    for comment in comments:\n        total += 1 + count_comments(comment[\"replies\"])\n    return total",
        "tests": "T = [\n"
                 "    {\"text\": \"A\", \"replies\": [\n"
                 "        {\"text\": \"A.1\", \"replies\": []},\n"
                 "        {\"text\": \"A.2\", \"replies\": [{\"text\": \"A.2.1\", \"replies\": []}]},\n"
                 "    ]},\n"
                 "    {\"text\": \"B\", \"replies\": []},\n"
                 "]\n"
                 "DEEP = []\n"
                 "level = DEEP\n"
                 "for i in range(50):\n"
                 "    item = {\"text\": str(i), \"replies\": []}\n"
                 "    level.append(item)\n"
                 "    level = item[\"replies\"]\n"
                 "case('count_comments(T)', 5)\n"
                 "case('count_comments([])', 0)\n"
                 "case('count_comments(DEEP)', 50, \"Вложенность бывает любой глубины: функция вызывает сама себя\")",
    },
    "rate_limit": {
        "level": "medium",
        "title": {"ru": "Ограничение запросов"},
        "text": {"ru": "API разрешает не больше <code>limit</code> запросов за <code>window</code> секунд. Допишите класс <code>RateLimiter</code>: метод <code>allow(now)</code> получает время запроса в секундах и возвращает <code>True</code>, если среди принятых запросов за последние <code>window</code> секунд (у которых <code>now - t &lt; window</code>) меньше <code>limit</code>, — и запоминает этот запрос. Иначе возвращает <code>False</code>; отклонённый запрос не запоминается."},
        "starter": "class RateLimiter:\n    def __init__(self, limit, window):\n        self.limit = limit\n        self.window = window\n\n    def allow(self, now):\n        # ваш код\n        pass",
        "hints": {"ru": [
            "Храните времена принятых запросов в очереди: <code>self.times = deque()</code> из <code>collections</code>.",
            "В начале <code>allow</code> уберите слева устаревшие отметки: <code>while self.times and now - self.times[0] &gt;= self.window: self.times.popleft()</code>.",
            "Если в очереди меньше <code>limit</code> отметок, добавьте <code>now</code> и верните <code>True</code>.",
        ]},
        "solution": "from collections import deque\n\n\nclass RateLimiter:\n    def __init__(self, limit, window):\n        self.limit = limit\n        self.window = window\n        self.times = deque()\n\n    def allow(self, now):\n        while self.times and now - self.times[0] >= self.window:\n            self.times.popleft()\n        if len(self.times) < self.limit:\n            self.times.append(now)\n            return True\n        return False",
        "tests": "r = RateLimiter(3, 10)\n"
                 "case('[r.allow(t) for t in (0, 1, 2, 3)]', [True, True, True, False], \"Не больше 3 запросов за 10 секунд\")\n"
                 "case('r.allow(10)', True, \"Запрос из момента 0 уже вне окна: now - t >= window\")\n"
                 "case('r.allow(10.5)', False, \"Отклонённый запрос не запоминается: в окне сейчас 1, 2 и 10\")\n"
                 "case('r.allow(12)', True, \"Окно сдвигается: старые отметки убирайте\")",
    },
    "shortest_path": {
        "level": "hard",
        "title": {"ru": "Кратчайший путь по ссылкам"},
        "text": {"ru": "Словарь <code>links</code> хранит для каждой страницы список страниц, на которые она ссылается. Напишите <code>shortest_path(links, start, goal)</code>: верните список страниц от <code>start</code> до <code>goal</code> с наименьшим числом переходов. Если дойти нельзя, верните <code>None</code>. Страницы, с которых ссылок нет, в словаре может не быть."},
        "starter": "from collections import deque\n\ndef shortest_path(links, start, goal):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Обход в ширину: сначала все страницы в одном переходе, потом в двух и так далее. Его делают очередью <code>deque([start])</code>.",
            "Словарь <code>previous</code> запоминает, откуда пришли на страницу: <code>previous = {start: None}</code>. Он же защищает от циклов: страницу, которая уже есть в нём, второй раз не добавляйте.",
            "Когда достали из очереди <code>goal</code>, пройдите по <code>previous</code> назад до <code>None</code> и разверните список.",
            "Ссылки страницы — <code>links.get(page, [])</code>: так страницы без ссылок не вызовут <code>KeyError</code>.",
        ]},
        "solution": "from collections import deque\n\ndef shortest_path(links, start, goal):\n    previous = {start: None}\n    queue = deque([start])\n    while queue:\n        page = queue.popleft()\n        if page == goal:\n            path = []\n            while page is not None:\n                path.append(page)\n                page = previous[page]\n            return path[::-1]\n        for nxt in links.get(page, []):\n            if nxt not in previous:\n                previous[nxt] = page\n                queue.append(nxt)\n    return None",
        "tests": "SITE = {\n"
                 "    \"/\": [\"/blog\", \"/about\"],\n"
                 "    \"/blog\": [\"/blog/1\", \"/blog/2\"],\n"
                 "    \"/blog/2\": [\"/contacts\"],\n"
                 "    \"/about\": [\"/contacts\"],\n"
                 "    \"/contacts\": [\"/\"],\n"
                 "}\n"
                 "case('shortest_path(SITE, \"/\", \"/contacts\")', [\"/\", \"/about\", \"/contacts\"], \"Нужен самый короткий путь: обход в ширину с очередью\")\n"
                 "case('shortest_path(SITE, \"/blog/2\", \"/about\")', [\"/blog/2\", \"/contacts\", \"/\", \"/about\"])\n"
                 "case('shortest_path(SITE, \"/\", \"/\")', [\"/\"])\n"
                 "case('shortest_path(SITE, \"/blog/1\", \"/\")', None, \"Со страницы /blog/1 ссылок нет: links.get(page, [])\")",
    },
    "lru": {
        "level": "hard",
        "title": {"ru": "LRU-кэш"},
        "text": {"ru": "Кэш хранит не больше <code>capacity</code> значений. Допишите класс <code>LRUCache</code>: <code>get(key)</code> возвращает значение или <code>None</code>, <code>put(key, value)</code> сохраняет значение. Когда места не хватает, кэш выбрасывает ключ, к которому дольше всех не обращались. Обращение — это и <code>get</code>, и <code>put</code>."},
        "starter": "class LRUCache:\n    def __init__(self, capacity):\n        self.capacity = capacity\n        self.data = {}\n\n    def get(self, key):\n        # ваш код\n        pass\n\n    def put(self, key, value):\n        # ваш код\n        pass",
        "hints": {"ru": [
            "Словарь помнит порядок добавления ключей. Пусть в начале будет самый старый ключ, а в конце — самый свежий.",
            "Чтобы освежить ключ, удалите его и добавьте снова: <code>value = self.data.pop(key)</code>, потом <code>self.data[key] = value</code>.",
            "Самый старый ключ — первый: <code>next(iter(self.data))</code>.",
        ]},
        "solution": "class LRUCache:\n    def __init__(self, capacity):\n        self.capacity = capacity\n        self.data = {}\n\n    def get(self, key):\n        if key not in self.data:\n            return None\n        value = self.data.pop(key)\n        self.data[key] = value\n        return value\n\n    def put(self, key, value):\n        self.data.pop(key, None)\n        self.data[key] = value\n        if len(self.data) > self.capacity:\n            oldest = next(iter(self.data))\n            del self.data[oldest]",
        "tests": "c = LRUCache(2)\n"
                 "c.put(\"a\", 1)\n"
                 "c.put(\"b\", 2)\n"
                 "case('c.get(\"a\")', 1)\n"
                 "case('(c.put(\"c\", 3), c.get(\"b\"))[1]', None, \"Выбрасывается ключ, к которому дольше всех не обращались: b, а не a\")\n"
                 "case('c.get(\"a\")', 1)\n"
                 "case('c.get(\"c\")', 3)\n"
                 "case('(c.put(\"a\", 10), c.put(\"d\", 4), c.get(\"c\"))[2]', None, \"put для существующего ключа тоже делает его свежим\")\n"
                 "case('c.get(\"a\")', 10)",
    },
    "checksum": {
        "level": "easy",
        "title": {"ru": "Контрольная сумма"},
        "text": {"ru": "Чтобы убедиться, что файл скачался целым, сравнивают его хеш с опубликованным. Напишите <code>checksum(text)</code>: верните SHA-256 от строки в кодировке UTF-8 в виде шестнадцатеричной строки из 64 символов."},
        "starter": "import hashlib\n\ndef checksum(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Хеш-функции работают с байтами, а не со строками: <code>text.encode(\"utf-8\")</code>.",
            "<code>hashlib.sha256(байты)</code> создаёт объект хеша, <code>.hexdigest()</code> возвращает его строкой.",
        ]},
        "solution": "import hashlib\n\ndef checksum(text):\n    return hashlib.sha256(text.encode(\"utf-8\")).hexdigest()",
        "tests": "case('len(checksum(\"hello\"))', 64)\n"
                 "case('checksum(\"hello\")', \"2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824\")\n"
                 "case('checksum(\"\")', \"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\", \"У пустой строки тоже есть хеш\")\n"
                 "case('checksum(\"café\")', \"850f7dc43910ff890f8879c0ed26fe697c93a067ad93a7d50f466a7028a9bf4e\", \"Строку сначала превращают в байты UTF-8: text.encode()\")",
    },
    "new_token": {
        "level": "easy",
        "title": {"ru": "Токен, который не угадать"},
        "text": {"ru": "Для ссылки сброса пароля нужен токен, который нельзя подобрать. Напишите <code>new_token()</code>: верните строку из 32 случайных байтов в URL-безопасном base64 — это 43 символа. Модуль <code>random</code> для этого не годится: его числа можно предсказать."},
        "starter": "import secrets\n\ndef new_token():\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Модуль <code>secrets</code> берёт случайность у операционной системы. Он для паролей и токенов.",
            "<code>secrets.token_urlsafe(32)</code> делает ровно то, что нужно: 32 байта в base64 без знаков <code>+</code>, <code>/</code> и <code>=</code>.",
        ]},
        "solution": "import secrets\n\ndef new_token():\n    return secrets.token_urlsafe(32)",
        "tests": "import re\n"
                 "T = [new_token() for _ in range(20)]\n"
                 "case('len(set(T))', 20, \"Каждый вызов даёт новый токен\")\n"
                 "case('all(len(t) == 43 for t in T)', True, \"32 байта в base64 — это 43 символа: secrets.token_urlsafe(32)\")\n"
                 "case('all(re.fullmatch(r\"[A-Za-z0-9_-]+\", t) for t in T)', True, \"В URL-безопасном base64 только латиница, цифры, - и _\")",
    },
    "csrf": {
        "level": "easy",
        "title": {"ru": "CSRF-токен"},
        "text": {"ru": "Чужой сайт может отправить форму от имени вошедшего пользователя. Поэтому в форму кладут токен из сессии и сверяют его при отправке. Напишите <code>check_csrf(form, session)</code>: верните <code>True</code>, только если в <code>form[\"csrf_token\"]</code> и <code>session[\"csrf\"]</code> есть непустые строки и они совпадают."},
        "starter": "import hmac\n\ndef check_csrf(form, session):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Ключа может не быть: <code>form.get(\"csrf_token\")</code> вернёт <code>None</code> вместо ошибки.",
            "Если хоть одного токена нет или он пустой, сразу возвращайте <code>False</code>: <code>None == None</code> — не совпадение токенов.",
            "Секреты сравнивают <code>hmac.compare_digest(a, b)</code>: она тратит одинаковое время при любой разнице, и по времени ответа токен не подобрать.",
        ]},
        "solution": "import hmac\n\ndef check_csrf(form, session):\n    sent = form.get(\"csrf_token\")\n    expected = session.get(\"csrf\")\n    if not sent or not expected:\n        return False\n    return hmac.compare_digest(sent, expected)",
        "tests": "case('check_csrf({\"csrf_token\": \"abc123\"}, {\"csrf\": \"abc123\"})', True)\n"
                 "case('check_csrf({\"csrf_token\": \"abc124\"}, {\"csrf\": \"abc123\"})', False)\n"
                 "case('check_csrf({}, {\"csrf\": \"abc123\"})', False, \"Нет токена в форме — запрос отклоняют\")\n"
                 "case('check_csrf({}, {})', False, \"Если токена нет ни в форме, ни в сессии, это не совпадение\")\n"
                 "case('check_csrf({\"csrf_token\": \"\"}, {\"csrf\": \"\"})', False, \"Пустой токен ничего не доказывает\")",
    },
    "redact": {
        "level": "medium",
        "title": {"ru": "Секреты не для лога"},
        "text": {"ru": "Адреса запросов попадают в лог, а в них бывают пароли и ключи. Напишите <code>redact(text)</code>: замените значения параметров <code>password</code>, <code>token</code> и <code>api_key</code> на <code>***</code>. Значение — всё до <code>&amp;</code>, пробела или конца строки. Регистр в названии параметра не важен."},
        "starter": "import re\n\ndef redact(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Шаблон: название в группе, знак <code>=</code> и всё, что не <code>&amp;</code> и не пробел: <code>r\"(password|token|api_key)=[^&amp;\\s]*\"</code>.",
            "В замене название возвращают через <code>\\1</code>: <code>r\"\\1=***\"</code>.",
            "Регистр отключает <code>flags=re.IGNORECASE</code> в <code>re.sub</code>.",
        ]},
        "solution": "import re\n\ndef redact(text):\n    return re.sub(r\"(password|token|api_key)=[^&\\s]*\", r\"\\1=***\", text, flags=re.IGNORECASE)",
        "tests": "case('redact(\"GET /login?user=ali&password=qwerty123\")', \"GET /login?user=ali&password=***\")\n"
                 "case('redact(\"token=abc&page=2 api_key=XYZ\")', \"token=***&page=2 api_key=***\", \"Значение кончается на & или пробеле\")\n"
                 "case('redact(\"PASSWORD=Secret\")', \"PASSWORD=***\", \"Регистр не важен: flags=re.IGNORECASE\")\n"
                 "case('redact(\"user=ali&page=2\")', \"user=ali&page=2\", \"Остальные параметры не трогайте\")",
    },
    "safe_filename": {
        "level": "medium",
        "title": {"ru": "Безопасное имя файла"},
        "text": {"ru": "Имя загруженного файла задаёт пользователь, и в нём может прятаться путь вроде <code>../../app.py</code>. Напишите <code>safe_filename(name)</code>: оставьте только часть после последней <code>/</code> или <code>\\</code>, замените каждый символ, кроме латинских букв, цифр, точки, <code>_</code> и <code>-</code>, на <code>_</code>, уберите точки в начале. Если ничего не осталось, верните <code>file</code>."},
        "starter": "import re\n\ndef safe_filename(name):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Разбить по обоим разделителям сразу: <code>re.split(r\"[/\\\\]\", name)[-1]</code>.",
            "Лишние символы заменяет <code>re.sub(r\"[^A-Za-z0-9._-]\", \"_\", name)</code>.",
            "Точки в начале убирает <code>lstrip(\".\")</code>. Пустая строка ложна, поэтому ответ можно записать как <code>name or \"file\"</code>.",
        ]},
        "solution": "import re\n\ndef safe_filename(name):\n    name = re.split(r\"[/\\\\]\", name)[-1]\n    name = re.sub(r\"[^A-Za-z0-9._-]\", \"_\", name)\n    name = name.lstrip(\".\")\n    return name or \"file\"",
        "tests": "WIN = r\"C:\\Users\\aru\\cv.pdf\"\n"
                 "case('safe_filename(\"../../app.py\")', \"app.py\", \"Путь отбрасывается: остаётся часть после последней /\")\n"
                 "case('safe_filename(WIN)', \"cv.pdf\", \"В Windows путь разделяют обратной косой чертой\")\n"
                 "case('safe_filename(\"my photo (1).jpg\")', \"my_photo__1_.jpg\", \"Пробелы и скобки заменяются на _\")\n"
                 "case('safe_filename(\"naïve.txt\")', \"na_ve.txt\", \"Только латиница: ï тоже заменяется\")\n"
                 "case('safe_filename(\".env\")', \"env\", \"Точки в начале убирайте: такие файлы скрытые\")\n"
                 "case('safe_filename(\"..\")', \"file\", \"Если ничего не осталось — file\")",
    },
    "safe_join": {
        "level": "medium",
        "title": {"ru": "Путь не выходит из папки"},
        "text": {"ru": "Сервер отдаёт файлы из папки <code>base</code>, а путь к файлу приходит из адреса. Напишите <code>safe_join(base, path)</code>: соедините их через <code>posixpath.join</code>, нормализуйте <code>posixpath.normpath</code> и верните результат, только если он лежит внутри <code>base</code>. Иначе верните <code>None</code>. <code>base</code> передаётся без косой черты в конце."},
        "starter": "import posixpath\n\ndef safe_join(base, path):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>posixpath.normpath(\"/srv/static/img/../../app.py\")</code> даёт <code>/srv/app.py</code>: все <code>..</code> раскрываются.",
            "Абсолютный <code>path</code> не приклеивается к <code>base</code>, а заменяет его: <code>posixpath.join(\"/srv/static\", \"/etc/passwd\")</code> — это <code>/etc/passwd</code>.",
            "Проверка <code>full.startswith(base)</code> пропустит <code>/srv/static2</code>. Сравнивайте с <code>base + \"/\"</code>.",
        ]},
        "solution": "import posixpath\n\ndef safe_join(base, path):\n    full = posixpath.normpath(posixpath.join(base, path))\n    if full.startswith(base + \"/\"):\n        return full\n    return None",
        "tests": "B = \"/srv/static\"\n"
                 "case('safe_join(B, \"css/site.css\")', \"/srv/static/css/site.css\")\n"
                 "case('safe_join(B, \"img/../css/site.css\")', \"/srv/static/css/site.css\", \"normpath раскрывает .. внутри пути\")\n"
                 "case('safe_join(B, \"../app.py\")', None, \"../ выводит из папки — такой путь не отдают\")\n"
                 "case('safe_join(B, \"/etc/passwd\")', None, \"Абсолютный путь заменяет base целиком\")\n"
                 "case('safe_join(B, \"../static2/key.pem\")', None, \"/srv/static2 начинается с /srv/static, но это другая папка: сравнивайте с base и косой чертой\")",
    },
    "signed": {
        "level": "medium",
        "title": {"ru": "Подписанное значение"},
        "text": {"ru": "Flask хранит сессию в cookie и подписывает её, чтобы её нельзя было подделать. Напишите <code>sign(value, secret)</code>: верните <code>value</code>, точку и подпись — HMAC-SHA256 от <code>value</code> с ключом <code>secret</code> в шестнадцатеричном виде. И <code>unsign(signed, secret)</code>: если подпись верна, верните <code>value</code>, иначе <code>None</code>. В самом <code>value</code> тоже бывают точки."},
        "starter": "import hmac\n\ndef sign(value, secret):\n    # ваш код\n    pass\n\n\ndef unsign(signed, secret):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Подпись: <code>hmac.new(secret.encode(), value.encode(), \"sha256\").hexdigest()</code>. Без ключа такую же не посчитать.",
            "Подпись идёт после последней точки: <code>value, _, signature = signed.rpartition(\".\")</code>.",
            "В <code>unsign</code> посчитайте подпись заново и сравните через <code>hmac.compare_digest</code>.",
        ]},
        "solution": "import hmac\n\n\ndef signature(value, secret):\n    return hmac.new(secret.encode(), value.encode(), \"sha256\").hexdigest()\n\n\ndef sign(value, secret):\n    return value + \".\" + signature(value, secret)\n\n\ndef unsign(signed, secret):\n    value, _, sent = signed.rpartition(\".\")\n    if hmac.compare_digest(sent, signature(value, secret)):\n        return value\n    return None",
        "tests": "S = sign(\"user=7\", \"k3y\")\n"
                 "case('S', \"user=7.b1fc817de3453a5f943f0f0b5e18b4c9a98854fe89ae4a984ae9203903e57a24\")\n"
                 "case('unsign(S, \"k3y\")', \"user=7\")\n"
                 "case('unsign(S.replace(\"user=7\", \"user=1\"), \"k3y\")', None, \"Значение подменили — подпись не сходится\")\n"
                 "case('unsign(S, \"other\")', None, \"С чужим ключом подпись другая\")\n"
                 "case('unsign(sign(\"a.b.c\", \"k3y\"), \"k3y\")', \"a.b.c\", \"Подпись — после последней точки: rpartition\")",
    },
    "login_guard": {
        "level": "medium",
        "title": {"ru": "Защита от перебора паролей"},
        "text": {"ru": "Чтобы пароль не подбирали перебором, после нескольких неудачных попыток вход блокируют. Допишите класс <code>LoginGuard(max_fails)</code>: <code>fail(user)</code> отмечает неудачную попытку, <code>success(user)</code> обнуляет счётчик, <code>is_locked(user)</code> возвращает <code>True</code>, если неудач подряд уже <code>max_fails</code> или больше. У каждого пользователя счётчик свой."},
        "starter": "class LoginGuard:\n    def __init__(self, max_fails=3):\n        self.max_fails = max_fails\n        self.fails = {}\n\n    def fail(self, user):\n        # ваш код\n        pass\n\n    def success(self, user):\n        # ваш код\n        pass\n\n    def is_locked(self, user):\n        # ваш код\n        pass",
        "hints": {"ru": [
            "Счётчики храните в словаре <code>self.fails</code>: пользователь → число неудач подряд.",
            "Прибавить, даже если ключа ещё нет: <code>self.fails[user] = self.fails.get(user, 0) + 1</code>.",
            "Обнулить: <code>self.fails.pop(user, None)</code> — без ошибки, если пользователя там нет.",
        ]},
        "solution": "class LoginGuard:\n    def __init__(self, max_fails=3):\n        self.max_fails = max_fails\n        self.fails = {}\n\n    def fail(self, user):\n        self.fails[user] = self.fails.get(user, 0) + 1\n\n    def success(self, user):\n        self.fails.pop(user, None)\n\n    def is_locked(self, user):\n        return self.fails.get(user, 0) >= self.max_fails",
        "tests": "g = LoginGuard(3)\n"
                 "g.fail(\"ali\")\n"
                 "g.fail(\"ali\")\n"
                 "case('g.is_locked(\"ali\")', False, \"Две неудачи из трёх — ещё можно\")\n"
                 "case('(g.fail(\"ali\"), g.is_locked(\"ali\"))[1]', True, \"Третья неудача блокирует вход\")\n"
                 "case('g.is_locked(\"dana\")', False, \"Счётчик у каждого пользователя свой\")\n"
                 "case('(g.fail(\"dana\"), g.success(\"dana\"), g.fail(\"dana\"), g.fail(\"dana\"), g.is_locked(\"dana\"))[4]', False, \"Успешный вход обнуляет счётчик\")",
    },
    "verify_token": {
        "level": "hard",
        "title": {"ru": "Проверка токена"},
        "text": {"ru": "Токен устроен так: данные в JSON, закодированные URL-безопасным base64 без знаков <code>=</code> в конце, затем точка и подпись — HMAC-SHA256 от этой закодированной части в шестнадцатеричном виде. В данных есть поле <code>exp</code> — время, до которого токен действует. Напишите <code>verify_token(token, secret, now)</code>: верните словарь с данными, если подпись верна и <code>now &lt; exp</code>. Иначе верните <code>None</code>."},
        "starter": "import base64\nimport hmac\nimport json\n\ndef verify_token(token, secret, now):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Сначала проверьте подпись, и только потом разбирайте данные: подделку не нужно даже читать. <code>body, _, sent = token.rpartition(\".\")</code>.",
            "Подпись считается от <code>body</code>, сравнивайте через <code>hmac.compare_digest(sent.encode(), expected.encode())</code>: байты сравниваются без ошибок при любых символах.",
            "<code>base64.urlsafe_b64decode</code> требует длину, кратную 4. Верните отрезанные <code>=</code>: <code>body + \"=\" * (-len(body) % 4)</code>, а результат разберите <code>json.loads</code>.",
        ]},
        "solution": "import base64\nimport hmac\nimport json\n\ndef verify_token(token, secret, now):\n    body, _, sent = token.rpartition(\".\")\n    expected = hmac.new(secret.encode(), body.encode(), \"sha256\").hexdigest()\n    if not hmac.compare_digest(sent.encode(), expected.encode()):\n        return None\n    padded = body + \"=\" * (-len(body) % 4)\n    payload = json.loads(base64.urlsafe_b64decode(padded))\n    if now >= payload[\"exp\"]:\n        return None\n    return payload",
        "tests": "import base64\n"
                 "import hmac\n"
                 "import json\n"
                 "def make(payload, secret):\n"
                 "    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip(\"=\")\n"
                 "    return body + \".\" + hmac.new(secret.encode(), body.encode(), \"sha256\").hexdigest()\n"
                 "T = make({\"user\": 7, \"exp\": 1000}, \"k3y\")\n"
                 "FAKE = make({\"user\": 1, \"exp\": 1000}, \"k3y\").split(\".\")[0] + \".\" + T.split(\".\")[1]\n"
                 "case('verify_token(T, \"k3y\", 999)', {\"user\": 7, \"exp\": 1000})\n"
                 "case('verify_token(T, \"k3y\", 1000)', None, \"Срок вышел: now >= exp\")\n"
                 "case('verify_token(T, \"other\", 999)', None, \"С чужим ключом подпись не сходится\")\n"
                 "case('verify_token(FAKE, \"k3y\", 999)', None, \"Данные подменили, а подпись осталась от старых\")\n"
                 "case('verify_token(\"garbage\", \"k3y\", 999)', None, \"Строка без подписи — None, а не ошибка\")",
    },
    "countdown": {
        "level": "easy",
        "title": {"ru": "Обратный отсчёт"},
        "text": {"ru": "Напишите генератор <code>countdown(n)</code>: он выдаёт числа от <code>n</code> до 1 по одному. Генератор — это функция, в которой есть <code>yield</code>."},
        "starter": "def countdown(n):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>yield n</code> отдаёт значение и ставит функцию на паузу. Следующий запрос продолжит работу со следующей строки.",
            "Цикл: <code>while n &gt; 0:</code>, внутри <code>yield n</code> и <code>n -= 1</code>.",
        ]},
        "solution": "def countdown(n):\n    while n > 0:\n        yield n\n        n -= 1",
        "tests": "case('list(countdown(3))', [3, 2, 1])\n"
                 "case('list(countdown(0))', [])\n"
                 "case('type(countdown(3)).__name__', \"generator\", \"В функции нужен yield — тогда она возвращает генератор\")\n"
                 "case('next(countdown(5))', 5, \"next() берёт у генератора следующее значение\")",
    },
    "clean_lines": {
        "level": "easy",
        "title": {"ru": "Чистые строки"},
        "text": {"ru": "Напишите генератор <code>clean_lines(lines)</code>: у каждой строки уберите пробелы по краям и выдайте её, если она не пустая и не начинается с <code>#</code>."},
        "starter": "def clean_lines(lines):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Обычный цикл <code>for line in lines:</code>, только вместо добавления в список — <code>yield line</code>.",
            "Пустая строка ложна: <code>if line and not line.startswith(\"#\"):</code>.",
        ]},
        "solution": "def clean_lines(lines):\n    for line in lines:\n        line = line.strip()\n        if line and not line.startswith(\"#\"):\n            yield line",
        "tests": "case('list(clean_lines([\"  a = 1 \", \"\", \"# comment\", \"b = 2\"]))', [\"a = 1\", \"b = 2\"])\n"
                 "case('next(clean_lines(iter([\"#x\", \"  \", \" ok \"])))', \"ok\", \"Пробелы по краям убирает strip()\")\n"
                 "case('type(clean_lines([])).__name__', \"generator\", \"Выдавайте строки через yield\")",
    },
    "first_match": {
        "level": "easy",
        "title": {"ru": "Первый подходящий"},
        "text": {"ru": "Напишите <code>first_match(items, predicate, default=None)</code>: верните первый элемент, для которого <code>predicate(элемент)</code> истинно, или <code>default</code>, если такого нет. Элементы после найденного не проверяйте."},
        "starter": "def first_match(items, predicate, default=None):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Выражение-генератор <code>(item for item in items if predicate(item))</code> ничего не считает заранее: элементы проверяются, только когда их просят.",
            "<code>next(генератор, default)</code> берёт первый элемент, а если их нет — возвращает <code>default</code> вместо ошибки.",
        ]},
        "solution": "def first_match(items, predicate, default=None):\n    return next((item for item in items if predicate(item)), default)",
        "tests": "SEEN = []\n"
                 "def big(x):\n"
                 "    SEEN.append(x)\n"
                 "    return x > 10\n"
                 "case('first_match([3, 15, 8, 20], big)', 15)\n"
                 "case('SEEN', [3, 15], \"После найденного элемента остальные не проверяйте\")\n"
                 "case('first_match([1, 2], big, -1)', -1, \"Если ничего не нашлось — default\")\n"
                 "case('first_match([], big)', None)",
    },
    "running_total": {
        "level": "easy",
        "title": {"ru": "Нарастающий итог"},
        "text": {"ru": "Напишите генератор <code>running_total(values)</code>: выдавайте сумму всех чисел от начала до текущего включительно. Из <code>5, 3, -2</code> получается <code>5, 8, 6</code>."},
        "starter": "def running_total(values):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Храните сумму в переменной <code>total = 0</code>, прибавляйте каждое число и выдавайте <code>yield total</code>.",
            "В <code>itertools</code> есть <code>accumulate</code>. Генератором его делает <code>yield from accumulate(values)</code>.",
        ]},
        "solution": "def running_total(values):\n    total = 0\n    for value in values:\n        total += value\n        yield total",
        "tests": "case('list(running_total([5, 3, -2, 10]))', [5, 8, 6, 16])\n"
                 "case('list(running_total([]))', [])\n"
                 "case('list(running_total(x for x in [1, 1, 1]))', [1, 2, 3])\n"
                 "case('type(running_total([])).__name__', \"generator\", \"Выдавайте суммы через yield\")",
    },
    "batches": {
        "level": "medium",
        "title": {"ru": "Порции из потока"},
        "text": {"ru": "Записи приходят потоком, и сколько их, заранее неизвестно. Напишите генератор <code>batches(items, size)</code>: выдавайте списки по <code>size</code> элементов, последний может быть короче. <code>items</code> — любой итерируемый объект, даже очень длинный поток: читайте из него ровно столько, сколько нужно для очередной порции."},
        "starter": "from itertools import islice\n\ndef batches(items, size):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>len()</code> и срезы у потока не работают. Сделайте из него итератор: <code>iterator = iter(items)</code>.",
            "<code>list(islice(iterator, size))</code> забирает следующие <code>size</code> элементов или меньше, если поток кончился.",
            "Пустая порция значит, что поток кончился: тогда <code>return</code>, иначе <code>yield batch</code>.",
        ]},
        "solution": "from itertools import islice\n\ndef batches(items, size):\n    iterator = iter(items)\n    while True:\n        batch = list(islice(iterator, size))\n        if not batch:\n            return\n        yield batch",
        "tests": "from itertools import islice\n"
                 "def stream():\n"
                 "    for i in range(1, 100):\n"
                 "        if i > 7:\n"
                 "            raise RuntimeError(\"read too far\")\n"
                 "        yield i\n"
                 "case('list(batches([1, 2, 3, 4, 5], 2))', [[1, 2], [3, 4], [5]])\n"
                 "case('list(batches([], 3))', [])\n"
                 "case('list(batches(iter(\"abcde\"), 2))', [[\"a\", \"b\"], [\"c\", \"d\"], [\"e\"]], \"У итератора нет срезов: iter() и islice()\")\n"
                 "case('list(islice(batches(stream(), 3), 2))', [[1, 2, 3], [4, 5, 6]], \"Не читайте весь поток сразу: берите по size элементов через islice\")",
    },
    "deltas": {
        "level": "medium",
        "title": {"ru": "Разница с прошлым днём"},
        "text": {"ru": "Есть поток чисел, например посетители сайта по дням. Напишите генератор <code>deltas(values)</code>: выдавайте разницу между каждым числом и предыдущим. <code>values</code> может быть итератором, поэтому индексы не используйте."},
        "starter": "def deltas(values):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>itertools.pairwise(values)</code> выдаёт соседние пары: <code>(a, b)</code>, <code>(b, c)</code>…",
            "Без <code>pairwise</code>: запоминайте предыдущее число в переменной. Первое число берёт <code>next(iterator, None)</code>.",
        ]},
        "solution": "from itertools import pairwise\n\ndef deltas(values):\n    for prev, cur in pairwise(values):\n        yield cur - prev",
        "tests": "case('list(deltas([10, 15, 12, 20]))', [5, -3, 8])\n"
                 "case('list(deltas(iter([7])))', [], \"Из одного числа разницы не получить\")\n"
                 "case('list(deltas(x * x for x in range(5)))', [1, 3, 5, 7], \"values может быть генератором: обращение по индексу не сработает\")\n"
                 "case('type(deltas([])).__name__', \"generator\")",
    },
    "all_items": {
        "level": "medium",
        "title": {"ru": "Все страницы API"},
        "text": {"ru": "API отдаёт товары по страницам: <code>fetch(page)</code> возвращает список товаров страницы <code>page</code> (нумерация с 1) или пустой список, когда страницы кончились. Напишите генератор <code>all_items(fetch)</code>: выдавайте товары по одному, а следующую страницу запрашивайте, только когда товары текущей закончились."},
        "starter": "def all_items(fetch):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Цикл <code>while True:</code> с номером страницы. Пустой ответ — сигнал выйти: <code>return</code>.",
            "<code>yield from items</code> выдаёт все элементы списка по одному.",
            "Генератор ленивый: если у него просят три товара, он не дойдёт до третьей страницы.",
        ]},
        "solution": "def all_items(fetch):\n    page = 1\n    while True:\n        items = fetch(page)\n        if not items:\n            return\n        yield from items\n        page += 1",
        "tests": "from itertools import islice\n"
                 "CALLS = []\n"
                 "def fetch(page):\n"
                 "    CALLS.append(page)\n"
                 "    data = {1: [\"a\", \"b\"], 2: [\"c\", \"d\"], 3: [\"e\"]}\n"
                 "    return data.get(page, [])\n"
                 "case('list(all_items(fetch))', [\"a\", \"b\", \"c\", \"d\", \"e\"])\n"
                 "case('(CALLS.clear(), list(islice(all_items(fetch), 3)), CALLS)[2]', [1, 2], \"Для трёх товаров хватит двух страниц: не запрашивайте лишние\")\n"
                 "case('type(all_items(fetch)).__name__', \"generator\")",
    },
    "merge_streams": {
        "level": "hard",
        "title": {"ru": "Слияние двух потоков"},
        "text": {"ru": "Два потока событий уже отсортированы по возрастанию. Напишите генератор <code>merge(a, b)</code>: выдавайте элементы обоих потоков по возрастанию. Потоки могут быть очень длинными, поэтому читайте их по одному элементу и не собирайте в списки. Равные элементы выдавайте оба."},
        "starter": "def merge(a, b):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Держите по одному текущему элементу из каждого потока: <code>x = next(a, END)</code>, где <code>END = object()</code> — метка конца.",
            "Пока оба не кончились, выдавайте меньший и берите следующий из того же потока.",
            "Когда один поток кончился, остаток другого отдаёт <code>yield from</code>. Готовое решение в стандартной библиотеке — <code>heapq.merge(a, b)</code>.",
        ]},
        "solution": "END = object()\n\ndef merge(a, b):\n    a, b = iter(a), iter(b)\n    x, y = next(a, END), next(b, END)\n    while x is not END and y is not END:\n        if x <= y:\n            yield x\n            x = next(a, END)\n        else:\n            yield y\n            y = next(b, END)\n    if x is not END:\n        yield x\n        yield from a\n    if y is not END:\n        yield y\n        yield from b",
        "tests": "from itertools import islice\n"
                 "def stream(start):\n"
                 "    for i in range(start, 100, 2):\n"
                 "        if i > 12:\n"
                 "            raise RuntimeError(\"read too far\")\n"
                 "        yield i\n"
                 "case('list(merge([1, 4, 9], [2, 3, 10, 11]))', [1, 2, 3, 4, 9, 10, 11])\n"
                 "case('list(merge([], [5, 6]))', [5, 6])\n"
                 "case('list(merge([1, 2], [1, 2]))', [1, 1, 2, 2], \"Равные элементы выдавайте оба\")\n"
                 "case('list(islice(merge(stream(0), stream(1)), 6))', [0, 1, 2, 3, 4, 5], \"Не читайте потоки целиком: берите по одному элементу через next()\")\n"
                 "case('type(merge([], [])).__name__', \"generator\")",
    },
    "walk": {
        "level": "hard",
        "title": {"ru": "Все файлы в папках"},
        "text": {"ru": "Папки хранятся словарём: ключ — имя, значение — <code>None</code> для файла или такой же словарь для папки. Напишите генератор <code>walk(tree, prefix=\"\")</code>: выдавайте пути ко всем файлам через <code>/</code> в порядке ключей."},
        "starter": "def walk(tree, prefix=\"\"):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Для файла выдайте <code>prefix + name</code>. Папка устроена так же, как всё дерево, поэтому генератор может вызвать сам себя.",
            "<code>yield from walk(child, prefix + name + \"/\")</code> выдаёт наружу всё, что выдаёт вложенный генератор.",
        ]},
        "solution": "def walk(tree, prefix=\"\"):\n    for name, child in tree.items():\n        if child is None:\n            yield prefix + name\n        else:\n            yield from walk(child, prefix + name + \"/\")",
        "tests": "TREE = {\n"
                 "    \"src\": {\"app.py\": None, \"static\": {\"site.css\": None, \"logo.png\": None}},\n"
                 "    \"README.md\": None,\n"
                 "    \"empty\": {},\n"
                 "}\n"
                 "case('list(walk(TREE))', [\"src/app.py\", \"src/static/site.css\", \"src/static/logo.png\", \"README.md\"], \"Пустая папка путей не даёт\")\n"
                 "case('list(walk({}))', [])\n"
                 "case('next(walk(TREE))', \"src/app.py\", \"yield from выдаёт наружу значения вложенного генератора\")\n"
                 "case('type(walk(TREE)).__name__', \"generator\")",
    },
    "join_authors": {
        "level": "easy",
        "title": {"ru": "Пост и его автор"},
        "text": {"ru": "В таблице <code>posts</code> у поста есть только <code>user_id</code>, а имя автора лежит в <code>users</code>. Напишите <code>posts_with_authors(db)</code>: верните список пар <code>(title, name)</code> в порядке <code>posts.id</code>."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, views INTEGER);\nINSERT INTO users (name) VALUES ('Ali'), ('Dana'), ('Erlan');\nINSERT INTO posts (user_id, title, views) VALUES\n    (1, 'Flask', 120), (1, 'SQL', 80), (2, 'Django', 200), (2, 'CSS', 15), (1, 'Git', 40);\n\"\"\")\n\ndef posts_with_authors(db):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>JOIN users ON users.id = posts.user_id</code> приклеивает к каждому посту строку его автора.",
            "Когда таблиц несколько, столбцы пишут с именем таблицы: <code>posts.title</code>, <code>users.name</code>.",
            "<code>.fetchall()</code> возвращает список кортежей — как раз нужные пары.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, views INTEGER);\nINSERT INTO users (name) VALUES ('Ali'), ('Dana'), ('Erlan');\nINSERT INTO posts (user_id, title, views) VALUES\n    (1, 'Flask', 120), (1, 'SQL', 80), (2, 'Django', 200), (2, 'CSS', 15), (1, 'Git', 40);\n\"\"\")\n\ndef posts_with_authors(db):\n    return db.execute(\"\"\"\n        SELECT posts.title, users.name\n        FROM posts JOIN users ON users.id = posts.user_id\n        ORDER BY posts.id\n    \"\"\").fetchall()",
        "tests": "case('posts_with_authors(db)', [(\"Flask\", \"Ali\"), (\"SQL\", \"Ali\"), (\"Django\", \"Dana\"), (\"CSS\", \"Dana\"), (\"Git\", \"Ali\")], \"JOIN users ON users.id = posts.user_id, ORDER BY posts.id\")",
    },
    "post_stats": {
        "level": "easy",
        "title": {"ru": "Статистика одним запросом"},
        "text": {"ru": "Напишите <code>stats(db)</code>: одним запросом верните кортеж <code>(число постов, сумма просмотров, среднее число просмотров, максимум просмотров)</code>. Среднее округлите в SQL до одного знака после запятой."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, views INTEGER);\nINSERT INTO users (name) VALUES ('Ali'), ('Dana'), ('Erlan');\nINSERT INTO posts (user_id, title, views) VALUES\n    (1, 'Flask', 120), (1, 'SQL', 80), (2, 'Django', 200), (2, 'CSS', 15), (1, 'Git', 40);\n\"\"\")\n\ndef stats(db):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Агрегатные функции: <code>COUNT(*)</code>, <code>SUM(views)</code>, <code>AVG(views)</code>, <code>MAX(views)</code>. Их можно перечислить в одном <code>SELECT</code>.",
            "Округляет <code>ROUND(AVG(views), 1)</code>. Результат — одна строка: <code>.fetchone()</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, views INTEGER);\nINSERT INTO users (name) VALUES ('Ali'), ('Dana'), ('Erlan');\nINSERT INTO posts (user_id, title, views) VALUES\n    (1, 'Flask', 120), (1, 'SQL', 80), (2, 'Django', 200), (2, 'CSS', 15), (1, 'Git', 40);\n\"\"\")\n\ndef stats(db):\n    return db.execute(\n        \"SELECT COUNT(*), SUM(views), ROUND(AVG(views), 1), MAX(views) FROM posts\"\n    ).fetchone()",
        "tests": "case('stats(db)', (5, 455, 91.0, 200))\n"
                 "db.execute(\"INSERT INTO posts (user_id, title, views) VALUES (3, 'Docker', 0)\")\n"
                 "case('stats(db)', (6, 455, 75.8, 200), \"Среднее округляет ROUND(AVG(views), 1)\")",
    },
    "posts_page": {
        "level": "easy",
        "title": {"ru": "Страница в SQL"},
        "text": {"ru": "Напишите <code>posts_page(db, page, per_page)</code>: верните список заголовков страницы <code>page</code> (нумерация с 1), где посты отсортированы по просмотрам от большего к меньшему. Лишние строки база не должна отдавать вовсе."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, views INTEGER);\nINSERT INTO users (name) VALUES ('Ali'), ('Dana'), ('Erlan');\nINSERT INTO posts (user_id, title, views) VALUES\n    (1, 'Flask', 120), (1, 'SQL', 80), (2, 'Django', 200), (2, 'CSS', 15), (1, 'Git', 40);\n\"\"\")\n\ndef posts_page(db, page, per_page):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>ORDER BY views DESC</code> сортирует по убыванию.",
            "<code>LIMIT ? OFFSET ?</code>: сколько строк взять и сколько пропустить. Для страницы <code>page</code> пропускают <code>(page - 1) * per_page</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, views INTEGER);\nINSERT INTO users (name) VALUES ('Ali'), ('Dana'), ('Erlan');\nINSERT INTO posts (user_id, title, views) VALUES\n    (1, 'Flask', 120), (1, 'SQL', 80), (2, 'Django', 200), (2, 'CSS', 15), (1, 'Git', 40);\n\"\"\")\n\ndef posts_page(db, page, per_page):\n    rows = db.execute(\n        \"SELECT title FROM posts ORDER BY views DESC LIMIT ? OFFSET ?\",\n        (per_page, (page - 1) * per_page),\n    )\n    return [row[0] for row in rows]",
        "tests": "case('posts_page(db, 1, 2)', [\"Django\", \"Flask\"])\n"
                 "case('posts_page(db, 2, 2)', [\"SQL\", \"Git\"], \"Вторая страница пропускает per_page строк: OFFSET\")\n"
                 "case('posts_page(db, 3, 2)', [\"CSS\"], \"На последней странице строк может быть меньше\")\n"
                 "case('posts_page(db, 4, 2)', [])",
    },
    "post_counts": {
        "level": "medium",
        "title": {"ru": "Сколько постов у каждого"},
        "text": {"ru": "Напишите <code>post_counts(db)</code>: верните пары <code>(name, число постов)</code> для всех пользователей в алфавитном порядке имён. Пользователи без постов тоже нужны — с нулём."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, views INTEGER);\nINSERT INTO users (name) VALUES ('Ali'), ('Dana'), ('Erlan');\nINSERT INTO posts (user_id, title, views) VALUES\n    (1, 'Flask', 120), (1, 'SQL', 80), (2, 'Django', 200), (2, 'CSS', 15), (1, 'Git', 40);\n\"\"\")\n\ndef post_counts(db):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>GROUP BY users.id</code> собирает строки каждого пользователя в группу, <code>COUNT</code> считает их.",
            "Обычный <code>JOIN</code> выбросит пользователя без постов. <code>LEFT JOIN posts</code> оставит его, а столбцы поста будут <code>NULL</code>.",
            "<code>COUNT(*)</code> посчитает и такую пустую строку. <code>COUNT(posts.id)</code> пропускает <code>NULL</code> и даёт 0.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, views INTEGER);\nINSERT INTO users (name) VALUES ('Ali'), ('Dana'), ('Erlan');\nINSERT INTO posts (user_id, title, views) VALUES\n    (1, 'Flask', 120), (1, 'SQL', 80), (2, 'Django', 200), (2, 'CSS', 15), (1, 'Git', 40);\n\"\"\")\n\ndef post_counts(db):\n    return db.execute(\"\"\"\n        SELECT users.name, COUNT(posts.id)\n        FROM users LEFT JOIN posts ON posts.user_id = users.id\n        GROUP BY users.id\n        ORDER BY users.name\n    \"\"\").fetchall()",
        "tests": "case('post_counts(db)', [(\"Ali\", 3), (\"Dana\", 2), (\"Erlan\", 0)], \"Erlan без постов тоже в списке: LEFT JOIN и COUNT(posts.id)\")",
    },
    "top_authors": {
        "level": "medium",
        "title": {"ru": "Популярные авторы"},
        "text": {"ru": "Напишите <code>top_authors(db, min_views)</code>: верните пары <code>(name, сумма просмотров)</code> для авторов, у которых в сумме не меньше <code>min_views</code> просмотров, от большей суммы к меньшей. Отбирать должна база."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, views INTEGER);\nINSERT INTO users (name) VALUES ('Ali'), ('Dana'), ('Erlan');\nINSERT INTO posts (user_id, title, views) VALUES\n    (1, 'Flask', 120), (1, 'SQL', 80), (2, 'Django', 200), (2, 'CSS', 15), (1, 'Git', 40);\n\"\"\")\n\ndef top_authors(db, min_views):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Сумма по автору: <code>SUM(posts.views)</code> с <code>GROUP BY users.id</code>.",
            "<code>WHERE</code> отбирает строки до группировки, а <code>HAVING</code> — группы после: <code>HAVING SUM(posts.views) &gt;= ?</code>.",
            "Порядок: <code>ORDER BY SUM(posts.views) DESC</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, views INTEGER);\nINSERT INTO users (name) VALUES ('Ali'), ('Dana'), ('Erlan');\nINSERT INTO posts (user_id, title, views) VALUES\n    (1, 'Flask', 120), (1, 'SQL', 80), (2, 'Django', 200), (2, 'CSS', 15), (1, 'Git', 40);\n\"\"\")\n\ndef top_authors(db, min_views):\n    return db.execute(\"\"\"\n        SELECT users.name, SUM(posts.views)\n        FROM users JOIN posts ON posts.user_id = users.id\n        GROUP BY users.id\n        HAVING SUM(posts.views) >= ?\n        ORDER BY SUM(posts.views) DESC\n    \"\"\", (min_views,)).fetchall()",
        "tests": "case('top_authors(db, 100)', [(\"Ali\", 240), (\"Dana\", 215)], \"Сумма просмотров по автору: SUM и GROUP BY\")\n"
                 "case('top_authors(db, 220)', [(\"Ali\", 240)], \"Группы отбирает HAVING\")\n"
                 "case('top_authors(db, 1000)', [])",
    },
    "upsert": {
        "level": "medium",
        "title": {"ru": "Добавить или обновить"},
        "text": {"ru": "В таблице <code>settings</code> ключ <code>key</code> уникален. Напишите <code>set_setting(db, key, value)</code>: если ключа нет, добавьте строку, если есть — замените значение. Сделайте это одним запросом."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT);\nINSERT INTO settings VALUES ('theme', 'light');\n\"\"\")\n\ndef set_setting(db, key, value):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Обычный <code>INSERT</code> для существующего ключа даст <code>IntegrityError</code>: ключ — <code>PRIMARY KEY</code>.",
            "<code>INSERT ... ON CONFLICT(key) DO UPDATE SET value = excluded.value</code>: при конфликте строка обновляется. <code>excluded</code> — значения, которые пытались вставить.",
            "Не забудьте <code>db.commit()</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT);\nINSERT INTO settings VALUES ('theme', 'light');\n\"\"\")\n\ndef set_setting(db, key, value):\n    db.execute(\n        \"INSERT INTO settings (key, value) VALUES (?, ?) \"\n        \"ON CONFLICT(key) DO UPDATE SET value = excluded.value\",\n        (key, value),\n    )\n    db.commit()",
        "tests": "def value(key):\n"
                 "    row = db.execute(\"SELECT value FROM settings WHERE key = ?\", (key,)).fetchone()\n"
                 "    return row[0] if row else None\n"
                 "case('(set_setting(db, \"lang\", \"kk\"), value(\"lang\"))[1]', \"kk\", \"Нового ключа ещё нет — строку добавляют\")\n"
                 "case('(set_setting(db, \"theme\", \"dark\"), value(\"theme\"))[1]', \"dark\", \"Ключ уже есть — значение заменяют: ON CONFLICT(key) DO UPDATE\")\n"
                 "case('db.execute(\"SELECT COUNT(*) FROM settings\").fetchone()', (2,), \"Каждый ключ в таблице один раз\")",
    },
    "add_posts": {
        "level": "medium",
        "title": {"ru": "Всё или ничего"},
        "text": {"ru": "Напишите <code>add_posts(db, user_id, titles)</code>: добавьте пост на каждый заголовок и верните, сколько добавлено. Таблица не принимает пустой заголовок (<code>CHECK</code>). Если база отклонит хоть одну строку, не должна сохраниться ни одна, а ошибка должна уйти дальше."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT CHECK (title <> ''));\nINSERT INTO posts (user_id, title) VALUES (1, 'Flask'), (1, 'SQL'), (2, 'Django');\n\"\"\")\n\ndef add_posts(db, user_id, titles):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Транзакция — группа изменений, которая применяется целиком или отменяется целиком.",
            "<code>with db:</code> открывает транзакцию: если блок закончился без ошибки, делает <code>commit</code>, если с ошибкой — <code>rollback</code> и пропускает ошибку дальше.",
            "Внутри — <code>db.executemany(\"INSERT ...\", [(user_id, title) for title in titles])</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT CHECK (title <> ''));\nINSERT INTO posts (user_id, title) VALUES (1, 'Flask'), (1, 'SQL'), (2, 'Django');\n\"\"\")\n\ndef add_posts(db, user_id, titles):\n    with db:\n        db.executemany(\n            \"INSERT INTO posts (user_id, title) VALUES (?, ?)\",\n            [(user_id, title) for title in titles],\n        )\n    return len(titles)",
        "tests": "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "case('raises(lambda: add_posts(db, 3, [\"A\", \"\", \"B\"]))', \"IntegrityError\", \"Пустой заголовок отклоняет база, ошибка уходит дальше\")\n"
                 "case('db.execute(\"SELECT COUNT(*) FROM posts\").fetchone()', (3,), \"После ошибки не должно остаться ни одной новой строки: with db:\")\n"
                 "case('add_posts(db, 3, [\"Docker\", \"Linux\"])', 2)\n"
                 "case('db.execute(\"SELECT title FROM posts WHERE user_id = 3 ORDER BY id\").fetchall()', [(\"Docker\",), (\"Linux\",)])",
    },
    "by_tag": {
        "level": "medium",
        "title": {"ru": "Посты по тегу"},
        "text": {"ru": "У поста может быть много тегов, у тега — много постов. Связи лежат в таблице <code>post_tags</code> (<code>post_id</code>, <code>tag_id</code>). Напишите <code>posts_by_tag(db, tag)</code>: верните заголовки постов с тегом по имени <code>tag</code> в порядке <code>posts.id</code>."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE posts (id INTEGER PRIMARY KEY, title TEXT);\nCREATE TABLE tags (id INTEGER PRIMARY KEY, name TEXT UNIQUE);\nCREATE TABLE post_tags (post_id INTEGER, tag_id INTEGER);\nINSERT INTO posts (title) VALUES ('Flask'), ('Django'), ('FastAPI'), ('CSS');\nINSERT INTO tags (name) VALUES ('python'), ('web'), ('api'), ('design');\nINSERT INTO post_tags VALUES (1, 1), (1, 2), (2, 1), (2, 2), (3, 1), (3, 3), (3, 2), (4, 2), (4, 4);\n\"\"\")\n\ndef posts_by_tag(db, tag):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Нужны три таблицы: <code>posts JOIN post_tags ON post_tags.post_id = posts.id JOIN tags ON tags.id = post_tags.tag_id</code>.",
            "Имя тега передайте параметром: <code>WHERE tags.name = ?</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE posts (id INTEGER PRIMARY KEY, title TEXT);\nCREATE TABLE tags (id INTEGER PRIMARY KEY, name TEXT UNIQUE);\nCREATE TABLE post_tags (post_id INTEGER, tag_id INTEGER);\nINSERT INTO posts (title) VALUES ('Flask'), ('Django'), ('FastAPI'), ('CSS');\nINSERT INTO tags (name) VALUES ('python'), ('web'), ('api'), ('design');\nINSERT INTO post_tags VALUES (1, 1), (1, 2), (2, 1), (2, 2), (3, 1), (3, 3), (3, 2), (4, 2), (4, 4);\n\"\"\")\n\ndef posts_by_tag(db, tag):\n    rows = db.execute(\"\"\"\n        SELECT posts.title\n        FROM posts\n        JOIN post_tags ON post_tags.post_id = posts.id\n        JOIN tags ON tags.id = post_tags.tag_id\n        WHERE tags.name = ?\n        ORDER BY posts.id\n    \"\"\", (tag,))\n    return [row[0] for row in rows]",
        "tests": "Q = \"it's\"\n"
                 "case('posts_by_tag(db, \"python\")', [\"Flask\", \"Django\", \"FastAPI\"])\n"
                 "case('posts_by_tag(db, \"design\")', [\"CSS\"])\n"
                 "case('posts_by_tag(db, \"rust\")', [])\n"
                 "case('posts_by_tag(db, Q)', [], \"Имя тега передавайте через ?, тогда кавычка не сломает запрос\")",
    },
    "related": {
        "level": "hard",
        "title": {"ru": "Похожие посты"},
        "text": {"ru": "Под постом показывают похожие. Напишите <code>related(db, post_id)</code>: верните заголовки других постов, у которых есть хотя бы один общий тег с постом <code>post_id</code>. Сначала те, у кого общих тегов больше; при равенстве — по <code>id</code>."},
        "starter": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE posts (id INTEGER PRIMARY KEY, title TEXT);\nCREATE TABLE tags (id INTEGER PRIMARY KEY, name TEXT UNIQUE);\nCREATE TABLE post_tags (post_id INTEGER, tag_id INTEGER);\nINSERT INTO posts (title) VALUES ('Flask'), ('Django'), ('FastAPI'), ('CSS');\nINSERT INTO tags (name) VALUES ('python'), ('web'), ('api'), ('design');\nINSERT INTO post_tags VALUES (1, 1), (1, 2), (2, 1), (2, 2), (3, 1), (3, 3), (3, 2), (4, 2), (4, 4);\n\"\"\")\n\ndef related(db, post_id):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Таблицу можно соединить саму с собой, дав ей два имени: <code>post_tags AS a JOIN post_tags AS b ON b.tag_id = a.tag_id</code>. Пара строк — это два поста с одним тегом.",
            "<code>a.post_id = ?</code> — наш пост, <code>b.post_id != a.post_id</code> — другие.",
            "<code>GROUP BY b.post_id</code> и <code>COUNT(*)</code> дают число общих тегов. Порядок: <code>ORDER BY COUNT(*) DESC, b.post_id</code>.",
        ]},
        "solution": "import sqlite3\n\ndb = sqlite3.connect(\":memory:\")\ndb.executescript(\"\"\"\nCREATE TABLE posts (id INTEGER PRIMARY KEY, title TEXT);\nCREATE TABLE tags (id INTEGER PRIMARY KEY, name TEXT UNIQUE);\nCREATE TABLE post_tags (post_id INTEGER, tag_id INTEGER);\nINSERT INTO posts (title) VALUES ('Flask'), ('Django'), ('FastAPI'), ('CSS');\nINSERT INTO tags (name) VALUES ('python'), ('web'), ('api'), ('design');\nINSERT INTO post_tags VALUES (1, 1), (1, 2), (2, 1), (2, 2), (3, 1), (3, 3), (3, 2), (4, 2), (4, 4);\n\"\"\")\n\ndef related(db, post_id):\n    rows = db.execute(\"\"\"\n        SELECT posts.title\n        FROM post_tags AS a\n        JOIN post_tags AS b ON b.tag_id = a.tag_id AND b.post_id != a.post_id\n        JOIN posts ON posts.id = b.post_id\n        WHERE a.post_id = ?\n        GROUP BY b.post_id\n        ORDER BY COUNT(*) DESC, b.post_id\n    \"\"\", (post_id,))\n    return [row[0] for row in rows]",
        "tests": "case('related(db, 1)', [\"Django\", \"FastAPI\", \"CSS\"], \"Django и FastAPI делят с Flask два тега, CSS — один\")\n"
                 "case('related(db, 3)', [\"Flask\", \"Django\", \"CSS\"])\n"
                 "case('related(db, 4)', [\"Flask\", \"Django\", \"FastAPI\"], \"При равном числе общих тегов — по id\")\n"
                 "case('related(db, 99)', [])",
    },
    "is_weekend": {
        "level": "easy",
        "title": {"ru": "Выходной или нет"},
        "text": {"ru": "Напишите <code>is_weekend(text)</code>: дата приходит строкой <code>ГГГГ-ММ-ДД</code>. Верните <code>True</code>, если это суббота или воскресенье."},
        "starter": "from datetime import date\n\ndef is_weekend(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>date.fromisoformat(\"2026-12-04\")</code> превращает строку в дату.",
            "<code>.weekday()</code> даёт номер дня недели: понедельник — 0, суббота — 5, воскресенье — 6.",
        ]},
        "solution": "from datetime import date\n\ndef is_weekend(text):\n    return date.fromisoformat(text).weekday() >= 5",
        "tests": "case('is_weekend(\"2026-12-05\")', True, \"5 декабря 2026 года — суббота\")\n"
                 "case('is_weekend(\"2026-12-06\")', True)\n"
                 "case('is_weekend(\"2026-12-07\")', False)\n"
                 "case('is_weekend(\"2026-12-04\")', False, \"Пятница — ещё рабочий день\")",
    },
    "human_date": {
        "level": "easy",
        "title": {"ru": "Дата для людей"},
        "text": {"ru": "Напишите <code>human_date(dt)</code>: превратите объект <code>datetime</code> в строку вида <code>04.12.2026 09:05</code> — день, месяц и год через точку, затем часы и минуты, всё с ведущими нулями."},
        "starter": "from datetime import datetime\n\ndef human_date(dt):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>dt.strftime(шаблон)</code> собирает строку по шаблону.",
            "<code>%d</code> — день, <code>%m</code> — месяц, <code>%Y</code> — год из четырёх цифр, <code>%H</code> — часы, <code>%M</code> — минуты. Все с ведущим нулём.",
        ]},
        "solution": "from datetime import datetime\n\ndef human_date(dt):\n    return dt.strftime(\"%d.%m.%Y %H:%M\")",
        "tests": "from datetime import datetime\n"
                 "case('human_date(datetime(2026, 12, 4, 9, 5))', \"04.12.2026 09:05\", \"Ведущие нули: %d, %m, %H, %M\")\n"
                 "case('human_date(datetime(2027, 1, 31, 23, 59))', \"31.01.2027 23:59\")",
    },
    "duration": {
        "level": "easy",
        "title": {"ru": "Длительность видео"},
        "text": {"ru": "Напишите <code>format_duration(seconds)</code>: превратите число секунд в строку <code>Ч:ММ:СС</code>. Минуты и секунды — всегда двумя цифрами, часы — как есть."},
        "starter": "def format_duration(seconds):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>divmod(a, b)</code> возвращает сразу частное и остаток: <code>minutes, seconds = divmod(seconds, 60)</code>.",
            "Так же из минут получаются часы. Две цифры с нулём даёт f-строка: <code>f\"{minutes:02}\"</code>.",
        ]},
        "solution": "def format_duration(seconds):\n    minutes, seconds = divmod(seconds, 60)\n    hours, minutes = divmod(minutes, 60)\n    return f\"{hours}:{minutes:02}:{seconds:02}\"",
        "tests": "case('format_duration(3723)', \"1:02:03\")\n"
                 "case('format_duration(59)', \"0:00:59\", \"Меньше минуты: часы и минуты — нули\")\n"
                 "case('format_duration(36000)', \"10:00:00\", \"Часы могут быть двузначными\")",
    },
    "age": {
        "level": "medium",
        "title": {"ru": "Полных лет"},
        "text": {"ru": "Напишите <code>age(birth, today)</code>: обе даты — объекты <code>date</code>. Верните, сколько полных лет исполнилось человеку на дату <code>today</code>."},
        "starter": "from datetime import date\n\ndef age(birth, today):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Деление дней на 365 ошибается: в году бывает 366 дней.",
            "Начните с разницы лет: <code>today.year - birth.year</code>. Если день рождения в этом году ещё не наступил, вычтите 1.",
            "«Ещё не наступил» — это <code>(today.month, today.day) &lt; (birth.month, birth.day)</code>: кортежи сравниваются по порядку.",
        ]},
        "solution": "from datetime import date\n\ndef age(birth, today):\n    years = today.year - birth.year\n    if (today.month, today.day) < (birth.month, birth.day):\n        years -= 1\n    return years",
        "tests": "from datetime import date\n"
                 "case('age(date(2007, 3, 15), date(2026, 12, 4))', 19)\n"
                 "case('age(date(2007, 12, 5), date(2026, 12, 4))', 18, \"День рождения в этом году ещё не наступил\")\n"
                 "case('age(date(2007, 12, 4), date(2026, 12, 4))', 19, \"В день рождения год уже прибавился\")\n"
                 "case('age(date(2008, 2, 29), date(2026, 2, 28))', 17, \"Родился 29 февраля: 28 февраля день рождения ещё не наступил\")\n"
                 "case('age(date(2008, 2, 29), date(2026, 3, 1))', 18)",
    },
    "time_ago": {
        "level": "medium",
        "title": {"ru": "Сколько времени назад"},
        "text": {"ru": "Под комментарием пишут, когда он оставлен. Напишите <code>time_ago(then, now)</code>: если прошло меньше минуты, верните <code>now</code>, меньше часа — минуты (<code>5m</code>), меньше суток — часы (<code>3h</code>), иначе — дни (<code>2d</code>). Числа округляйте вниз."},
        "starter": "from datetime import datetime\n\ndef time_ago(then, now):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Разность двух <code>datetime</code> — объект <code>timedelta</code>.",
            "<code>.seconds</code> у <code>timedelta</code> — только секунды внутри последних суток, дни туда не входят. Всё время целиком даёт <code>.total_seconds()</code>.",
            "Целая часть: <code>int(seconds // 60)</code>, <code>int(seconds // 3600)</code>, <code>int(seconds // 86400)</code>.",
        ]},
        "solution": "from datetime import datetime\n\ndef time_ago(then, now):\n    seconds = (now - then).total_seconds()\n    if seconds < 60:\n        return \"now\"\n    if seconds < 3600:\n        return f\"{int(seconds // 60)}m\"\n    if seconds < 86400:\n        return f\"{int(seconds // 3600)}h\"\n    return f\"{int(seconds // 86400)}d\"",
        "tests": "from datetime import datetime\n"
                 "NOW = datetime(2026, 12, 4, 12, 0)\n"
                 "case('time_ago(datetime(2026, 12, 4, 11, 59, 30), NOW)', \"now\")\n"
                 "case('time_ago(datetime(2026, 12, 4, 11, 55), NOW)', \"5m\")\n"
                 "case('time_ago(datetime(2026, 12, 4, 9, 1), NOW)', \"2h\", \"2 часа 59 минут — это ещё 2h: округляйте вниз\")\n"
                 "case('time_ago(datetime(2026, 12, 3, 12, 0, 1), NOW)', \"23h\", \"Меньше суток — ещё часы\")\n"
                 "case('time_ago(datetime(2026, 12, 1, 12, 0), NOW)', \"3d\", \"Дни не входят в .seconds: берите .total_seconds()\")",
    },
    "to_local": {
        "level": "medium",
        "title": {"ru": "Время в другом поясе"},
        "text": {"ru": "Сервер хранит время с часовым поясом, например <code>2026-12-04T18:30:00+00:00</code>. Напишите <code>to_local(text, offset_hours)</code>: переведите это время в пояс со сдвигом <code>offset_hours</code> часов от UTC и верните строку в том же формате."},
        "starter": "from datetime import datetime, timedelta, timezone\n\ndef to_local(text, offset_hours):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>datetime.fromisoformat(text)</code> читает строку вместе с поясом.",
            "Пояс со сдвигом: <code>timezone(timedelta(hours=offset_hours))</code>. Перевод — <code>dt.astimezone(пояс)</code>: момент времени тот же, меняются часы и сдвиг.",
            "Обратно в строку — <code>.isoformat()</code>.",
        ]},
        "solution": "from datetime import datetime, timedelta, timezone\n\ndef to_local(text, offset_hours):\n    zone = timezone(timedelta(hours=offset_hours))\n    return datetime.fromisoformat(text).astimezone(zone).isoformat()",
        "tests": "case('to_local(\"2026-12-04T18:30:00+00:00\", 5)', \"2026-12-04T23:30:00+05:00\")\n"
                 "case('to_local(\"2026-12-04T22:00:00+00:00\", 5)', \"2026-12-05T03:00:00+05:00\", \"Вместе со временем может смениться и дата\")\n"
                 "case('to_local(\"2026-12-04T10:00:00+05:00\", 0)', \"2026-12-04T05:00:00+00:00\")\n"
                 "case('to_local(\"2026-12-04T23:30:00+05:00\", -5)', \"2026-12-04T13:30:00-05:00\", \"Сдвиг бывает отрицательным\")",
    },
    "month_end": {
        "level": "medium",
        "title": {"ru": "Последний день месяца"},
        "text": {"ru": "Счёт выставляют в последний день месяца. Напишите <code>month_end(d)</code>: для даты <code>d</code> верните дату последнего дня её месяца."},
        "starter": "from datetime import date\n\ndef month_end(d):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>calendar.monthrange(year, month)</code> возвращает пару: день недели первого числа и число дней в месяце.",
            "Дату с другим днём делает <code>d.replace(day=...)</code>.",
            "Без <code>calendar</code>: возьмите первое число следующего месяца и вычтите <code>timedelta(days=1)</code>. Не забудьте про декабрь.",
        ]},
        "solution": "import calendar\nfrom datetime import date\n\ndef month_end(d):\n    days = calendar.monthrange(d.year, d.month)[1]\n    return d.replace(day=days)",
        "tests": "from datetime import date\n"
                 "case('month_end(date(2026, 2, 10))', date(2026, 2, 28))\n"
                 "case('month_end(date(2028, 2, 1))', date(2028, 2, 29), \"2028 год високосный\")\n"
                 "case('month_end(date(2026, 12, 4))', date(2026, 12, 31), \"Декабрь: следующий месяц уже в другом году\")\n"
                 "case('month_end(date(2026, 4, 30))', date(2026, 4, 30))",
    },
    "add_workdays": {
        "level": "medium",
        "title": {"ru": "Срок в рабочих днях"},
        "text": {"ru": "Доставка занимает <code>n</code> рабочих дней. Напишите <code>add_workdays(start, n)</code>: верните дату, которая наступит через <code>n</code> рабочих дней после <code>start</code>. Суббота и воскресенье не считаются. При <code>n = 0</code> верните <code>start</code>."},
        "starter": "from datetime import date, timedelta\n\ndef add_workdays(start, n):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Идите по одному дню: <code>day += timedelta(days=1)</code>.",
            "Считайте только дни, у которых <code>day.weekday() &lt; 5</code>. Остановитесь, когда насчитали <code>n</code>.",
        ]},
        "solution": "from datetime import date, timedelta\n\ndef add_workdays(start, n):\n    day = start\n    while n > 0:\n        day += timedelta(days=1)\n        if day.weekday() < 5:\n            n -= 1\n    return day",
        "tests": "from datetime import date\n"
                 "case('add_workdays(date(2026, 12, 2), 2)', date(2026, 12, 4))\n"
                 "case('add_workdays(date(2026, 12, 4), 1)', date(2026, 12, 7), \"Из пятницы через один рабочий день — понедельник\")\n"
                 "case('add_workdays(date(2026, 12, 4), 5)', date(2026, 12, 11))\n"
                 "case('add_workdays(date(2026, 12, 5), 1)', date(2026, 12, 7), \"Из субботы — тоже понедельник\")\n"
                 "case('add_workdays(date(2026, 12, 4), 0)', date(2026, 12, 4))",
    },
    "free_slots": {
        "level": "hard",
        "title": {"ru": "Свободное время в календаре"},
        "text": {"ru": "Встречи заданы парами <code>(начало, конец)</code> в виде строк <code>ЧЧ:ММ</code> с ведущим нулём, поэтому их можно сравнивать как строки. Встречи могут идти в любом порядке и пересекаться. Напишите <code>free_slots(busy, start=\"09:00\", end=\"18:00\")</code>: верните свободные промежутки рабочего дня от <code>start</code> до <code>end</code> списком пар по порядку."},
        "starter": "def free_slots(busy, start=\"09:00\", end=\"18:00\"):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Сначала отсортируйте встречи: <code>sorted(busy)</code> — по началу.",
            "Храните <code>current</code> — момент, до которого день уже занят или разобран. Если встреча начинается позже <code>current</code>, между ними — свободный промежуток.",
            "После встречи <code>current = max(current, конец встречи)</code>: встреча внутри другой не должна отодвигать конец назад.",
            "Не выходите за <code>end</code>: промежуток обрезает <code>min(начало встречи, end)</code>, а после цикла добавьте остаток дня, если он есть.",
        ]},
        "solution": "def free_slots(busy, start=\"09:00\", end=\"18:00\"):\n    slots = []\n    current = start\n    for meeting_start, meeting_end in sorted(busy):\n        if current >= end:\n            break\n        if meeting_start > current:\n            slots.append((current, min(meeting_start, end)))\n        current = max(current, meeting_end)\n    if current < end:\n        slots.append((current, end))\n    return slots",
        "tests": "case('free_slots([(\"10:00\", \"11:00\"), (\"13:00\", \"14:30\")])', [(\"09:00\", \"10:00\"), (\"11:00\", \"13:00\"), (\"14:30\", \"18:00\")])\n"
                 "case('free_slots([(\"13:00\", \"14:00\"), (\"09:00\", \"12:00\")])', [(\"12:00\", \"13:00\"), (\"14:00\", \"18:00\")], \"Встречи приходят в любом порядке: сначала sorted()\")\n"
                 "case('free_slots([(\"10:00\", \"12:00\"), (\"11:00\", \"13:00\")])', [(\"09:00\", \"10:00\"), (\"13:00\", \"18:00\")], \"Встречи могут пересекаться\")\n"
                 "case('free_slots([(\"10:00\", \"15:00\"), (\"11:00\", \"12:00\")])', [(\"09:00\", \"10:00\"), (\"15:00\", \"18:00\")], \"Встреча внутри другой не отодвигает конец назад: max()\")\n"
                 "case('free_slots([(\"08:00\", \"09:30\"), (\"17:00\", \"19:00\")])', [(\"09:30\", \"17:00\")], \"Время до start и после end не считается\")\n"
                 "case('free_slots([])', [(\"09:00\", \"18:00\")])\n"
                 "case('free_slots([(\"09:00\", \"18:00\")])', [])",
    },
    "sum_prices": {
        "level": "easy",
        "title": {"ru": "Сколько угодно цен"},
        "text": {"ru": "Напишите <code>total_price(*prices, discount=0)</code>: сложите все переданные цены и примените скидку <code>discount</code> в процентах. Результат округлите вниз до целого. Скидку передают только по имени."},
        "starter": "def total_price(*prices, discount=0):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>*prices</code> собирает все позиционные аргументы в кортеж. Сумма — <code>sum(prices)</code>.",
            "Параметр после <code>*prices</code> можно передать только по имени: <code>total_price(1000, discount=10)</code>.",
            "Скидка и округление вниз в целых числах: <code>sum(prices) * (100 - discount) // 100</code>.",
        ]},
        "solution": "def total_price(*prices, discount=0):\n    return sum(prices) * (100 - discount) // 100",
        "tests": "case('total_price(1000, 2500)', 3500)\n"
                 "case('total_price()', 0, \"Без цен сумма — 0\")\n"
                 "case('total_price(1000, 1000, discount=10)', 1800)\n"
                 "case('total_price(1000, 10)', 1010, \"Всё, что передано без имени, — цены\")\n"
                 "case('total_price(999, discount=50)', 499, \"Округляйте вниз: //\")",
    },
    "make_price": {
        "level": "easy",
        "title": {"ru": "Функция с памятью"},
        "text": {"ru": "Напишите <code>make_price(currency)</code>: она возвращает новую функцию. Новая функция принимает сумму и возвращает строку <code>сумма валюта</code>, например <code>4500 ₸</code>."},
        "starter": "def make_price(currency):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Функцию можно объявить внутри другой функции и вернуть: <code>return show</code> — без скобок.",
            "Внутренняя функция видит <code>currency</code> внешней и помнит её даже после того, как <code>make_price</code> закончила работу. Это и есть замыкание.",
        ]},
        "solution": "def make_price(currency):\n    def show(amount):\n        return f\"{amount} {currency}\"\n    return show",
        "tests": "tenge = make_price(\"₸\")\n"
                 "usd = make_price(\"$\")\n"
                 "case('tenge(4500)', \"4500 ₸\")\n"
                 "case('usd(10)', \"10 $\")\n"
                 "case('tenge(1)', \"1 ₸\", \"Каждая функция помнит свою валюту\")\n"
                 "case('callable(make_price(\"€\"))', True, \"make_price возвращает функцию\")",
    },
    "default_arg": {
        "level": "easy",
        "title": {"ru": "Найдите ошибку: список по умолчанию"},
        "text": {"ru": "Если список не передали, <code>add_tag(tag, tags)</code> должна вернуть новый список с одним тегом. Но второй вызов без списка почему-то возвращает уже два тега. Исправьте функцию."},
        "starter": "def add_tag(tag, tags=[]):\n    tags.append(tag)\n    return tags",
        "hints": {"ru": [
            "Значение по умолчанию вычисляется один раз, когда Python читает <code>def</code>. Все вызовы получают один и тот же список.",
            "Обычное решение: <code>tags=None</code>, а внутри <code>if tags is None: tags = []</code>.",
        ]},
        "solution": "def add_tag(tag, tags=None):\n    if tags is None:\n        tags = []\n    tags.append(tag)\n    return tags",
        "tests": "case('add_tag(\"python\")', [\"python\"])\n"
                 "case('add_tag(\"web\")', [\"web\"], \"Список по умолчанию создаётся один раз и общий для всех вызовов: используйте tags=None\")\n"
                 "case('add_tag(\"css\", [\"html\"])', [\"html\", \"css\"])",
    },
    "shortcuts": {
        "level": "easy",
        "title": {"ru": "Готовые настройки: partial"},
        "text": {"ru": "Есть функция <code>response(body, status=200, content_type=\"text/html\")</code>. Сделайте через <code>functools.partial</code> две её версии: <code>json_response</code> с <code>content_type=\"application/json\"</code> и <code>not_found</code> со <code>status=404</code>. Остальные аргументы они принимают как обычно."},
        "starter": "from functools import partial\n\n\ndef response(body, status=200, content_type=\"text/html\"):\n    return body, status, content_type\n\n\n# json_response = ...\n# not_found = ...",
        "hints": {"ru": [
            "<code>partial(функция, имя=значение)</code> возвращает новую функцию, в которой этот аргумент уже задан.",
            "<code>json_response = partial(response, content_type=\"application/json\")</code>. Так же делается <code>not_found</code>.",
        ]},
        "solution": "from functools import partial\n\n\ndef response(body, status=200, content_type=\"text/html\"):\n    return body, status, content_type\n\n\njson_response = partial(response, content_type=\"application/json\")\nnot_found = partial(response, status=404)",
        "tests": "case('json_response(\"{}\")', (\"{}\", 200, \"application/json\"))\n"
                 "case('json_response(\"[]\", status=201)', (\"[]\", 201, \"application/json\"), \"Остальные аргументы передаются как обычно\")\n"
                 "case('not_found(\"missing\")', (\"missing\", 404, \"text/html\"))\n"
                 "case('type(json_response).__name__', \"partial\", \"Сделайте её через functools.partial\")",
    },
    "make_counter": {
        "level": "medium",
        "title": {"ru": "Счётчик-замыкание"},
        "text": {"ru": "Напишите <code>make_counter()</code>: она возвращает функцию, которая при каждом вызове возвращает следующее число: 1, 2, 3… У каждого созданного счётчика свой отсчёт."},
        "starter": "def make_counter():\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Число храните в переменной внешней функции: <code>count = 0</code>.",
            "Внутренняя функция может читать <code>count</code>, но чтобы изменить его, нужно объявить <code>nonlocal count</code>. Без этого <code>count += 1</code> даст <code>UnboundLocalError</code>.",
        ]},
        "solution": "def make_counter():\n    count = 0\n    def next_value():\n        nonlocal count\n        count += 1\n        return count\n    return next_value",
        "tests": "a = make_counter()\n"
                 "b = make_counter()\n"
                 "case('[a(), a(), a()]', [1, 2, 3])\n"
                 "case('b()', 1, \"У каждого счётчика своё число\")\n"
                 "case('a()', 4)",
    },
    "html_tag": {
        "level": "medium",
        "title": {"ru": "HTML-тег из аргументов"},
        "text": {"ru": "Напишите <code>html_tag(name, text, **attrs)</code>: верните тег <code>name</code> с текстом <code>text</code> и атрибутами из <code>attrs</code> в том порядке, в каком их передали. Подчёркивание в конце имени убирайте: <code>class_</code> становится <code>class</code>. Атрибут со значением <code>True</code> пишется без значения, с <code>False</code> или <code>None</code> — не пишется вовсе. Текст и значения атрибутов экранируйте через <code>html.escape</code>."},
        "starter": "import html\n\ndef html_tag(name, text, **attrs):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>**attrs</code> собирает именованные аргументы в словарь. Порядок ключей — порядок передачи.",
            "<code>class</code> — слово Python, его нельзя написать как имя аргумента. Поэтому пишут <code>class_</code>, а убирает подчёркивание <code>key.rstrip(\"_\")</code>.",
            "Соберите части в список: сначала <code>name</code>, затем <code>key</code> или <code>f'{key}=\"{html.escape(str(value))}\"'</code>. Соедините их через <code>\" \".join(parts)</code>.",
        ]},
        "solution": "import html\n\ndef html_tag(name, text, **attrs):\n    parts = [name]\n    for key, value in attrs.items():\n        key = key.rstrip(\"_\")\n        if value is True:\n            parts.append(key)\n        elif value is not False and value is not None:\n            parts.append(f'{key}=\"{html.escape(str(value))}\"')\n    opening = \" \".join(parts)\n    return f\"<{opening}>{html.escape(text)}</{name}>\"",
        "tests": "case('html_tag(\"p\", \"Hi\")', \"<p>Hi</p>\")\n"
                 "case('html_tag(\"a\", \"Home\", href=\"/\")', '<a href=\"/\">Home</a>')\n"
                 "case('html_tag(\"div\", \"x\", class_=\"card\", id=\"main\")', '<div class=\"card\" id=\"main\">x</div>', \"class_ превращается в class, порядок атрибутов сохраняется\")\n"
                 "case('html_tag(\"button\", \"OK\", disabled=True, hidden=False)', \"<button disabled>OK</button>\", \"True — атрибут без значения, False — без атрибута\")\n"
                 "case('html_tag(\"b\", \"<script>\")', \"<b>&lt;script&gt;</b>\", \"Текст экранируйте: html.escape\")\n"
                 "case('html_tag(\"a\", \"x\", title=\\'\"5\"\\')', '<a title=\"&quot;5&quot;\">x</a>', \"Кавычки в значении атрибута тоже экранируются\")",
    },
    "pipeline": {
        "level": "medium",
        "title": {"ru": "Конвейер функций"},
        "text": {"ru": "Напишите <code>pipeline(*funcs)</code>: она возвращает функцию, которая пропускает значение через все <code>funcs</code> по очереди: результат одной становится входом следующей. Без функций значение возвращается как есть."},
        "starter": "def pipeline(*funcs):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Функции — обычные значения: их можно положить в кортеж и перебрать циклом.",
            "Внутри возвращаемой функции: <code>for func in funcs: value = func(value)</code>, затем <code>return value</code>.",
        ]},
        "solution": "def pipeline(*funcs):\n    def run(value):\n        for func in funcs:\n            value = func(value)\n        return value\n    return run",
        "tests": "clean = pipeline(str.strip, str.lower)\n"
                 "case('clean(\"  Hello World \")', \"hello world\")\n"
                 "case('pipeline(str.strip, str.title, len)(\"  ali bek \")', 7, \"Функции применяются по порядку: результат одной — вход следующей\")\n"
                 "case('pipeline()(\"same\")', \"same\", \"Без функций значение возвращается как есть\")",
    },
    "natural_sort": {
        "level": "medium",
        "title": {"ru": "Естественная сортировка"},
        "text": {"ru": "Обычная сортировка ставит <code>file10.txt</code> раньше <code>file2.txt</code>: строки сравниваются посимвольно. Напишите <code>natural_key(name)</code> — ключ для <code>sorted</code>, с которым числа внутри имени сравниваются как числа, а буквы — без учёта регистра."},
        "starter": "import re\n\ndef natural_key(name):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>sorted(items, key=функция)</code> сравнивает не сами элементы, а то, что функция для них вернёт.",
            "<code>re.split(r\"(\\d+)\", \"file10.txt\")</code> даёт <code>['file', '10', '.txt']</code>: скобки в шаблоне оставляют числа в списке.",
            "Числа превратите в <code>int</code>, остальное — в нижний регистр. Списки сравниваются поэлементно, и на одних местах всегда окажутся числа, на других — строки.",
        ]},
        "solution": "import re\n\ndef natural_key(name):\n    return [int(part) if part.isdigit() else part.lower() for part in re.split(r\"(\\d+)\", name)]",
        "tests": "FILES = [\"file10.txt\", \"file2.txt\", \"File1.txt\", \"file1b.txt\"]\n"
                 "case('sorted(FILES, key=natural_key)', [\"File1.txt\", \"file1b.txt\", \"file2.txt\", \"file10.txt\"], \"10 больше 2, если сравнивать числа, а не строки\")\n"
                 "case('sorted([\"v1.10\", \"v1.9\", \"v1.2\"], key=natural_key)', [\"v1.2\", \"v1.9\", \"v1.10\"])\n"
                 "case('sorted([\"b2\", \"A10\", \"a2\"], key=natural_key)', [\"a2\", \"A10\", \"b2\"], \"Регистр букв не важен: lower()\")",
    },
    "validator": {
        "level": "hard",
        "title": {"ru": "Конструктор проверок"},
        "text": {"ru": "Напишите <code>make_validator(*rules)</code>. Каждое правило — пара <code>(check, message)</code>, где <code>check(value)</code> возвращает <code>True</code>, если всё хорошо. <code>make_validator</code> возвращает функцию, которая проверяет значение по всем правилам и возвращает список сообщений нарушенных правил по порядку. Если проверка сама бросила исключение, правило считается нарушенным."},
        "starter": "def make_validator(*rules):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Внутренняя функция видит <code>rules</code> из замыкания: <code>for check, message in rules:</code>.",
            "Не останавливайтесь на первой ошибке: пользователю удобнее увидеть все сразу.",
            "Вызов <code>check(value)</code> оберните в <code>try</code> / <code>except Exception</code>: например, <code>v[0]</code> у пустой строки бросает <code>IndexError</code>.",
        ]},
        "solution": "def make_validator(*rules):\n    def validate(value):\n        errors = []\n        for check, message in rules:\n            try:\n                ok = check(value)\n            except Exception:\n                ok = False\n            if not ok:\n                errors.append(message)\n        return errors\n    return validate",
        "tests": "username = make_validator(\n"
                 "    (lambda v: len(v) >= 3, \"too short\"),\n"
                 "    (lambda v: v.isalnum(), \"letters and digits only\"),\n"
                 "    (lambda v: not v[0].isdigit(), \"must not start with a digit\"),\n"
                 ")\n"
                 "case('username(\"ali\")', [])\n"
                 "case('username(\"a!\")', [\"too short\", \"letters and digits only\"], \"Проверяйте все правила, а не до первой ошибки\")\n"
                 "case('username(\"7up\")', [\"must not start with a digit\"])\n"
                 "case('username(\"\")', [\"too short\", \"letters and digits only\", \"must not start with a digit\"], \"v[0] у пустой строки бросает IndexError: такое правило нарушено\")\n"
                 "case('username(None)', [\"too short\", \"letters and digits only\", \"must not start with a digit\"], \"Исключение внутри проверки — тоже нарушение\")",
    },
    "pick": {
        "level": "easy",
        "title": {"ru": "Только разрешённые поля"},
        "text": {"ru": "Перед отправкой клиенту из записи берут только разрешённые поля, чтобы наружу не попал, например, хеш пароля. Напишите <code>pick(data, fields)</code>: верните новый словарь только с ключами из списка <code>fields</code>, в порядке этого списка. Ключей, которых нет в <code>data</code>, в ответе быть не должно."},
        "starter": "def pick(data, fields):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Словарное включение: <code>{field: data[field] for field in fields}</code>.",
            "Отсутствующие ключи отсекает условие в конце: <code>if field in data</code>.",
        ]},
        "solution": "def pick(data, fields):\n    return {field: data[field] for field in fields if field in data}",
        "tests": "USER = {\"id\": 1, \"name\": \"Ali\", \"password_hash\": \"x9f3\"}\n"
                 "case('pick(USER, [\"id\", \"name\"])', {\"id\": 1, \"name\": \"Ali\"})\n"
                 "case('pick(USER, [\"id\", \"email\"])', {\"id\": 1}, \"Ключа email нет в данных — его нет и в ответе\")\n"
                 "case('list(pick(USER, [\"name\", \"id\"]))', [\"name\", \"id\"], \"Порядок ключей — как в fields\")\n"
                 "case('pick({}, [\"id\"])', {})",
    },
    "safe_loads": {
        "level": "easy",
        "title": {"ru": "JSON с понятной ошибкой"},
        "text": {"ru": "Напишите <code>safe_loads(text)</code>: если строка — правильный JSON, верните пару <code>(данные, None)</code>. Если нет — пару <code>(None, сообщение)</code>, где сообщение выглядит так: <code>line 1, column 8: текст ошибки</code>."},
        "starter": "import json\n\ndef safe_loads(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Ошибку разбора ловит <code>except json.JSONDecodeError as error:</code>.",
            "У этой ошибки есть атрибуты <code>error.lineno</code>, <code>error.colno</code> и <code>error.msg</code>: строка, столбец и текст.",
        ]},
        "solution": "import json\n\ndef safe_loads(text):\n    try:\n        return json.loads(text), None\n    except json.JSONDecodeError as error:\n        return None, f\"line {error.lineno}, column {error.colno}: {error.msg}\"",
        "tests": "GOOD = '{\"a\": 1}'\n"
                 "COMMA = '{\"a\": 1,}'\n"
                 "MULTI = '{\\n  \"a\": tru\\n}'\n"
                 "case('safe_loads(GOOD)', ({\"a\": 1}, None))\n"
                 "case('safe_loads(COMMA)', (None, \"line 1, column 8: Illegal trailing comma before end of object\"), \"Формат: line строка, column столбец: error.msg\")\n"
                 "case('safe_loads(MULTI)', (None, \"line 2, column 8: Expecting value\"), \"Номер строки берите из error.lineno\")\n"
                 "case('safe_loads(\"\")', (None, \"line 1, column 1: Expecting value\"))",
    },
    "to_json": {
        "level": "easy",
        "title": {"ru": "Даты и множества в JSON"},
        "text": {"ru": "<code>json.dumps</code> не умеет сохранять даты и множества. Напишите <code>to_json(data)</code>: дату и дату со временем превращайте в строку <code>isoformat()</code>, множество — в отсортированный список, для остальных незнакомых типов бросайте <code>TypeError</code>. Не латинские буквы оставляйте как есть."},
        "starter": "import json\nfrom datetime import date, datetime\n\ndef to_json(data):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>json.dumps(data, default=функция)</code> вызывает функцию для каждого значения, которое не умеет сохранить сам, и сохраняет то, что она вернула.",
            "<code>datetime</code> — наследник <code>date</code>, поэтому проверки <code>isinstance(value, date)</code> хватит на оба типа.",
            "Буквы без <code>\\u</code>-кодов даёт <code>ensure_ascii=False</code>.",
        ]},
        "solution": "import json\nfrom datetime import date, datetime\n\n\ndef convert(value):\n    if isinstance(value, date):\n        return value.isoformat()\n    if isinstance(value, set):\n        return sorted(value)\n    raise TypeError(f\"cannot convert {type(value).__name__}\")\n\n\ndef to_json(data):\n    return json.dumps(data, default=convert, ensure_ascii=False)",
        "tests": "from datetime import date, datetime\n"
                 "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "case('to_json({\"day\": date(2026, 12, 4)})', '{\"day\": \"2026-12-04\"}')\n"
                 "case('to_json([datetime(2026, 12, 4, 9, 30)])', '[\"2026-12-04T09:30:00\"]', \"isoformat() есть и у datetime\")\n"
                 "case('to_json({\"tags\": {\"web\", \"api\"}})', '{\"tags\": [\"api\", \"web\"]}', \"Множество — отсортированный список\")\n"
                 "case('to_json({\"name\": \"café\"})', '{\"name\": \"café\"}', \"ensure_ascii=False\")\n"
                 "case('raises(lambda: to_json({\"x\": object()}))', \"TypeError\", \"Незнакомый тип: raise TypeError\")",
    },
    "flatten_keys": {
        "level": "medium",
        "title": {"ru": "Вложенные ключи в одну строку"},
        "text": {"ru": "Для таблицы или CSV вложенный словарь разворачивают в плоский. Напишите <code>flatten_keys(data)</code>: ключи вложенных словарей соединяйте через точку: <code>{\"user\": {\"name\": \"Ali\"}}</code> → <code>{\"user.name\": \"Ali\"}</code>. Списки и другие значения оставляйте как есть."},
        "starter": "def flatten_keys(data, prefix=\"\"):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Если значение — словарь (<code>isinstance(value, dict)</code>), функция может развернуть его, вызвав сама себя с префиксом <code>prefix + key + \".\"</code>.",
            "Результат вложенного вызова добавляет в общий словарь <code>result.update(...)</code>.",
        ]},
        "solution": "def flatten_keys(data, prefix=\"\"):\n    result = {}\n    for key, value in data.items():\n        if isinstance(value, dict):\n            result.update(flatten_keys(value, prefix + key + \".\"))\n        else:\n            result[prefix + key] = value\n    return result",
        "tests": "D = {\"user\": {\"name\": \"Ali\", \"address\": {\"city\": \"Almaty\"}}, \"active\": True}\n"
                 "case('flatten_keys(D)', {\"user.name\": \"Ali\", \"user.address.city\": \"Almaty\", \"active\": True})\n"
                 "case('flatten_keys({\"tags\": [\"a\", \"b\"]})', {\"tags\": [\"a\", \"b\"]}, \"Списки не разворачиваются\")\n"
                 "case('flatten_keys({})', {})",
    },
    "unflatten": {
        "level": "medium",
        "title": {"ru": "Плоские ключи обратно во вложенные"},
        "text": {"ru": "HTML-форма присылает плоские имена полей вроде <code>address.city</code>. Напишите <code>unflatten(flat)</code>: соберите из них вложенный словарь: <code>{\"user.name\": \"Ali\"}</code> → <code>{\"user\": {\"name\": \"Ali\"}}</code>."},
        "starter": "def unflatten(flat):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Разбейте ключ: <code>*parents, last = key.split(\".\")</code> — все части, кроме последней, и последняя.",
            "Спускайтесь по словарям, создавая недостающие: <code>node = node.setdefault(part, {})</code>. В конце <code>node[last] = value</code>.",
        ]},
        "solution": "def unflatten(flat):\n    result = {}\n    for key, value in flat.items():\n        *parents, last = key.split(\".\")\n        node = result\n        for part in parents:\n            node = node.setdefault(part, {})\n        node[last] = value\n    return result",
        "tests": "case('unflatten({\"user.name\": \"Ali\", \"user.age\": 19, \"active\": True})', {\"user\": {\"name\": \"Ali\", \"age\": 19}, \"active\": True})\n"
                 "case('unflatten({\"a.b.c\": 1, \"a.b.d\": 2, \"a.e\": 3})', {\"a\": {\"b\": {\"c\": 1, \"d\": 2}, \"e\": 3}}, \"Ключи с общим началом попадают в один вложенный словарь: setdefault\")\n"
                 "case('unflatten({})', {})",
    },
    "snake_keys": {
        "level": "medium",
        "title": {"ru": "Ключи в стиле Python на всех уровнях"},
        "text": {"ru": "API на JavaScript присылает ключи вроде <code>userName</code>. Функция <code>to_snake</code> для одного ключа уже есть. Напишите <code>snake_keys(data)</code>: переименуйте ключи всех словарей на любой глубине, в том числе словарей внутри списков. Значения не меняйте."},
        "starter": "import re\n\n\ndef to_snake(name):\n    return re.sub(r\"(?<!^)([A-Z])\", r\"_\\1\", name).lower()\n\n\ndef snake_keys(data):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Три случая: словарь, список и всё остальное. Остальное возвращается как есть.",
            "Словарь: <code>{to_snake(key): snake_keys(value) for key, value in data.items()}</code> — значения обрабатывает тот же вызов.",
            "Список: <code>[snake_keys(item) for item in data]</code>.",
        ]},
        "solution": "import re\n\n\ndef to_snake(name):\n    return re.sub(r\"(?<!^)([A-Z])\", r\"_\\1\", name).lower()\n\n\ndef snake_keys(data):\n    if isinstance(data, dict):\n        return {to_snake(key): snake_keys(value) for key, value in data.items()}\n    if isinstance(data, list):\n        return [snake_keys(item) for item in data]\n    return data",
        "tests": "case('snake_keys({\"userName\": \"Ali\", \"lastLogin\": {\"ipAddress\": \"1.2.3.4\"}})', {\"user_name\": \"Ali\", \"last_login\": {\"ip_address\": \"1.2.3.4\"}})\n"
                 "case('snake_keys({\"orderItems\": [{\"itemId\": 1}, {\"itemId\": 2}]})', {\"order_items\": [{\"item_id\": 1}, {\"item_id\": 2}]}, \"Словари внутри списков тоже переименовываются\")\n"
                 "case('snake_keys({\"title\": \"helloWorld\"})', {\"title\": \"helloWorld\"}, \"Меняются только ключи, значения — нет\")\n"
                 "case('snake_keys([1, \"a\"])', [1, \"a\"])",
    },
    "check_schema": {
        "level": "medium",
        "title": {"ru": "Проверка типов полей"},
        "text": {"ru": "Схема — словарь «поле → тип», например <code>{\"name\": str, \"age\": int}</code>. Напишите <code>check_schema(data, schema)</code>: верните список ошибок в порядке полей схемы: <code>name: missing</code>, если поля нет, и <code>age: expected int</code>, если тип не совпадает точно. Лишние поля не мешают."},
        "starter": "def check_schema(data, schema):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Имя типа даёт <code>expected.__name__</code>: у <code>int</code> это <code>\"int\"</code>.",
            "<code>isinstance(True, int)</code> истинно: <code>bool</code> — наследник <code>int</code>. Чтобы <code>True</code> не прошёл как возраст, сравнивайте точно: <code>type(value) is expected</code>.",
        ]},
        "solution": "def check_schema(data, schema):\n    errors = []\n    for field, expected in schema.items():\n        if field not in data:\n            errors.append(f\"{field}: missing\")\n        elif type(data[field]) is not expected:\n            errors.append(f\"{field}: expected {expected.__name__}\")\n    return errors",
        "tests": "S = {\"name\": str, \"age\": int, \"tags\": list}\n"
                 "case('check_schema({\"name\": \"Ali\", \"age\": 19, \"tags\": []}, S)', [])\n"
                 "case('check_schema({\"name\": \"Ali\", \"age\": \"19\"}, S)', [\"age: expected int\", \"tags: missing\"])\n"
                 "case('check_schema({\"name\": \"Ali\", \"age\": True, \"tags\": []}, S)', [\"age: expected int\"], \"True — не возраст, хотя isinstance(True, int) истинно\")\n"
                 "case('check_schema({}, S)', [\"name: missing\", \"age: missing\", \"tags: missing\"], \"Ошибки идут в порядке полей схемы\")\n"
                 "case('check_schema({\"name\": \"A\", \"age\": 1, \"tags\": [], \"x\": 0}, S)', [], \"Лишние поля не мешают\")",
    },
    "diff_keys": {
        "level": "medium",
        "title": {"ru": "Что изменилось"},
        "text": {"ru": "Для журнала изменений сравнивают запись до и после. Напишите <code>diff_keys(old, new)</code>: верните словарь с тремя отсортированными списками ключей: <code>added</code> — есть только в <code>new</code>, <code>removed</code> — есть только в <code>old</code>, <code>changed</code> — есть в обоих, но значения разные."},
        "starter": "def diff_keys(old, new):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Ключи словаря ведут себя как множество: <code>new.keys() - old.keys()</code> — ключи, которых не было.",
            "Общие ключи — <code>old.keys() &amp; new.keys()</code>. Из них оставьте те, где <code>old[key] != new[key]</code>.",
            "Каждый список отсортируйте: <code>sorted(...)</code>.",
        ]},
        "solution": "def diff_keys(old, new):\n    common = old.keys() & new.keys()\n    return {\n        \"added\": sorted(new.keys() - old.keys()),\n        \"removed\": sorted(old.keys() - new.keys()),\n        \"changed\": sorted(key for key in common if old[key] != new[key]),\n    }",
        "tests": "case('diff_keys({\"a\": 1, \"b\": 2, \"c\": 3}, {\"b\": 2, \"c\": 4, \"d\": 5})', {\"added\": [\"d\"], \"removed\": [\"a\"], \"changed\": [\"c\"]})\n"
                 "case('diff_keys({\"x\": 1}, {\"x\": 1})', {\"added\": [], \"removed\": [], \"changed\": []}, \"Ничего не изменилось — три пустых списка\")\n"
                 "case('diff_keys({\"p\": {\"y\": 1}}, {\"p\": {\"y\": 2}})', {\"added\": [], \"removed\": [], \"changed\": [\"p\"]}, \"Вложенные словари сравниваются целиком\")\n"
                 "case('diff_keys({}, {\"b\": 1, \"a\": 2})', {\"added\": [\"a\", \"b\"], \"removed\": [], \"changed\": []}, \"Списки отсортированы\")",
    },
    "merge_patch": {
        "level": "hard",
        "title": {"ru": "Частичное обновление: PATCH"},
        "text": {"ru": "Запрос <code>PATCH</code> присылает только изменения. Напишите <code>merge_patch(target, patch)</code> по правилам JSON Merge Patch: ключ со значением <code>None</code> удаляется, вложенный словарь сливается с текущим рекурсивно, любое другое значение (и список тоже) заменяет текущее целиком. Если <code>patch</code> не словарь, он заменяет <code>target</code>. Верните новый словарь, исходный не меняйте."},
        "starter": "def merge_patch(target, patch):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Если <code>patch</code> не словарь, ответ — сам <code>patch</code>. Если <code>target</code> не словарь, начните с пустого.",
            "Сделайте копию <code>result = dict(target)</code> и пройдите по <code>patch.items()</code>: <code>None</code> — <code>result.pop(key, None)</code>.",
            "Иначе <code>result[key] = merge_patch(result.get(key), value)</code>: рекурсия сама разберётся, сливать словари или заменять значение.",
        ]},
        "solution": "def merge_patch(target, patch):\n    if not isinstance(patch, dict):\n        return patch\n    if not isinstance(target, dict):\n        target = {}\n    result = dict(target)\n    for key, value in patch.items():\n        if value is None:\n            result.pop(key, None)\n        else:\n            result[key] = merge_patch(result.get(key), value)\n    return result",
        "tests": "DOC = {\"title\": \"Post\", \"author\": {\"name\": \"Ali\", \"email\": \"a@x.kz\"}, \"tags\": [\"a\", \"b\"]}\n"
                 "case('merge_patch(DOC, {\"title\": \"New\"})', {\"title\": \"New\", \"author\": {\"name\": \"Ali\", \"email\": \"a@x.kz\"}, \"tags\": [\"a\", \"b\"]})\n"
                 "case('merge_patch(DOC, {\"author\": {\"email\": None}})', {\"title\": \"Post\", \"author\": {\"name\": \"Ali\"}, \"tags\": [\"a\", \"b\"]}, \"None удаляет ключ, а вложенный словарь сливается, а не заменяется\")\n"
                 "case('merge_patch(DOC, {\"tags\": [\"c\"]})', {\"title\": \"Post\", \"author\": {\"name\": \"Ali\", \"email\": \"a@x.kz\"}, \"tags\": [\"c\"]}, \"Список заменяется целиком\")\n"
                 "case('merge_patch(DOC, {\"author\": \"Dana\"})', {\"title\": \"Post\", \"author\": \"Dana\", \"tags\": [\"a\", \"b\"]})\n"
                 "case('merge_patch({\"a\": 1}, {\"b\": {\"c\": None, \"d\": 2}})', {\"a\": 1, \"b\": {\"d\": 2}}, \"Нового словаря ещё нет — его создают\")\n"
                 "case('DOC[\"author\"]', {\"name\": \"Ali\", \"email\": \"a@x.kz\"}, \"Исходный словарь менять нельзя: работайте с копиями\")",
    },
    "wrap_text": {
        "level": "easy",
        "title": {"ru": "Перенос длинных строк"},
        "text": {"ru": "Письмо в простом тексте читать удобно, когда строки не длиннее заданной ширины. Напишите <code>wrap_text(text, width)</code>: верните список строк, каждая не длиннее <code>width</code> символов, слова не разрываются. Для пустого текста — пустой список."},
        "starter": "import textwrap\n\ndef wrap_text(text, width):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "В стандартной библиотеке для этого есть модуль <code>textwrap</code>.",
            "<code>textwrap.wrap(text, width)</code> возвращает как раз список строк.",
        ]},
        "solution": "import textwrap\n\ndef wrap_text(text, width):\n    return textwrap.wrap(text, width)",
        "tests": "LONG = \"Python is a programming language that lets you work quickly\"\n"
                 "case('wrap_text(LONG, 20)', [\"Python is a\", \"programming language\", \"that lets you work\", \"quickly\"], \"Каждая строка не длиннее 20 символов, слова целые\")\n"
                 "case('wrap_text(\"short\", 20)', [\"short\"])\n"
                 "case('wrap_text(\"\", 10)', [], \"Для пустого текста — пустой список\")",
    },
    "money": {
        "level": "easy",
        "title": {"ru": "Цена с пробелами между разрядами"},
        "text": {"ru": "Напишите <code>money(amount)</code>: верните сумму строкой с двумя знаками после точки и пробелами между тысячами: <code>1234567.5</code> → <code>\"1 234 567.50\"</code>."},
        "starter": "def money(amount):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Формат <code>f\"{amount:,.2f}\"</code> даёт <code>1,234,567.50</code>: запятые между тысячами и два знака после точки.",
            "Осталось заменить запятые на пробелы: <code>.replace(\",\", \" \")</code>.",
        ]},
        "solution": "def money(amount):\n    return f\"{amount:,.2f}\".replace(\",\", \" \")",
        "tests": "case('money(1234567.5)', \"1 234 567.50\")\n"
                 "case('money(0)', \"0.00\", \"Ноль тоже с двумя знаками\")\n"
                 "case('money(999.999)', \"1 000.00\", \"После округления появилась тысяча — нужен пробел\")\n"
                 "case('money(-1500)', \"-1 500.00\")",
    },
    "palindrome": {
        "level": "easy",
        "title": {"ru": "Палиндром"},
        "text": {"ru": "Палиндром читается одинаково слева направо и справа налево. Напишите <code>palindrome(text)</code>: верните <code>True</code>, если текст — палиндром. Регистр, пробелы и знаки препинания не учитывайте."},
        "starter": "def palindrome(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Сначала оставьте только буквы и цифры в нижнем регистре: <code>ch.isalnum()</code> и <code>ch.lower()</code>.",
            "Последовательность наоборот даёт срез <code>[::-1]</code>.",
        ]},
        "solution": "def palindrome(text):\n    letters = [ch.lower() for ch in text if ch.isalnum()]\n    return letters == letters[::-1]",
        "tests": "case('palindrome(\"А роза упала на лапу Азора\")', True, \"Пробелы и регистр не учитываются\")\n"
                 "case('palindrome(\"Was it a car or a cat I saw?\")', True, \"Знаки препинания тоже не учитываются\")\n"
                 "case('palindrome(\"Hello\")', False)\n"
                 "case('palindrome(\"12321\")', True)",
    },
    "excerpt": {
        "level": "medium",
        "title": {"ru": "Отрывок для выдачи поиска"},
        "text": {"ru": "В результатах поиска показывают не всю статью, а кусок вокруг найденного слова. Напишите <code>excerpt(text, query, radius)</code>: найдите <code>query</code> без учёта регистра и верните кусок текста от <code>radius</code> символов до найденного до <code>radius</code> символов после него, без пробелов по краям. Если кусок начинается не с начала текста, поставьте в начало <code>…</code>, если обрывается раньше конца — <code>…</code> в конец. Если слово не найдено, верните первые <code>radius * 2</code> символов (тоже без пробелов по краям и с <code>…</code>, если текст длиннее)."},
        "starter": "def excerpt(text, query, radius):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Позицию без учёта регистра даёт <code>text.lower().find(query.lower())</code>; <code>-1</code> — не найдено.",
            "Границы куска: <code>start = max(0, pos - radius)</code> и <code>end = min(len(text), pos + len(query) + radius)</code>.",
            "Многоточие в начале нужно, если <code>start &gt; 0</code>, в конце — если <code>end &lt; len(text)</code>.",
        ]},
        "solution": "def excerpt(text, query, radius):\n    pos = text.lower().find(query.lower())\n    if pos == -1:\n        result = text[:radius * 2].strip()\n        return result + \"…\" if len(text) > radius * 2 else result\n    start = max(0, pos - radius)\n    end = min(len(text), pos + len(query) + radius)\n    result = text[start:end].strip()\n    if start > 0:\n        result = \"…\" + result\n    if end < len(text):\n        result += \"…\"\n    return result",
        "tests": "T = \"Flask — это небольшой веб-фреймворк. С ним сайт на Python пишется за вечер.\"\n"
                 "case('excerpt(T, \"сайт\", 10)', \"…рк. С ним сайт на Python…\", \"По 10 символов до и после слова, многоточия с обеих сторон\")\n"
                 "case('excerpt(T, \"flask\", 10)', \"Flask — это неб…\", \"Слово в самом начале: многоточие только в конце, регистр не важен\")\n"
                 "case('excerpt(T, \"Django\", 10)', \"Flask — это небольшо…\", \"Не нашли — первые radius * 2 символов\")\n"
                 "case('excerpt(\"Hi there\", \"there\", 10)', \"Hi there\", \"Текст короче отрывка — без многоточий\")",
    },
    "highlight": {
        "level": "medium",
        "title": {"ru": "Подсветка найденного слова"},
        "text": {"ru": "Напишите <code>highlight(text, word)</code>: оберните каждое вхождение <code>word</code> (без учёта регистра) в <code>&lt;mark&gt;…&lt;/mark&gt;</code>, сохранив регистр из текста. Остальной текст экранируйте для HTML, чтобы <code>&lt;b&gt;</code> из запроса не стал тегом."},
        "starter": "import html\nimport re\n\ndef highlight(text, word):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>re.split</code> с группой в скобках оставляет найденные куски в списке: <code>re.split(f\"({re.escape(word)})\", text, flags=re.IGNORECASE)</code>.",
            "В таком списке найденные куски стоят на нечётных местах: 1, 3, 5…",
            "Каждый кусок пропустите через <code>html.escape</code>, а найденные ещё оберните в <code>&lt;mark&gt;</code>.",
        ]},
        "solution": "import html\nimport re\n\ndef highlight(text, word):\n    parts = re.split(f\"({re.escape(word)})\", text, flags=re.IGNORECASE)\n    result = []\n    for i, part in enumerate(parts):\n        if i % 2 == 1:\n            result.append(f\"<mark>{html.escape(part)}</mark>\")\n        else:\n            result.append(html.escape(part))\n    return \"\".join(result)",
        "tests": "case('highlight(\"Python и python\", \"python\")', \"<mark>Python</mark> и <mark>python</mark>\", \"Регистр в ответе — как в тексте\")\n"
                 "case('highlight(\"a<b> Python\", \"py\")', \"a&lt;b&gt; <mark>Py</mark>thon\", \"Остальной текст экранируйте: < → &lt;\")\n"
                 "case('highlight(\"1+1=2\", \"1+1\")', \"<mark>1+1</mark>=2\", \"Плюс в слове — обычный символ, а не знак регулярного выражения: re.escape\")\n"
                 "case('highlight(\"нет совпадений\", \"xyz\")', \"нет совпадений\")",
    },
    "did_you_mean": {
        "level": "medium",
        "title": {"ru": "«Вы имели в виду…»"},
        "text": {"ru": "Когда пользователь ошибся в команде, хорошая программа подсказывает похожую. Напишите <code>did_you_mean(word, commands)</code>: верните самую похожую на <code>word</code> команду из списка или <code>None</code>, если похожих нет."},
        "starter": "import difflib\n\ndef did_you_mean(word, commands):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "В модуле <code>difflib</code> есть <code>get_close_matches(word, possibilities, n=1)</code>: список не больше чем из <code>n</code> похожих слов.",
            "Список может оказаться пустым — тогда верните <code>None</code>.",
        ]},
        "solution": "import difflib\n\ndef did_you_mean(word, commands):\n    found = difflib.get_close_matches(word, commands, n=1)\n    return found[0] if found else None",
        "tests": "COMMANDS = [\"commit\", \"push\", \"pull\", \"status\"]\n"
                 "case('did_you_mean(\"comit\", COMMANDS)', \"commit\")\n"
                 "case('did_you_mean(\"pul\", COMMANDS)', \"pull\")\n"
                 "case('did_you_mean(\"xyz\", COMMANDS)', None, \"Ничего похожего — None\")\n"
                 "case('did_you_mean(\"push\", COMMANDS)', \"push\")",
    },
    "text_table": {
        "level": "hard",
        "title": {"ru": "Таблица в терминале"},
        "text": {"ru": "Напишите <code>text_table(rows)</code>: соберите из списка строк таблицы текст, где столбцы выровнены и разделены <code>\" | \"</code>. Ширина столбца — по самому длинному значению. Числа прижимайте вправо, остальное — влево. Пробелы в конце строк уберите, строки соедините через <code>\\n</code>."},
        "starter": "def text_table(rows):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Столбцы из строк получаются так: <code>zip(*rows)</code>.",
            "Ширина столбца: <code>max(len(str(value)) for value in column)</code>.",
            "Выравнивание: <code>str(value).rjust(width)</code> для чисел и <code>.ljust(width)</code> для остального; число узнаёт <code>isinstance(value, (int, float))</code>.",
        ]},
        "solution": "def text_table(rows):\n    widths = [max(len(str(value)) for value in column) for column in zip(*rows)]\n    lines = []\n    for row in rows:\n        cells = []\n        for value, width in zip(row, widths):\n            if isinstance(value, (int, float)):\n                cells.append(str(value).rjust(width))\n            else:\n                cells.append(str(value).ljust(width))\n        lines.append(\" | \".join(cells).rstrip())\n    return \"\\n\".join(lines)",
        "tests": "ROWS = [[\"Товар\", \"Цена\"], [\"Чай\", 450], [\"Кофе\", 1200]]\n"
                 "case('text_table(ROWS).splitlines()', [\"Товар | Цена\", \"Чай   |  450\", \"Кофе  | 1200\"], \"Числа прижаты вправо, текст — влево\")\n"
                 "case('text_table([[\"id\", \"name\"], [7, \"Ali\"]]).splitlines()', [\"id | name\", \" 7 | Ali\"], \"Пробелы в конце строк уберите: rstrip\")\n"
                 "case('text_table([[\"a\"]])', \"a\")",
    },
    "fill_template": {
        "level": "hard",
        "title": {"ru": "Письмо по шаблону"},
        "text": {"ru": "Напишите <code>fill_template(text, data)</code>: замените каждое <code>{{ имя }}</code> (пробелы внутри скобок могут быть, а могут не быть) на значение из словаря <code>data</code>, приведённое к строке. Если ключа нет в словаре, бросьте <code>KeyError</code> — лучше ошибка, чем письмо «Привет, {{ name }}»."},
        "starter": "import re\n\ndef fill_template(text, data):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Шаблон для поиска: <code>r\"\\{\\{\\s*(\\w+)\\s*\\}\\}\"</code> — фигурные скобки экранированы, имя в группе.",
            "<code>re.sub</code> может принять вместо строки функцию: она получает найденное <code>match</code> и возвращает замену.",
            "<code>data[match.group(1)]</code> сам бросит <code>KeyError</code>, если ключа нет.",
        ]},
        "solution": "import re\n\ndef fill_template(text, data):\n    def replace(match):\n        return str(data[match.group(1)])\n    return re.sub(r\"\\{\\{\\s*(\\w+)\\s*\\}\\}\", replace, text)",
        "tests": "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "case('fill_template(\"Привет, {{ name }}! Заказ №{{id}}.\", {\"name\": \"Али\", \"id\": 7})', \"Привет, Али! Заказ №7.\", \"Пробелы внутри скобок необязательны, число приводится к строке\")\n"
                 "case('fill_template(\"{{ a }}{{ a }}\", {\"a\": \"x\"})', \"xx\", \"Заменить нужно каждое вхождение\")\n"
                 "case('fill_template(\"{ name }\", {\"name\": \"Али\"})', \"{ name }\", \"Одинарные скобки — не шаблон\")\n"
                 "case('raises(lambda: fill_template(\"Привет, {{ name }}\", {}))', \"KeyError\", \"Нет ключа — KeyError\")",
    },
    "merge_stock": {
        "level": "easy",
        "title": {"ru": "Два склада"},
        "text": {"ru": "Напишите <code>merge_stock(a, b)</code>: сложите остатки двух складов. Верните новый словарь, исходные словари не меняйте. Товар, который есть только на одном складе, тоже попадает в ответ."},
        "starter": "def merge_stock(a, b):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Начните с копии: <code>result = a.copy()</code>. Так <code>a</code> не изменится.",
            "Для каждого товара из <code>b</code>: <code>result[name] = result.get(name, 0) + count</code>.",
        ]},
        "solution": "def merge_stock(a, b):\n    result = a.copy()\n    for name, count in b.items():\n        result[name] = result.get(name, 0) + count\n    return result",
        "tests": "a = {\"tea\": 3, \"milk\": 1}\nb = {\"tea\": 2, \"bread\": 5}\ncase('merge_stock(a, b)', {\"tea\": 5, \"milk\": 1, \"bread\": 5})\ncase('a', {\"tea\": 3, \"milk\": 1})\ncase('merge_stock({}, {\"x\": 1})', {\"x\": 1})",
    },
    "remove_zero": {
        "level": "medium",
        "title": {"ru": "Убрать закончившееся"},
        "text": {"ru": "Напишите <code>remove_zero(stock)</code>: удалите из словаря <code>stock</code> все товары с остатком <code>0</code>. Меняйте сам словарь, возвращать ничего не нужно."},
        "starter": "def remove_zero(stock):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Удалять ключи прямо во время <code>for name in stock</code> нельзя — будет <code>RuntimeError</code>.",
            "Обходите копию ключей: <code>for name in list(stock):</code> и удаляйте через <code>del stock[name]</code>.",
        ]},
        "solution": "def remove_zero(stock):\n    for name in list(stock):\n        if stock[name] == 0:\n            del stock[name]",
        "tests": "stock = {\"tea\": 0, \"milk\": 2, \"bread\": 0, \"jam\": 1}\nresult = remove_zero(stock)\ncase('stock', {\"milk\": 2, \"jam\": 1})\ncase('result', None)\nempty = {\"a\": 0}\nremove_zero(empty)\ncase('empty', {})",
    },
    "copy_grid": {
        "level": "medium",
        "title": {"ru": "Копия таблицы"},
        "text": {"ru": "Напишите <code>copy_grid(grid)</code>: верните копию таблицы — списка списков. Если потом изменить клетку в копии, исходная таблица должна остаться прежней."},
        "starter": "def copy_grid(grid):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>grid[:]</code> и <code>grid.copy()</code> копируют только внешний список: строки внутри — те же самые списки.",
            "Скопируйте каждую строку: <code>[row[:] for row in grid]</code>.",
            "Для любой глубины вложенности есть <code>copy.deepcopy(grid)</code> из модуля <code>copy</code>.",
        ]},
        "solution": "def copy_grid(grid):\n    return [row[:] for row in grid]",
        "tests": "def changed(grid):\n"
                 "    result = copy_grid(grid)\n"
                 "    result[0][0] = 99\n"
                 "    return grid\n"
                 "case('copy_grid([[1, 2], [3, 4]])', [[1, 2], [3, 4]])\n"
                 "T = [[5]]\n"
                 "case('copy_grid(T) is T', False, \"Нужен новый список, а не тот же самый\")\n"
                 "case('changed([[1, 2], [3, 4]])', [[1, 2], [3, 4]], \"Строки копии — те же списки, что в исходной таблице: скопируйте каждую строку\")\n"
                 "case('copy_grid([])', [])",
    },
    "top_prices": {
        "level": "medium",
        "title": {"ru": "Самые дорогие"},
        "text": {"ru": "Напишите <code>top_prices(prices, n)</code>: <code>prices</code> — словарь «товар — цена». Верните список из <code>n</code> самых дорогих товаров, от дорогого к дешёвому. При одинаковой цене товары идут по алфавиту."},
        "starter": "def top_prices(prices, n):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>sorted(prices, key=...)</code> сортирует ключи словаря. Ключ сортировки может быть кортежем.",
            "<code>key=lambda name: (-prices[name], name)</code>: минус ставит дорогие первыми, а имя решает при равной цене. Затем возьмите срез <code>[:n]</code>.",
        ]},
        "solution": "def top_prices(prices, n):\n    return sorted(prices, key=lambda name: (-prices[name], name))[:n]",
        "tests": "prices = {\"tea\": 990, \"milk\": 450, \"cake\": 1200, \"jam\": 990}\ncase('top_prices(prices, 2)', [\"cake\", \"jam\"])\ncase('top_prices(prices, 3)', [\"cake\", \"jam\", \"tea\"])\ncase('top_prices(prices, 10)', [\"cake\", \"jam\", \"tea\", \"milk\"])\ncase('prices', {\"tea\": 990, \"milk\": 450, \"cake\": 1200, \"jam\": 990})",
    },
    "first_repeat": {
        "level": "easy",
        "title": {"ru": "Первый повтор"},
        "text": {"ru": "Напишите <code>first_repeat(items)</code>: верните первый элемент, который встретился второй раз. Если повторов нет, верните <code>None</code>."},
        "starter": "def first_repeat(items):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Заведите пустое множество <code>seen = set()</code> для уже встреченных элементов.",
            "Если элемент уже <code>in seen</code> — это ответ. Иначе добавьте его: <code>seen.add(item)</code>.",
        ]},
        "solution": "def first_repeat(items):\n    seen = set()\n    for item in items:\n        if item in seen:\n            return item\n        seen.add(item)\n    return None",
        "tests": "case('first_repeat([3, 1, 4, 1, 5, 3])', 1)\ncase('first_repeat([\"a\", \"b\", \"c\"])', None)\ncase('first_repeat([])', None)\ncase('first_repeat([7, 7])', 7)",
    },
    "common_tags": {
        "level": "medium",
        "title": {"ru": "Общие теги"},
        "text": {"ru": "Напишите <code>common_tags(posts)</code>: <code>posts</code> — список списков тегов. Верните отсортированный список тегов, которые есть у всех постов. Для пустого списка постов верните <code>[]</code>."},
        "starter": "def common_tags(posts):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Начните с множества тегов первого поста: <code>result = set(posts[0])</code>.",
            "Пересекайте с остальными: <code>result &amp;= set(tags)</code>. В конце — <code>sorted(result)</code>.",
        ]},
        "solution": "def common_tags(posts):\n    if not posts:\n        return []\n    result = set(posts[0])\n    for tags in posts[1:]:\n        result &= set(tags)\n    return sorted(result)",
        "tests": "case('common_tags([[\"python\", \"web\", \"django\"], [\"web\", \"python\"], [\"python\", \"web\", \"sql\"]])', [\"python\", \"web\"])\ncase('common_tags([[\"a\"], [\"b\"]])', [])\ncase('common_tags([[\"x\", \"y\", \"x\"]])', [\"x\", \"y\"])\ncase('common_tags([])', [])",
    },
    "list_changes": {
        "level": "medium",
        "title": {"ru": "Что изменилось"},
        "text": {"ru": "Напишите <code>list_changes(old, new)</code>: сравните два списка и верните словарь <code>{\"added\": [...], \"removed\": [...]}</code> — что появилось в новом списке и что пропало из старого. Оба списка в ответе отсортированы, без повторов."},
        "starter": "def list_changes(old, new):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Превратите списки в множества: <code>set(old)</code>, <code>set(new)</code>.",
            "Разность множеств <code>set(new) - set(old)</code> — добавленные, наоборот — удалённые. Оберните в <code>sorted()</code>.",
        ]},
        "solution": "def list_changes(old, new):\n    old, new = set(old), set(new)\n    return {\"added\": sorted(new - old), \"removed\": sorted(old - new)}",
        "tests": "case('list_changes([\"ann\", \"bob\", \"kim\"], [\"bob\", \"kim\", \"dan\", \"ann\", \"eve\"])', {\"added\": [\"dan\", \"eve\"], \"removed\": []})\ncase('list_changes([1, 2, 3], [3, 4])', {\"added\": [4], \"removed\": [1, 2]})\ncase('list_changes([\"a\", \"a\"], [])', {\"added\": [], \"removed\": [\"a\"]})",
    },
    "by_value": {
        "level": "medium",
        "title": {"ru": "Сгруппировать по значению"},
        "text": {"ru": "Напишите <code>by_value(scores)</code>: <code>scores</code> — словарь «ученик — оценка». Верните словарь «оценка — список учеников» с именами по алфавиту."},
        "starter": "def by_value(scores):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>result.setdefault(score, [])</code> вернёт список для оценки, создав пустой, если его ещё нет.",
            "Добавьте имя через <code>.append(name)</code>, а в конце отсортируйте каждый список.",
        ]},
        "solution": "def by_value(scores):\n    result = {}\n    for name, score in scores.items():\n        result.setdefault(score, []).append(name)\n    for names in result.values():\n        names.sort()\n    return result",
        "tests": "case('by_value({\"dana\": 5, \"ali\": 4, \"aru\": 5})', {5: [\"aru\", \"dana\"], 4: [\"ali\"]})\ncase('by_value({})', {})\ncase('by_value({\"kim\": 3})', {3: [\"kim\"]})",
    },
    "env_bool": {
        "level": "easy",
        "title": {"ru": "Да или нет из окружения"},
        "text": {"ru": "Напишите <code>env_bool(env, name, default=False)</code>: <code>env</code> — словарь переменных окружения. Значения <code>1</code>, <code>true</code>, <code>yes</code>, <code>on</code> (в любом регистре) означают <code>True</code>, <code>0</code>, <code>false</code>, <code>no</code>, <code>off</code> — <code>False</code>. Если переменной нет или она пустая, верните <code>default</code>."},
        "starter": "def env_bool(env, name, default=False):\n    return bool(env.get(name, default))",
        "hints": {"ru": [
            "<code>bool(\"False\")</code> — это <code>True</code>, поэтому сравнивайте текст: <code>value.strip().lower()</code>.",
            "Сначала проверьте пустое значение и верните <code>default</code>, затем — входит ли текст в <code>(\"1\", \"true\", \"yes\", \"on\")</code>.",
        ]},
        "solution": "def env_bool(env, name, default=False):\n    value = env.get(name, \"\").strip().lower()\n    if not value:\n        return default\n    return value in (\"1\", \"true\", \"yes\", \"on\")",
        "tests": "env = {\"DEBUG\": \"False\", \"CACHE\": \"YES\", \"LOG\": \"1\", \"EMPTY\": \"\"}\ncase('env_bool(env, \"DEBUG\")', False)\ncase('env_bool(env, \"CACHE\")', True)\ncase('env_bool(env, \"LOG\")', True)\ncase('env_bool(env, \"EMPTY\", True)', True)\ncase('env_bool(env, \"MISSING\")', False)\ncase('env_bool({\"X\": \"off\"}, \"X\", True)', False)",
    },
    "missing_vars": {
        "level": "easy",
        "title": {"ru": "Чего не хватает"},
        "text": {"ru": "Напишите <code>missing_vars(env, required)</code>: верните отсортированный список имён из <code>required</code>, которых нет в словаре <code>env</code> или у которых пустое значение (пробелы тоже считаются пустым)."},
        "starter": "def missing_vars(env, required):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>env.get(name, \"\")</code> не упадёт, если переменной нет.",
            "Пустое после <code>.strip()</code> значение — тоже «нет». Соберите имена и верните <code>sorted(...)</code>.",
        ]},
        "solution": "def missing_vars(env, required):\n    return sorted(name for name in required if not env.get(name, \"\").strip())",
        "tests": "env = {\"BOT_TOKEN\": \"123:abc\", \"DB_URL\": \"  \", \"MODE\": \"dev\"}\ncase('missing_vars(env, [\"MODE\", \"BOT_TOKEN\"])', [])\ncase('missing_vars(env, [\"SECRET_KEY\", \"DB_URL\", \"MODE\"])', [\"DB_URL\", \"SECRET_KEY\"])\ncase('missing_vars({}, [])', [])",
    },
    "mask_secret": {
        "level": "easy",
        "title": {"ru": "Скрыть секрет"},
        "text": {"ru": "Напишите <code>mask_secret(value)</code> для логов: оставьте первые 4 символа, а остальные замените звёздочками <code>*</code>. Если в строке 8 символов или меньше, замените звёздочками все — по такому короткому началу секрет легко угадать."},
        "starter": "def mask_secret(value):\n    return value",
        "hints": {"ru": [
            "Длина строки — <code>len(value)</code>, строку из звёздочек даёт <code>\"*\" * n</code>.",
            "Для длинной строки: <code>value[:4] + \"*\" * (len(value) - 4)</code>.",
        ]},
        "solution": "def mask_secret(value):\n    if len(value) <= 8:\n        return \"*\" * len(value)\n    return value[:4] + \"*\" * (len(value) - 4)",
        "tests": "case('mask_secret(\"7012345678:AAH\")', \"7012**********\")\ncase('mask_secret(\"abc\")', \"***\")\ncase('mask_secret(\"12345678\")', \"********\")\ncase('mask_secret(\"\")', \"\")\ncase('len(mask_secret(\"x\" * 40))', 40)",
    },
    "parse_env": {
        "level": "hard",
        "title": {"ru": "Прочитать .env"},
        "text": {"ru": "Напишите <code>parse_env(text)</code>: разберите содержимое файла <code>.env</code> и верните словарь. Пустые строки и строки, которые начинаются с <code>#</code>, пропустите. Делите строку по первому <code>=</code>, пробелы вокруг имени и значения уберите. Если значение в одинаковых кавычках — <code>\"…\"</code> или <code>'…'</code>, — кавычки снимите."},
        "starter": "def parse_env(text):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>text.splitlines()</code> даёт строки, <code>line.strip()</code> убирает пробелы по краям, <code>line.startswith(\"#\")</code> находит комментарии.",
            "<code>name, value = line.split(\"=\", 1)</code> делит только по первому <code>=</code>. Кавычки: если <code>len(value) &gt;= 2</code>, <code>value[0] == value[-1]</code> и это <code>\"</code> или <code>'</code> — берите <code>value[1:-1]</code>.",
        ]},
        "solution": "def parse_env(text):\n    result = {}\n    for line in text.splitlines():\n        line = line.strip()\n        if not line or line.startswith(\"#\"):\n            continue\n        name, value = line.split(\"=\", 1)\n        value = value.strip()\n        if len(value) >= 2 and value[0] == value[-1] and value[0] in \"\\\"'\":\n            value = value[1:-1]\n        result[name.strip()] = value\n    return result",
        "tests": "text = \"# settings\\nAPP_MODE=prod\\n\\nDB_URL = sqlite:///db.sqlite3\\nTOKEN=\\\"a=b c\\\"\\nNAME='Aru'\\nEMPTY=\\n\"\ncase('parse_env(text)', {\"APP_MODE\": \"prod\", \"DB_URL\": \"sqlite:///db.sqlite3\", \"TOKEN\": \"a=b c\", \"NAME\": \"Aru\", \"EMPTY\": \"\"})\ncase('parse_env(\"\")', {})\ncase('parse_env(\"X=\\\\\"1\\\\\"\")', {\"X\": \"1\"})",
    },
    "line_diff": {
        "level": "hard",
        "title": {"ru": "Что изменилось в файле"},
        "text": {"ru": "Напишите <code>line_diff(old, new)</code>: сравните два текста построчно и верните список изменений: удалённые строки — с <code>\"- \"</code> в начале, добавленные — с <code>\"+ \"</code>, в том порядке, в каком их выдаёт сравнение. Одинаковые строки в ответ не входят."},
        "starter": "import difflib\n\ndef line_diff(old, new):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>difflib.ndiff(old.splitlines(), new.splitlines())</code> выдаёт строки с пометками: <code>\"  \"</code> — без изменений, <code>\"- \"</code>, <code>\"+ \"</code> и <code>\"? \"</code>.",
            "Строки с <code>\"? \"</code> — подсказки, где именно отличие внутри строки. Их не берите.",
        ]},
        "solution": "import difflib\n\ndef line_diff(old, new):\n    return [line for line in difflib.ndiff(old.splitlines(), new.splitlines())\n            if line.startswith((\"- \", \"+ \"))]",
        "tests": "OLD = \"a\\nb\\nc\"\n"
                 "NEW = \"a\\nB\\nc\\nd\"\n"
                 "case('line_diff(OLD, NEW)', [\"- b\", \"+ B\", \"+ d\"])\n"
                 "case('line_diff(\"hello world\\\\nok\", \"hello World\\\\nok\")', [\"- hello world\", \"+ hello World\"], \"Строки с «? » — подсказки ndiff, их в ответ не берите\")\n"
                 "case('line_diff(\"same\", \"same\")', [], \"Без изменений — пустой список\")",
    },
    "fix_return": {
        "level": "easy",
        "title": {"ru": "Функция печатает, но ничего не возвращает"},
        "text": {"ru": "Функция <code>full_name(first, last)</code> должна вернуть имя и фамилию через пробел, чтобы результат можно было сохранить в переменную. Сейчас <code>name = full_name(\"Ali\", \"Serik\")</code> кладёт в <code>name</code> значение <code>None</code>. Исправьте."},
        "starter": "def full_name(first, last):\n    print(first + \" \" + last)",
        "hints": {"ru": [
            "<code>print</code> только показывает текст на экране. Функция без <code>return</code> возвращает <code>None</code>.",
            "Замените <code>print(...)</code> на <code>return ...</code>.",
        ]},
        "solution": "def full_name(first, last):\n    return first + \" \" + last",
        "tests": "case('full_name(\"Ali\", \"Serik\")', \"Ali Serik\", \"Функция должна вернуть строку: return, а не print\")\n"
                 "case('full_name(\"A\", \"B\")', \"A B\")",
    },
    "fix_strings": {
        "level": "easy",
        "title": {"ru": "Сумма 5 + 3 = 53"},
        "text": {"ru": "Функция <code>add(a, b)</code> складывает два числа из формы. Но из формы всё приходит строками, и вместо <code>8</code> получается <code>\"53\"</code>. Исправьте: функция должна вернуть сумму целым числом."},
        "starter": "def add(a, b):\n    # a и b приходят из формы — это строки\n    return a + b",
        "hints": {"ru": [
            "Проверьте, что пришло: <code>print(repr(a), type(a))</code>.",
            "Строку в целое число переводит <code>int()</code>. Пробелы по краям ей не мешают.",
        ]},
        "solution": "def add(a, b):\n    return int(a) + int(b)",
        "tests": "case('add(\"5\", \"3\")', 8, \"Строки нужно перевести в числа: int()\")\n"
                 "case('add(\"10\", \"-4\")', 6)\n"
                 "case('add(\" 7 \", \"1\")', 8, \"int() сам убирает пробелы по краям\")",
    },
    "fix_range": {
        "level": "easy",
        "title": {"ru": "Сумма без последней цены"},
        "text": {"ru": "Функция <code>total(prices)</code> должна сложить все цены, но для <code>[100, 200, 300]</code> возвращает <code>300</code>. Найдите, какой элемент теряется, и исправьте."},
        "starter": "def total(prices):\n    result = 0\n    for i in range(len(prices) - 1):\n        result += prices[i]\n    return result",
        "hints": {"ru": [
            "Напечатайте <code>list(range(len(prices) - 1))</code>: какие номера получились для списка из трёх цен?",
            "Проще всего перебирать сами цены: <code>for price in prices:</code>.",
        ]},
        "solution": "def total(prices):\n    result = 0\n    for price in prices:\n        result += price\n    return result",
        "tests": "case('total([100, 200, 300])', 600, \"Последняя цена тоже должна попасть в сумму\")\n"
                 "case('total([50])', 50, \"Список из одной цены\")\n"
                 "case('total([])', 0)",
    },
    "fix_newline": {
        "level": "medium",
        "title": {"ru": "Строки из файла не совпадают"},
        "text": {"ru": "Строки прочитаны из файла через <code>readlines()</code>. Функция <code>count_done(lines)</code> должна посчитать строки со словом <code>done</code>, но всегда возвращает 0 или почти 0. Исправьте. Пробелы по краям строки тоже не должны мешать."},
        "starter": "def count_done(lines):\n    count = 0\n    for line in lines:\n        if line == \"done\":\n            count += 1\n    return count",
        "hints": {"ru": [
            "Посмотрите на строку через <code>print(repr(line))</code>: что стоит в конце?",
            "<code>line.strip()</code> убирает перенос строки и пробелы по краям.",
        ]},
        "solution": "def count_done(lines):\n    count = 0\n    for line in lines:\n        if line.strip() == \"done\":\n            count += 1\n    return count",
        "tests": "LINES = [\"done\\n\", \"todo\\n\", \"done\\n\", \"done\"]\n"
                 "case('count_done(LINES)', 3, \"В конце строк из файла стоит \\\\n: уберите его через strip()\")\n"
                 "case('count_done([\"  done  \\\\n\"])', 1, \"Пробелы по краям тоже убирает strip()\")\n"
                 "case('count_done([\"todo\\\\n\"])', 0)",
    },
    "fix_remove": {
        "level": "medium",
        "title": {"ru": "Удаление из списка во время обхода"},
        "text": {"ru": "Функция <code>remove_empty(items)</code> должна вернуть новый список без пустых строк, а исходный список оставить как был. Сейчас пустые строки иногда остаются, а исходный список портится. Исправьте."},
        "starter": "def remove_empty(items):\n    for item in items:\n        if item == \"\":\n            items.remove(item)\n    return items",
        "hints": {"ru": [
            "Когда цикл удаляет элемент, остальные сдвигаются влево, и следующий элемент цикл пропускает.",
            "Не меняйте список, по которому идёт цикл. Соберите новый: <code>[item for item in items if item != \"\"]</code>.",
        ]},
        "solution": "def remove_empty(items):\n    return [item for item in items if item != \"\"]",
        "tests": "case('remove_empty([\"\", \"\", \"a\", \"\", \"b\"])', [\"a\", \"b\"], \"Подряд идущие пустые строки цикл пропускает: соберите новый список\")\n"
                 "case('remove_empty([\"a\"])', [\"a\"])\n"
                 "ITEMS = [\"\", \"x\"]\n"
                 "remove_empty(ITEMS)\n"
                 "case('ITEMS', [\"\", \"x\"], \"Исходный список менять нельзя\")",
    },
    "fix_or": {
        "level": "medium",
        "title": {"ru": "Любой ответ — «да»"},
        "text": {"ru": "Функция <code>is_yes(answer)</code> должна вернуть <code>True</code>, только если ответ — <code>y</code> или <code>yes</code>, а иначе <code>False</code>. Но даже ответ <code>no</code> она считает согласием. Исправьте."},
        "starter": "def is_yes(answer):\n    return answer == \"y\" or \"yes\"",
        "hints": {"ru": [
            "Python читает условие так: <code>(answer == \"y\") or \"yes\"</code>. Непустая строка <code>\"yes\"</code> всегда истинна, и функция возвращает её.",
            "Сравнение нужно написать для каждого варианта: <code>answer == \"y\" or answer == \"yes\"</code>.",
            "Короче — проверить, есть ли ответ в кортеже: <code>answer in (\"y\", \"yes\")</code>.",
        ]},
        "solution": "def is_yes(answer):\n    return answer in (\"y\", \"yes\")",
        "tests": "case('is_yes(\"y\")', True)\n"
                 "case('is_yes(\"yes\")', True, \"Нужно вернуть True, а не строку\")\n"
                 "case('is_yes(\"no\")', False, \"Правая часть or всегда истинна: сравните answer с каждым вариантом\")\n"
                 "case('is_yes(\"\")', False)",
    },
    "fix_grid": {
        "level": "hard",
        "title": {"ru": "Одна клетка меняет всю колонку"},
        "text": {"ru": "Функция <code>make_grid(rows, cols)</code> создаёт поле из нулей: список из <code>rows</code> строк по <code>cols</code> клеток. Но после <code>grid[0][0] = 1</code> единица появляется в каждой строке. Исправьте."},
        "starter": "def make_grid(rows, cols):\n    return [[0] * cols] * rows",
        "hints": {"ru": [
            "<code>[строка] * rows</code> не копирует строку, а повторяет ссылку на один и тот же список.",
            "Проверьте: <code>grid[0] is grid[1]</code>. Должно быть <code>False</code>.",
            "Каждую строку создайте заново: <code>[[0] * cols for _ in range(rows)]</code>.",
        ]},
        "solution": "def make_grid(rows, cols):\n    return [[0] * cols for _ in range(rows)]",
        "tests": "GRID = make_grid(2, 3)\n"
                 "GRID[0][0] = 1\n"
                 "case('GRID', [[1, 0, 0], [0, 0, 0]], \"Строки должны быть разными списками, а не одним и тем же\")\n"
                 "case('make_grid(1, 2)', [[0, 0]])\n"
                 "case('make_grid(0, 3)', [])",
    },
    "fix_float": {
        "level": "hard",
        "title": {"ru": "Сумма 0.1 + 0.2 = 0.30000000000000004"},
        "text": {"ru": "Функция <code>total(prices)</code> складывает цены с копейками, но для <code>[0.1, 0.2]</code> выдаёт <code>0.30000000000000004</code>, и сравнение с <code>0.3</code> не проходит. Исправьте: верните сумму, округлённую до двух знаков после точки."},
        "starter": "def total(prices):\n    return sum(prices)",
        "hints": {"ru": [
            "Дробные числа хранятся в двоичном виде, и 0.1 в нём нельзя записать точно. Это не ошибка Python, так устроены числа <code>float</code>.",
            "Для денег округляйте результат: <code>round(число, 2)</code>.",
        ]},
        "solution": "def total(prices):\n    return round(sum(prices), 2)",
        "tests": "case('total([0.1, 0.2])', 0.3, \"Округлите сумму до двух знаков: round(..., 2)\")\n"
                 "case('total([1.1, 2.2])', 3.3)\n"
                 "case('total([0.1, 0.2, 0.3])', 0.6)\n"
                 "case('total([])', 0)",
    },
    "fix_lambda": {
        "level": "hard",
        "title": {"ru": "Все функции умножают на 3"},
        "text": {"ru": "Функция <code>make_multipliers()</code> должна вернуть три функции: первая умножает на 1, вторая на 2, третья на 3. Но все три умножают на 3. Исправьте."},
        "starter": "def make_multipliers():\n    return [lambda x: x * i for i in range(1, 4)]",
        "hints": {"ru": [
            "<code>lambda</code> запоминает не значение <code>i</code>, а саму переменную. Функции вызываются после цикла, когда <code>i</code> уже равна 3.",
            "Значение по умолчанию вычисляется сразу: <code>lambda x, i=i: x * i</code> сохраняет текущее <code>i</code>.",
        ]},
        "solution": "def make_multipliers():\n    return [lambda x, i=i: x * i for i in range(1, 4)]",
        "tests": "case('[f(10) for f in make_multipliers()]', [10, 20, 30], \"Каждая функция должна запомнить своё i: lambda x, i=i: x * i\")\n"
                 "case('len(make_multipliers())', 3)\n"
                 "case('make_multipliers()[0](7)', 7)",
    },
    "hint_vat": {
        "level": "easy",
        "title": {"ru": "Подпишите типы у функции"},
        "text": {"ru": "Функция <code>add_vat</code> уже работает. Добавьте ей аннотации: цена <code>price</code> и ставка <code>rate</code> — дробные числа (<code>float</code>), результат — тоже <code>float</code>. Значение ставки по умолчанию оставьте."},
        "starter": "def add_vat(price, rate=0.12):\n    return round(price * (1 + rate), 2)",
        "hints": {"ru": [
            "Тип параметра пишут после двоеточия: <code>price: float</code>. Тип со значением по умолчанию: <code>rate: float = 0.12</code>.",
            "Тип результата — после стрелки перед двоеточием в конце строки: <code>) -&gt; float:</code>.",
        ]},
        "solution": "def add_vat(price: float, rate: float = 0.12) -> float:\n    return round(price * (1 + rate), 2)",
        "tests": "case('add_vat.__annotations__', {\"price\": float, \"rate\": float, \"return\": float}, \"Нужны аннотации у price, rate и результата\")\n"
                 "case('add_vat(100)', 112.0, \"Функция должна работать как раньше\")\n"
                 "case('add_vat(200, 0.2)', 240.0)",
    },
    "hint_none": {
        "level": "easy",
        "title": {"ru": "Адрес или None"},
        "text": {"ru": "Напишите <code>find_email(users, name)</code>: <code>users</code> — словарь «имя → адрес почты». Верните адрес или <code>None</code>, если такого имени нет. Подпишите типы: <code>users</code> — <code>dict[str, str]</code>, <code>name</code> — <code>str</code>, результат — <code>str | None</code>."},
        "starter": "def find_email(users, name):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>users.get(name)</code> возвращает значение или <code>None</code>, если ключа нет.",
            "Заголовок функции целиком: <code>def find_email(users: dict[str, str], name: str) -&gt; str | None:</code>.",
        ]},
        "solution": "def find_email(users: dict[str, str], name: str) -> str | None:\n    return users.get(name)",
        "tests": "case('find_email({\"ali\": \"ali@mail.kz\"}, \"ali\")', \"ali@mail.kz\")\n"
                 "case('find_email({}, \"ali\")', None, \"Нет имени — None\")\n"
                 "case('find_email.__annotations__', {\"users\": dict[str, str], \"name\": str, \"return\": str | None}, \"Подпишите типы: dict[str, str], str и str | None\")",
    },
    "dc_product": {
        "level": "easy",
        "title": {"ru": "Товар как dataclass"},
        "text": {"ru": "Опишите класс <code>Product</code> через <code>@dataclass</code> с полями <code>title: str</code>, <code>price: float</code> и <code>quantity: int</code>, у которого по умолчанию значение 1. Методы писать не нужно: <code>__init__</code>, вывод и сравнение dataclass сделает сам."},
        "starter": "from dataclasses import dataclass\n\n# опишите класс Product\n",
        "hints": {"ru": [
            "Поля пишут в теле класса как переменные с аннотациями: <code>title: str</code>.",
            "Значение по умолчанию: <code>quantity: int = 1</code>. Поля со значением по умолчанию идут после полей без него.",
        ]},
        "solution": "from dataclasses import dataclass\n\n\n@dataclass\nclass Product:\n    title: str\n    price: float\n    quantity: int = 1",
        "tests": "P = Product(\"Чай\", 450.0)\n"
                 "case('P.quantity', 1, \"quantity по умолчанию равно 1\")\n"
                 "case('repr(P)', \"Product(title='Чай', price=450.0, quantity=1)\", \"Нужен @dataclass над классом\")\n"
                 "case('Product(\"Чай\", 450.0) == Product(\"Чай\", 450.0, 1)', True)\n"
                 "case('Product.__annotations__', {\"title\": str, \"price\": float, \"quantity\": int})",
    },
    "dc_cart": {
        "level": "medium",
        "title": {"ru": "Сумма корзины"},
        "text": {"ru": "Добавьте в dataclass <code>Line</code> метод <code>total(self) -&gt; float</code>: цена, умноженная на количество. Затем напишите <code>cart_total(lines: list[Line]) -&gt; float</code>: сумма всех строк корзины, округлённая до двух знаков."},
        "starter": "from dataclasses import dataclass\n\n\n@dataclass\nclass Line:\n    title: str\n    price: float\n    quantity: int = 1\n\n\ndef cart_total(lines: list[Line]) -> float:\n    # ваш код\n    pass",
        "hints": {"ru": [
            "Метод в dataclass пишут как в обычном классе: <code>def total(self) -&gt; float:</code> и внутри <code>self.price * self.quantity</code>.",
            "Сумму по списку даёт <code>sum(line.total() for line in lines)</code>, округление — <code>round(..., 2)</code>.",
        ]},
        "solution": "from dataclasses import dataclass\n\n\n@dataclass\nclass Line:\n    title: str\n    price: float\n    quantity: int = 1\n\n    def total(self) -> float:\n        return self.price * self.quantity\n\n\ndef cart_total(lines: list[Line]) -> float:\n    return round(sum(line.total() for line in lines), 2)",
        "tests": "case('Line(\"Чай\", 450.0, 2).total()', 900.0)\n"
                 "case('cart_total([Line(\"Чай\", 450.0, 2), Line(\"Кофе\", 1200.0)])', 2100.0)\n"
                 "case('cart_total([Line(\"Ручка\", 0.1, 3)])', 0.3, \"Округлите сумму до двух знаков\")\n"
                 "case('cart_total([])', 0, \"Пустая корзина — 0\")",
    },
    "dc_playlist": {
        "level": "medium",
        "title": {"ru": "Свой список у каждого плейлиста"},
        "text": {"ru": "Класс <code>Playlist</code> даже не создаётся: Python пишет <code>ValueError: mutable default … use default_factory</code>. Исправьте поле <code>songs</code>, чтобы у каждого плейлиста был свой пустой список, и добавьте метод <code>add(self, song: str) -&gt; None</code>, который добавляет песню в конец."},
        "starter": "from dataclasses import dataclass\n\n\n@dataclass\nclass Playlist:\n    name: str\n    songs: list[str] = []",
        "hints": {"ru": [
            "Изменяемое значение по умолчанию задают через функцию: <code>field(default_factory=list)</code>. <code>field</code> импортируется из <code>dataclasses</code>.",
            "Метод <code>add</code> просто вызывает <code>self.songs.append(song)</code>.",
        ]},
        "solution": "from dataclasses import dataclass, field\n\n\n@dataclass\nclass Playlist:\n    name: str\n    songs: list[str] = field(default_factory=list)\n\n    def add(self, song: str) -> None:\n        self.songs.append(song)",
        "tests": "MORNING = Playlist(\"Утро\")\n"
                 "EVENING = Playlist(\"Вечер\")\n"
                 "MORNING.add(\"Song 1\")\n"
                 "MORNING.add(\"Song 2\")\n"
                 "case('MORNING.songs', [\"Song 1\", \"Song 2\"])\n"
                 "case('EVENING.songs', [], \"У каждого плейлиста свой список: field(default_factory=list)\")\n"
                 "case('Playlist(\"Свой\", [\"a\"]).songs', [\"a\"])",
    },
    "dc_version": {
        "level": "medium",
        "title": {"ru": "Версии, которые сравниваются правильно"},
        "text": {"ru": "Строки сравниваются по буквам, поэтому <code>\"1.10.0\" &lt; \"1.9.0\"</code>. Опишите dataclass <code>Version</code> с полями <code>major</code>, <code>minor</code>, <code>patch</code> (все <code>int</code>), который умеет сравниваться через <code>&lt;</code> и <code>&gt;</code>. Добавьте метод класса <code>parse(text)</code>, который делает версию из строки <code>\"1.10.2\"</code>, и <code>__str__</code>, который возвращает её обратно строкой."},
        "starter": "from dataclasses import dataclass\n\n\n@dataclass\nclass Version:\n    major: int\n    minor: int\n    patch: int\n\n    # ваш код",
        "hints": {"ru": [
            "<code>@dataclass(order=True)</code> добавляет сравнение <code>&lt;</code>, <code>&gt;</code>: поля сравниваются по порядку, как кортеж.",
            "Метод класса: <code>@classmethod</code> и <code>def parse(cls, text: str) -&gt; \"Version\":</code>. Внутри — <code>cls(*map(int, text.split(\".\")))</code>.",
            "<code>__str__</code> собирает строку: <code>f\"{self.major}.{self.minor}.{self.patch}\"</code>.",
        ]},
        "solution": "from dataclasses import dataclass\n\n\n@dataclass(order=True)\nclass Version:\n    major: int\n    minor: int\n    patch: int\n\n    @classmethod\n    def parse(cls, text: str) -> \"Version\":\n        return cls(*map(int, text.split(\".\")))\n\n    def __str__(self) -> str:\n        return f\"{self.major}.{self.minor}.{self.patch}\"",
        "tests": "case('Version.parse(\"1.10.2\")', Version(1, 10, 2))\n"
                 "case('str(Version.parse(\"1.10.2\"))', \"1.10.2\")\n"
                 "case('Version.parse(\"1.10.0\") > Version.parse(\"1.9.9\")', True, \"Сравнение по числам, а не по строкам: @dataclass(order=True)\")\n"
                 "case('[str(v) for v in sorted(map(Version.parse, [\"2.0.0\", \"1.10.0\", \"1.2.3\"]))]', [\"1.2.3\", \"1.10.0\", \"2.0.0\"])",
    },
    "dc_validate": {
        "level": "hard",
        "title": {"ru": "Проверка полей в __post_init__"},
        "text": {"ru": "dataclass сам не проверяет данные. Добавьте в <code>Product</code> метод <code>__post_init__</code>: он вызывается сразу после <code>__init__</code>. Пусть он убирает пробелы по краям названия, бросает <code>ValueError(\"title is empty\")</code>, если название пустое, и <code>ValueError(\"price is negative\")</code>, если цена меньше нуля."},
        "starter": "from dataclasses import dataclass\n\n\n@dataclass\nclass Product:\n    title: str\n    price: float\n\n    # ваш код",
        "hints": {"ru": [
            "<code>def __post_init__(self) -&gt; None:</code> — внутри доступны <code>self.title</code> и <code>self.price</code>.",
            "Сначала <code>self.title = self.title.strip()</code>, потом проверка <code>if not self.title:</code>.",
        ]},
        "solution": "from dataclasses import dataclass\n\n\n@dataclass\nclass Product:\n    title: str\n    price: float\n\n    def __post_init__(self) -> None:\n        self.title = self.title.strip()\n        if not self.title:\n            raise ValueError(\"title is empty\")\n        if self.price < 0:\n            raise ValueError(\"price is negative\")",
        "tests": "def message(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except ValueError as error:\n"
                 "        return str(error)\n"
                 "    return \"no error\"\n"
                 "case('Product(\"  Чай \", 450.0).title', \"Чай\", \"Пробелы по краям названия уберите: strip()\")\n"
                 "case('message(lambda: Product(\"   \", 100.0))', \"title is empty\")\n"
                 "case('message(lambda: Product(\"Чай\", -1.0))', \"price is negative\")\n"
                 "case('Product(\"Чай\", 0.0).price', 0.0, \"Цена 0 допустима\")",
    },
    "dc_frozen": {
        "level": "hard",
        "title": {"ru": "Неизменяемая точка"},
        "text": {"ru": "Сейчас метод <code>moved</code> меняет саму точку, и это ломает код, который её где-то сохранил. Сделайте <code>Point</code> неизменяемым: присваивание <code>p.x = 5</code> должно бросать ошибку. А <code>moved(dx, dy)</code> пусть возвращает новую точку. Неизменяемые точки к тому же можно класть в множество."},
        "starter": "from dataclasses import dataclass\n\n\n@dataclass\nclass Point:\n    x: int\n    y: int\n\n    def moved(self, dx, dy):\n        self.x += dx\n        self.y += dy\n        return self",
        "hints": {"ru": [
            "<code>@dataclass(frozen=True)</code> запрещает менять поля после создания: при попытке будет <code>FrozenInstanceError</code>.",
            "Новая точка: <code>return Point(self.x + dx, self.y + dy)</code>.",
        ]},
        "solution": "from dataclasses import dataclass\n\n\n@dataclass(frozen=True)\nclass Point:\n    x: int\n    y: int\n\n    def moved(self, dx: int, dy: int) -> \"Point\":\n        return Point(self.x + dx, self.y + dy)",
        "tests": "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "P = Point(1, 2)\n"
                 "case('P.moved(2, 3)', Point(3, 5))\n"
                 "case('P', Point(1, 2), \"moved возвращает новую точку, а старая не меняется\")\n"
                 "case('raises(lambda: setattr(P, \"x\", 5))', \"FrozenInstanceError\", \"Поля нельзя менять: @dataclass(frozen=True)\")\n"
                 "case('len({Point(1, 2), Point(1, 2), Point(0, 0)})', 2, \"Одинаковые неизменяемые точки в множестве считаются одной\")",
    },
    "dc_from_dict": {
        "level": "hard",
        "title": {"ru": "Свой маленький Pydantic"},
        "text": {"ru": "Из формы все значения приходят строками. Напишите <code>from_dict(cls, data)</code>: создайте объект dataclass <code>cls</code> из словаря <code>data</code>, приведя каждое поле к типу из его аннотации (<code>\"3\"</code> → <code>3</code> для <code>int</code>). Лишние ключи пропускайте. Если поля нет, пусть будет <code>KeyError</code>, если значение не приводится — <code>ValueError</code>."},
        "starter": "from dataclasses import dataclass, fields\n\n\n@dataclass\nclass Order:\n    product: str\n    quantity: int\n    price: float\n\n\ndef from_dict(cls, data):\n    # ваш код\n    pass",
        "hints": {"ru": [
            "<code>fields(cls)</code> возвращает поля dataclass. У каждого есть <code>name</code> и <code>type</code>; для <code>quantity</code> это <code>int</code>.",
            "Тип можно вызвать как функцию: <code>int(\"3\")</code> — это то же, что <code>field.type(\"3\")</code>.",
            "Соберите словарь <code>{f.name: f.type(data[f.name]) for f in fields(cls)}</code> и передайте его в <code>cls(**...)</code>.",
        ]},
        "solution": "from dataclasses import dataclass, fields\n\n\n@dataclass\nclass Order:\n    product: str\n    quantity: int\n    price: float\n\n\ndef from_dict(cls, data):\n    values = {f.name: f.type(data[f.name]) for f in fields(cls)}\n    return cls(**values)",
        "tests": "def raises(fn):\n"
                 "    try:\n"
                 "        fn()\n"
                 "    except Exception as error:\n"
                 "        return type(error).__name__\n"
                 "    return \"no error\"\n"
                 "case('from_dict(Order, {\"product\": \"Чай\", \"quantity\": \"3\", \"price\": \"450.5\"})', Order(\"Чай\", 3, 450.5), \"Строки из формы приведите к типам полей: int(\\\"3\\\"), float(\\\"450.5\\\")\")\n"
                 "case('from_dict(Order, {\"product\": \"Чай\", \"quantity\": 2, \"price\": 100, \"extra\": \"x\"})', Order(\"Чай\", 2, 100.0), \"Лишние ключи пропускайте\")\n"
                 "case('type(from_dict(Order, {\"product\": \"Чай\", \"quantity\": \"1\", \"price\": \"5\"}).price).__name__', \"float\")\n"
                 "case('raises(lambda: from_dict(Order, {\"product\": \"Чай\"}))', \"KeyError\", \"Нет поля — KeyError\")\n"
                 "case('raises(lambda: from_dict(Order, {\"product\": \"Чай\", \"quantity\": \"три\", \"price\": \"1\"}))', \"ValueError\")",
    },
    "ent_binary": {
        "level": "easy",
        "title": {"ru": "В двоичную систему"},
        "text": {"ru": "Напишите <code>to_binary(n)</code>: верните двоичную запись неотрицательного целого числа <code>n</code> строкой, без приставки <code>0b</code>. Сделайте это делением на 2, без <code>bin()</code> и <code>format()</code>."},
        "starter": "def to_binary(n):\n    # ваш код\n    pass",
        "hints": {"ru": ["Остаток <code>n % 2</code> — младшая двоичная цифра, <code>n // 2</code> — число без неё.", "Новую цифру добавляйте слева: <code>digits = str(n % 2) + digits</code>.", "Для нуля цикл не выполнится ни разу — верните <code>\"0\"</code> отдельно."]},
        "solution": "def to_binary(n):\n    if n == 0:\n        return \"0\"\n    digits = \"\"\n    while n > 0:\n        digits = str(n % 2) + digits\n        n //= 2\n    return digits",
        "tests": "case('to_binary(45)', \"101101\")\ncase('to_binary(8)', \"1000\")\ncase('to_binary(1)', \"1\")\ncase('to_binary(0)', \"0\")\ncase('to_binary(255)', \"11111111\")"
    },
    "ent_digits": {
        "level": "easy",
        "title": {"ru": "Цифры числа"},
        "text": {"ru": "Напишите <code>digit_stats(n)</code>: для неотрицательного целого <code>n</code> верните кортеж <code>(сумма цифр, количество цифр)</code>. Работайте с числом через <code>%</code> и <code>//</code>. У нуля одна цифра."},
        "starter": "def digit_stats(n):\n    # ваш код\n    pass",
        "hints": {"ru": ["<code>n % 10</code> — последняя цифра, <code>n //= 10</code> отбрасывает её.", "Цикл <code>while n &gt; 0</code> для нуля не выполнится: проверьте <code>n == 0</code> заранее."]},
        "solution": "def digit_stats(n):\n    if n == 0:\n        return (0, 1)\n    total = 0\n    count = 0\n    while n > 0:\n        total += n % 10\n        n //= 10\n        count += 1\n    return (total, count)",
        "tests": "case('digit_stats(2024)', (8, 4))\ncase('digit_stats(7)', (7, 1))\ncase('digit_stats(0)', (0, 1))\ncase('digit_stats(99999)', (45, 5))"
    },
    "ent_divisors": {
        "level": "easy",
        "title": {"ru": "Количество делителей"},
        "text": {"ru": "Напишите <code>count_divisors(n)</code>: сколько у натурального числа <code>n</code> делителей, включая 1 и само число. Например, у 12 их шесть: 1, 2, 3, 4, 6, 12."},
        "starter": "def count_divisors(n):\n    # ваш код\n    pass",
        "hints": {"ru": ["Делитель — число <code>d</code>, для которого <code>n % d == 0</code>.", "Переберите <code>d</code> в <code>range(1, n + 1)</code>: без <code>+ 1</code> само число не попадёт в проверку."]},
        "solution": "def count_divisors(n):\n    count = 0\n    for d in range(1, n + 1):\n        if n % d == 0:\n            count += 1\n    return count",
        "tests": "case('count_divisors(12)', 6)\ncase('count_divisors(1)', 1)\ncase('count_divisors(13)', 2)\ncase('count_divisors(36)', 9)"
    },
    "ent_gcd": {
        "level": "easy",
        "title": {"ru": "НОД по алгоритму Евклида"},
        "text": {"ru": "Напишите <code>gcd(a, b)</code> — наибольший общий делитель двух неотрицательных чисел по алгоритму Евклида: пока <code>b</code> не ноль, заменяйте пару <code>(a, b)</code> на <code>(b, a % b)</code>. Модуль <code>math</code> не используйте."},
        "starter": "def gcd(a, b):\n    # ваш код\n    pass",
        "hints": {"ru": ["Обе замены делаются одновременно: <code>a, b = b, a % b</code>.", "Когда <code>b</code> стал нулём, ответ лежит в <code>a</code>."]},
        "solution": "def gcd(a, b):\n    while b != 0:\n        a, b = b, a % b\n    return a",
        "tests": "case('gcd(48, 18)', 6)\ncase('gcd(17, 5)', 1)\ncase('gcd(0, 7)', 7)\ncase('gcd(100, 10)', 10)"
    },
    "ent_palindrome": {
        "level": "easy",
        "title": {"ru": "Палиндром"},
        "text": {"ru": "Напишите <code>is_palindrome(s)</code>: верните <code>True</code>, если строка читается одинаково слева направо и справа налево. Пробелы и регистр букв не учитываются. Пустая строка — палиндром."},
        "starter": "def is_palindrome(s):\n    # ваш код\n    pass",
        "hints": {"ru": ["Уберите пробелы и приведите к одному регистру: <code>s.replace(\" \", \"\").lower()</code>.", "Строка задом наперёд — срез <code>s[::-1]</code>."]},
        "solution": "def is_palindrome(s):\n    s = s.replace(\" \", \"\").lower()\n    return s == s[::-1]",
        "tests": "case('is_palindrome(\"Қазақ\")', True)\ncase('is_palindrome(\"Never odd or even\")', True)\ncase('is_palindrome(\"Python\")', False)\ncase('is_palindrome(\"\")', True)\ncase('is_palindrome(\"ab\")', False)"
    },
    "ent_from_base": {
        "level": "medium",
        "title": {"ru": "Из любой системы в десятичную"},
        "text": {"ru": "Напишите <code>from_base(digits, base)</code>: переведите запись числа <code>digits</code> в системе с основанием <code>base</code> (от 2 до 16) в обычное целое число. Цифры больше 9 — буквы A–F, строчные тоже подходят. <code>int(digits, base)</code> не используйте."},
        "starter": "def from_base(digits, base):\n    # ваш код\n    pass",
        "hints": {"ru": ["Значение цифры — её номер в строке <code>\"0123456789ABCDEF\"</code>: <code>\"0123456789ABCDEF\".index(ch)</code>.", "Идите слева направо: <code>result = result * base + значение</code>.", "Строчные буквы переведите в заглавные: <code>digits.upper()</code>."]},
        "solution": "def from_base(digits, base):\n    alphabet = \"0123456789ABCDEF\"\n    result = 0\n    for ch in digits.upper():\n        result = result * base + alphabet.index(ch)\n    return result",
        "tests": "case('from_base(\"101101\", 2)', 45)\ncase('from_base(\"55\", 8)', 45)\ncase('from_base(\"2D\", 16)', 45)\ncase('from_base(\"ff\", 16)', 255)\ncase('from_base(\"0\", 2)', 0)\ncase('from_base(\"1000\", 3)', 27)"
    },
    "ent_bubble": {
        "level": "medium",
        "title": {"ru": "Пузырьковая сортировка"},
        "text": {"ru": "Напишите <code>bubble_sort(nums)</code>: отсортируйте копию списка по возрастанию пузырьком и верните кортеж <code>(отсортированный список, число обменов)</code>. Исходный список не меняйте, <code>sort()</code> и <code>sorted()</code> не используйте."},
        "starter": "def bubble_sort(nums):\n    # ваш код\n    pass",
        "hints": {"ru": ["Копия — <code>a = nums[:]</code>.", "Внешний цикл — проходы, внутренний сравнивает соседей <code>a[j]</code> и <code>a[j + 1]</code>.", "Обмен: <code>a[j], a[j + 1] = a[j + 1], a[j]</code>, и сразу <code>swaps += 1</code>."]},
        "solution": "def bubble_sort(nums):\n    a = nums[:]\n    swaps = 0\n    for i in range(len(a) - 1):\n        for j in range(len(a) - 1 - i):\n            if a[j] > a[j + 1]:\n                a[j], a[j + 1] = a[j + 1], a[j]\n                swaps += 1\n    return (a, swaps)",
        "tests": {
                "ru": "src = [5, 3, 8, 1]\ncase('bubble_sort(src)', ([1, 3, 5, 8], 4))\ncase('src', [5, 3, 8, 1], \"Исходный список менять нельзя: сортируйте копию nums[:]\")\ncase('bubble_sort([1, 2, 3])', ([1, 2, 3], 0))\ncase('bubble_sort([3, 2, 1])', ([1, 2, 3], 3))\ncase('bubble_sort([])', ([], 0))",
                "kk": "src = [5, 3, 8, 1]\ncase('bubble_sort(src)', ([1, 3, 5, 8], 4))\ncase('src', [5, 3, 8, 1], \"Бастапқы тізімді өзгертуге болмайды: nums[:] көшірмесін сұрыптаңыз\")\ncase('bubble_sort([1, 2, 3])', ([1, 2, 3], 0))\ncase('bubble_sort([3, 2, 1])', ([1, 2, 3], 3))\ncase('bubble_sort([])', ([], 0))",
                "en": "src = [5, 3, 8, 1]\ncase('bubble_sort(src)', ([1, 3, 5, 8], 4))\ncase('src', [5, 3, 8, 1], \"Do not change the original list: sort the copy nums[:]\")\ncase('bubble_sort([1, 2, 3])', ([1, 2, 3], 0))\ncase('bubble_sort([3, 2, 1])', ([1, 2, 3], 3))\ncase('bubble_sort([])', ([], 0))"
        }
    },
    "ent_second": {
        "level": "medium",
        "title": {"ru": "Второй максимум"},
        "text": {"ru": "Напишите <code>second_max(nums)</code>: верните второе по величине <em>различное</em> значение списка за один проход, без сортировки. Если различных значений меньше двух, верните <code>None</code>. Для <code>[3, 7, 7, 5]</code> ответ 5."},
        "starter": "def second_max(nums):\n    # ваш код\n    pass",
        "hints": {"ru": ["Храните две переменные: <code>first</code> и <code>second</code>, обе сначала <code>None</code>.", "Новое число больше <code>first</code> — старый <code>first</code> становится <code>second</code>.", "Число, равное <code>first</code>, пропускайте: нужно различное значение."]},
        "solution": "def second_max(nums):\n    first = second = None\n    for x in nums:\n        if first is None or x > first:\n            first, second = x, first\n        elif x != first and (second is None or x > second):\n            second = x\n    return second",
        "tests": "case('second_max([3, 7, 7, 5])', 5)\ncase('second_max([1, 2])', 1)\ncase('second_max([5, 5])', None)\ncase('second_max([9, 1, 8, 9, 2])', 8)\ncase('second_max([-3, -1, -2])', -2)"
    },
    "ent_power": {
        "level": "medium",
        "title": {"ru": "Рекурсия: быстрая степень"},
        "text": {"ru": "Напишите рекурсивную <code>power(a, n)</code> — <code>a</code> в степени <code>n</code> (n ≥ 0) без <code>**</code> и <code>pow</code>. Если <code>n</code> чётное, используйте <code>power(a, n // 2)</code> один раз и возведите результат в квадрат: так вызовов будет мало даже для <code>n = 1000</code>."},
        "starter": "def power(a, n):\n    # ваш код\n    pass",
        "hints": {"ru": ["Базовый случай: <code>n == 0</code> — ответ 1.", "Чётное <code>n</code>: <code>half = power(a, n // 2)</code>, ответ <code>half * half</code>.", "Нечётное <code>n</code>: <code>a * power(a, n - 1)</code>."]},
        "solution": "def power(a, n):\n    if n == 0:\n        return 1\n    if n % 2 == 0:\n        half = power(a, n // 2)\n        return half * half\n    return a * power(a, n - 1)",
        "tests": {
                "ru": "case('power(2, 10)', 1024)\ncase('power(3, 0)', 1)\ncase('power(5, 3)', 125)\ncase('power(2, 1000) == 2 ** 1000', True, \"Для n = 1000 используйте половину степени: power(a, n // 2) один раз\")",
                "kk": "case('power(2, 10)', 1024)\ncase('power(3, 0)', 1)\ncase('power(5, 3)', 125)\ncase('power(2, 1000) == 2 ** 1000', True, \"n = 1000 үшін дәреженің жартысын қолданыңыз: power(a, n // 2) бір рет\")",
                "en": "case('power(2, 10)', 1024)\ncase('power(3, 0)', 1)\ncase('power(5, 3)', 125)\ncase('power(2, 1000) == 2 ** 1000', True, \"For n = 1000 use half the power: call power(a, n // 2) once\")"
        }
    },
    "ent_path": {
        "level": "hard",
        "title": {"ru": "Кратчайший путь в графе"},
        "text": {"ru": "Граф задан словарём: у каждого города список соседей. Напишите <code>shortest(graph, start, end)</code>: наименьшее число дорог от <code>start</code> до <code>end</code>. Если пути нет, верните <code>None</code>, если города совпадают — 0."},
        "starter": "from collections import deque\n\ndef shortest(graph, start, end):\n    # ваш код\n    pass",
        "hints": {"ru": ["Обход в ширину: очередь <code>deque([start])</code> и словарь расстояний <code>{start: 0}</code>.", "Берите город из начала очереди (<code>popleft</code>), непосещённым соседям ставьте расстояние на 1 больше и добавляйте их в конец.", "Ответ — <code>steps.get(end)</code>: для недостижимого города это <code>None</code>."]},
        "solution": "from collections import deque\n\ndef shortest(graph, start, end):\n    steps = {start: 0}\n    queue = deque([start])\n    while queue:\n        town = queue.popleft()\n        for nxt in graph.get(town, []):\n            if nxt not in steps:\n                steps[nxt] = steps[town] + 1\n                queue.append(nxt)\n    return steps.get(end)",
        "tests": "g = {\"A\": [\"B\", \"C\"], \"B\": [\"A\", \"D\"], \"C\": [\"A\", \"D\", \"E\"], \"D\": [\"B\", \"C\", \"F\"], \"E\": [\"C\", \"F\"], \"F\": [\"D\", \"E\"], \"G\": []}\ncase('shortest(g, \"A\", \"F\")', 3)\ncase('shortest(g, \"B\", \"E\")', 3)\ncase('shortest(g, \"A\", \"A\")', 0)\ncase('shortest(g, \"A\", \"G\")', None)\ncase('shortest(g, \"A\", \"B\")', 1)"
    },
}


def pick(value, lang):
    if isinstance(value, dict):
        return value.get(lang) or value["ru"]
    return value


# Переводы задач: tools/i18n/practice.json, {язык: {"tasks": {задача: {title, text, hints}}, "code": [[ru, перевод], ...]}}.
# "code" — замены строк в коде и тестах (приветствия, примеры данных, подсказки проверок); имена в коде не меняются.
PRACTICE_TR_PATH = ROOT / "tools" / "i18n" / "practice.json"
PRACTICE_TR = json.loads(PRACTICE_TR_PATH.read_text(encoding="utf-8")) if PRACTICE_TR_PATH.exists() else {}


def text_of(slug, field, lang):
    translated = PRACTICE_TR.get(lang, {}).get("tasks", {}).get(slug, {}).get(field)
    return translated if translated else pick(TASKS[slug][field], lang)


def code_of(slug, field, lang):
    code = pick(TASKS[slug][field], lang)
    for ru, tr in PRACTICE_TR.get(lang, {}).get("code", []):
        code = code.replace(ru, tr)
    return code


def esc(code):
    return html.escape(code, quote=False)


def task_html(slug, number, lang):
    """number=None — задача без номера и без анимации появления («Задача дня» вставляется на главную скриптом)"""
    task = TASKS[slug]
    title = text_of(slug, "title", lang) if number is None else f"{number}. {text_of(slug, 'title', lang)}"
    level = task["level"]
    hints = text_of(slug, "hints", lang)
    rows = max(5, code_of(slug, "starter", lang).count("\n") + 3)
    hint_items = "\n".join(f'<li hidden tabindex="-1"><strong>{pick(UI["hint"], lang)} {i}.</strong> {h}</li>' for i, h in enumerate(hints, 1))
    return f'''<article class="task{"" if number is None else " reveal"}" data-task="{slug}" data-level="{level}">
<div class="task-head"><h3>{title}</h3><span class="level level-{level}"><span class="visually-hidden">{pick(UI["level"], lang)}: </span>{LEVELS[level][lang]}</span></div>
<p>{text_of(slug, "text", lang)}</p>
<textarea class="editor-area" rows="{rows}" spellcheck="false" aria-label="{pick(UI["answer"], lang)}: {html.escape(title)}">{esc(code_of(slug, "starter", lang))}</textarea>
<div class="tool-row"><button class="btn btn-primary" type="button" data-check>{pick(UI["check"], lang)}</button><button class="btn btn-secondary" type="button" data-reset>{pick(UI["reset"], lang)}</button></div>
<div data-output></div>
<div class="hints" data-hints>
<button class="btn btn-secondary hint-next" type="button" data-hint-next>{pick(UI["hint"], lang)} 1 / {len(hints)}</button>
<ol class="hint-list" aria-label="{pick(UI["hints"], lang)}" aria-live="polite">
{hint_items}
</ol>
</div>
<details class="solution"><summary>{pick(UI["solution"], lang)}</summary><pre><code>{esc(code_of(slug, "solution", lang))}</code></pre></details>
<template data-kind="tests">{esc(code_of(slug, "tests", lang))}</template>
</article>'''


def build(lang):
    # Навигация по разделам: задач много, к нужной теме переходят одним нажатием
    links = "\n".join(f'<a href="#{section["id"]}">{pick(section["title"], lang)} ({len(section["tasks"])})</a>' for section in SECTIONS)
    out = [f'<div class="container"><nav class="page-toc" aria-label="{pick(UI["sections"], lang)}">\n{links}\n</nav></div>']
    number = 0
    for section in SECTIONS:
        articles = []
        for slug in section["tasks"]:
            number += 1
            articles.append(task_html(slug, number, lang))
        out.append(f'''<section class="section task-section" id="{section["id"]}" aria-labelledby="{section["id"]}-title">
<div class="container">
<div class="section-head reveal">
<h2 id="{section["id"]}-title">{pick(section["title"], lang)}</h2>
<p>{pick(section["lead"], lang)}</p>
</div>
''' + "\n".join(articles) + "\n</div>\n</section>")
    return "\n".join(out)


def total():
    return sum(len(section["tasks"]) for section in SECTIONS)


# «Задача дня» на главной (features.js, блок [data-daily]). Номер дня — дни с 1970-01-01 по времени Алматы (UTC+5);
# в день DAILY_EPOCH показывается первая задача списка. Сначала лёгкие задачи из первых разделов, потом средние,
# потом сложные. Только чистый Python: без Flask и баз данных, чтобы на главной не грузить лишнего
DAILY_EPOCH = (date(2026, 12, 10) - date(1970, 1, 1)).days
DAILY_SKIP = re.compile(r"^\s*(?:from|import)\s+(?:flask|sqlite3)\b", re.M)


def daily_pool():
    order = {"easy": 0, "medium": 1, "hard": 2}
    pool = [slug for section in SECTIONS for slug in section["tasks"]
            if not DAILY_SKIP.search(pick(TASKS[slug]["solution"], "ru") + "\n" + pick(TASKS[slug]["tests"], "ru"))]
    return sorted(pool, key=lambda slug: order[TASKS[slug]["level"]])


def daily_files(lang):
    """Файл на задачу (assets/data/daily/<язык>/<номер>.json): главная скачивает только сегодняшнюю, около 3 КБ"""
    return {f"{n}.json": json.dumps({"slug": slug, "html": task_html(slug, None, lang)}, ensure_ascii=False) + "\n"
            for n, slug in enumerate(daily_pool())}


def main():
    check = "--check" in sys.argv
    stale = []

    def update(path, new):
        if not path.exists() or path.read_text(encoding="utf-8") != new:
            stale.append(path.relative_to(ROOT).as_posix())
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(new, encoding="utf-8", newline="\n")

    for lang, path in (("ru", ROOT / "practice.html"), ("kk", ROOT / "kk" / "practice.html"), ("en", ROOT / "en" / "practice.html")):
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        if "<!-- tasks:start -->" not in text:
            sys.exit(f"{path}: нет метки <!-- tasks:start -->")
        new = re.sub(r"<!-- tasks:start -->.*?<!-- tasks:end -->",
                     lambda m: "<!-- tasks:start -->\n" + build(lang) + "\n<!-- tasks:end -->", text, flags=re.S)
        # Число стоит и в атрибуте, и в тексте: без JavaScript и для поиска оно должно быть верным
        new = re.sub(r'data-tasks-total="\d+">\d*<', f'data-tasks-total="{total()}">{total()}<', new)
        update(path, new)
    # «Задача дня»: файлы задач и на главных страницах — сколько их и с какого дня отсчёт
    for lang, index in (("ru", ROOT / "index.html"), ("kk", ROOT / "kk" / "index.html"), ("en", ROOT / "en" / "index.html")):
        folder = ROOT / "assets" / "data" / "daily" / lang
        files = daily_files(lang)
        for name, content in files.items():
            update(folder / name, content)
        for old in sorted(folder.glob("*.json")) if folder.exists() else []:
            if old.name not in files:
                stale.append(old.relative_to(ROOT).as_posix())
                if not check:
                    old.unlink()
        update(index, re.sub(r'data-daily-count="\d+" data-daily-epoch="\d+"',
                             f'data-daily-count="{len(files)}" data-daily-epoch="{DAILY_EPOCH}"', index.read_text(encoding="utf-8")))
    # Число задач (total) в тексте страниц, на progress.html и в tools/seo.json вписывает tools/layout.py: запустите его после этой сборки
    if check:
        if stale:
            print("Задачи на страницах отличаются от tools/build_practice.py. Запустите python tools/build_practice.py:")
            print("\n".join("  " + s for s in stale))
            sys.exit(1)
        print("Задачи на страницах актуальны")
        return
    print(f"Задач: {total()}, обновлено файлов: {len(stale)}. Число задач в тексте страниц обновит python tools/layout.py")


if __name__ == "__main__":
    main()
