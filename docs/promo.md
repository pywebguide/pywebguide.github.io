# Продвижение PyWeb Guide: готовые тексты для бесплатных площадок

Папка `docs/` не публикуется на сайте (см. `.github/workflows/pages.yml`). Здесь собраны тексты, которые
публикуете вы сами, со своих аккаунтов: Хабр, Reddit, Hacker News и Telegram не разрешают постить ботам,
а пост от живого автора, который отвечает в комментариях, работает намного лучше.

Общие правила для всех площадок:

- Сразу пишите, что вы автор. Скрытая реклама — самый быстрый способ получить бан.
- Одна площадка в несколько дней, а не всё в один день: так успеете ответить на комментарии и поправить
  сайт по замечаниям до следующего поста.
- Первые 2–3 часа после публикации отвечайте на каждый комментарий.
- Говорите точно: Flask в браузере работает через `test_client` внутри Pyodide, настоящего сервера с сокетом
  нет. Технари это заметят, а честная формулировка звучит даже интереснее.
- Откуда пришли люди, видно в GoatCounter (раздел Referrers), отдельные метки в ссылках не нужны.

## 0. Перед первым постом

1. **Влить ветку в `main`.** Без этого README.md, английский код и скриншоты не появятся ни на GitHub, ни на сайте.
2. **Описание и топики репозитория.** GitHub → репозиторий → шестерёнка у блока About:
   - Description: `Free interactive course for beginners: from your first line of Python to a website with Flask or Django. Python runs in the browser (Pyodide), no install, no sign-up. English · Русский · Қазақша`
   - Website: `https://pywebguide.github.io/`
   - Topics: `python flask django fastapi pyodide webassembly interactive-tutorial python-tutorial learn-python web-development beginner-friendly sqlite education free-course russian kazakh github-pages`
3. **Лицензия.** Файла LICENSE нет. Подборки вроде awesome-* и free-programming-books смотрят на это, а люди
   не знают, можно ли брать материалы для занятий. Частый выбор для учебных текстов — CC BY 4.0 (тексты) и
   MIT (код); решать вам и, если нужно, вашему вузу.
4. **Яндекс Вебмастер** (если ещё не добавлен) и повторная отправка `sitemap.xml` в Google Search Console.

## 1. Порядок

| Неделя | Площадка | Язык | Зачем |
|---|---|---|---|
| 1 | GitHub: README, топики, подборки (раздел 8) | EN | Ссылки и звёзды, на них смотрят все остальные |
| 1–2 | Telegram и чаты вузов Казахстана (разделы 6–7) | РУС, ҚАЗ | Первые живые ученики и отзывы |
| 2 | Хабр (раздел 2) | РУС | Главный источник трафика и ссылок в СНГ |
| 3 | Reddit r/flask, затем r/learnpython (раздел 3) | EN | Англоязычные новички |
| 3–4 | Dev.to (раздел 5) | EN | Ссылка и поиск по англоязычным статьям |
| 4 | Show HN (раздел 4) | EN | Разовый всплеск, если зайдёт |
| 4 | PyCoder's Weekly: форма «Submit a link» | EN | Бесплатная заявка в рассылку |

---

## 2. Хабр: статья (РУС)

Хабр не любит рекламу, но любит разбор того, как что-то устроено. Хабы: «Python», «Flask», «Учебный процесс
в IT», «WebAssembly». Метки: `python, flask, pyodide, webassembly, github pages, обучение программированию`.

**Заголовок:** Flask и SQLite прямо в браузере, без бэкенда: как я сделал учебник по Python на GitHub Pages

**Текст:**

> Я учусь в Северо-Казахстанском университете и сделал бесплатный учебный сайт для тех, кто никогда не
> программировал: от первой строки на Python до своего сайта на Flask или Django. Хотелось, чтобы новичок
> ничего не устанавливал и не регистрировался — открыл страницу, нажал «Запустить» и увидел результат.
> Сайт статический, живёт на GitHub Pages, сервера у меня нет. Расскажу, как на нём работает Python, Flask
> и автопроверка задач, и на что пришлось наткнуться.
>
> Сайт: https://pywebguide.github.io/ (есть версии на казахском и английском), код открыт на GitHub.
>
> ### Python в браузере: Pyodide в Web Worker
>
> Python запускает Pyodide — CPython, собранный в WebAssembly. Он весит несколько мегабайт, поэтому
> страница его не грузит: Pyodide скачивается при первом нажатии «Запустить», и показатели загрузки
> страницы от него не страдают.
>
> Работает Pyodide в отдельном потоке (Web Worker), который создаётся из строки через `Blob`, — так
> не нужен отдельный файл, а интерфейс не замирает, пока выполняется код ученика. Вывод `print` приходит
> в страницу сообщениями по мере выполнения.
>
> Первая проблема — бесконечный цикл. У новичка `while True:` случается в первый же день. Прервать Python
> внутри Pyodide мягко можно через `SharedArrayBuffer`, но для него нужны заголовки COOP/COEP, а GitHub Pages
> свои заголовки ставить не даёт. Поэтому решение грубое и надёжное: если код выполняется дольше 10 секунд,
> поток просто уничтожается (`worker.terminate()`), а при следующем запуске создаётся новый. Ученик видит
> понятное сообщение, а не зависшую вкладку.
>
> Вторая — `input()`. В браузере он не работает, поэтому вместо трассировки ученик получает подсказку:
> задайте значение прямо в коде.
>
> ### Flask без сервера
>
> Самое интересное — первый проект, список задач на Flask. Хотелось, чтобы его можно было попробовать прямо
> на странице, до установки Python на компьютер.
>
> Flask ставится в Pyodide через `micropip` при первом `import flask` (вместе с Python это около 15 МБ,
> один раз). Дальше хитрость: настоящего сервера с сокетом в браузере нет, но у Flask есть `test_client`,
> который прогоняет запрос через всё приложение — маршруты, шаблоны Jinja, `redirect`, `url_for` — без сети.
>
> На странице нарисовано маленькое окно браузера: адресная строка и `<iframe sandbox>`. Ответ Flask
> вставляется в iframe через `srcdoc`. Ссылки и формы внутри окна перехватываются: клик по ссылке превращается
> в `GET`, отправка формы — в `POST` с данными формы, и всё это уходит в `test_client` внутри воркера.
> Если Flask ответил перенаправлением (а после `POST` в учебном проекте так всегда), окно само делает
> следующий `GET`, как настоящий браузер.
>
> Приложение живёт между запросами: пространство имён с `app` сохраняется, поэтому добавленные задачи
> не пропадают. В пятом шаге задачи хранятся в SQLite — файл `tasks.db` создаётся рядом с `app.py`
> в памяти браузера (для этого коду подставляется `__file__`). Получается честный цикл
> «форма → POST → запись в базу → редирект → GET → страница со списком», который можно пощёлкать руками.
>
> Важно: это не «сервер в браузере», а тот же Flask, которому запросы передаются напрямую. Для учебной
> задачи разницы почти нет, а установка не нужна.
>
> ### Автопроверка задач
>
> На сайте 78 задач. Проверка — обычный Python-файл `checker.py`, который выполняется в том же Pyodide.
> Тест задачи записывается так:
>
> ```python
> case('greet("Анна")', "Привет, Анна!", "подсказка")
> ```
>
> Выражение вычисляется в коде ученика, и если ответ не совпал, ученик видит выражение, ожидаемый и полученный
> результат и подсказку. Для первых уроков, где функций ещё нет, есть `printed()` — что программа напечатала.
> HTML-задачи проверяются разбором разметки через `html.parser`.
>
> Ещё одна вещь, которой не хватает новичкам, — понятные ошибки. Есть таблица из нескольких десятков шаблонов:
> `TemplateNotFound`, `Working outside of request context`, `NameError` и другие превращаются в объяснение
> по-человечески: что случилось и что поправить.
>
> ### Как не сломать учебник: всё проверяет CI
>
> Самое неприятное в учебнике — пример, который не работает. Поэтому в GitHub Actions:
>
> - каждый пример с кнопкой «Запустить» выполняется настоящим Python на всех трёх языковых версиях;
> - каждая задача проверяется тем же `checker.py` на эталонном решении;
> - шаги проектов на Django и FastAPI проходятся по порядку в настоящем проекте, а вывод терминала,
>   показанный на странице, сравнивается с настоящим;
> - код после каждого шага первого проекта лежит в `.zip`, и CI проверяет, что он запускается.
>
> ### Три языка из одного источника
>
> Источник — русские страницы. Казахская и английская версии собираются скриптом из памяти переводов:
> одинаковые фразы на разных страницах переводятся один раз, так что термины совпадают. В английской версии
> переведены и код примеров, и вывод терминала, и скриншоты — и переведённый код тоже прогоняется в CI.
>
> ### Что получилось
>
> 13 уроков Python с нуля, 78 задач, разделы о том, как устроен сайт (запросы, шаблоны, базы данных, вход,
> REST API, тесты, Git), первый проект на Flask или Django по шагам, второй проект — API блога, FastAPI,
> публикация на PythonAnywhere и итоговый тест с сертификатом. Без регистрации, без рекламы, прогресс
> хранится в браузере, открытые страницы работают без интернета.
>
> Буду рад замечаниям — особенно от тех, кто учит программированию или только начинает: где непонятно,
> где ошибка, чего не хватает. Issues на GitHub открыты.

**Первый комментарий (от себя):** ссылка на репозиторий и вопрос к читателям, например: «Если преподаёте —
какой темы вам не хватает для занятий?»

---

## 3. Reddit (EN)

Перед постом прочитайте правила сабреддита в боковой панели: правила о саморекламе меняются, а пост в
неподходящем формате удаляют. Начните с r/flask (там терпимее к своим проектам), через несколько дней —
r/learnpython. Аккаунт без истории комментариев режут фильтры, поэтому заранее поучаствуйте в обсуждениях.

### r/flask

**Title:** I made a free interactive Flask tutorial where the to-do app runs right on the page (Pyodide + test_client)

**Body:**

> Hi! I'm a student and I built a free course for complete beginners: from the first line of Python to a
> to-do list in Flask (or Django), step by step.
>
> The part this sub might like: you can try the Flask app before installing anything. Pyodide runs in a
> Web Worker, Flask is installed with micropip on the first click, and a tiny in-page browser (an iframe)
> sends every link click and form submit to `app.test_client()`. Redirects after POST are followed like a real
> browser, and in the SQLite step the database lives in the browser's memory. It's not a real server, just
> Flask handling requests directly, but for learning the request → route → template → redirect loop it works.
>
> Every step shows the terminal output and has the code as a .zip, and CI runs all the examples.
>
> No sign-up, no ads, free. It's in English, Russian and Kazakh.
>
> https://pywebguide.github.io/en/project.html
>
> I'd really appreciate feedback, especially where a beginner would get stuck.

### r/learnpython

**Title:** I built a free, no-sign-up course that goes from first Python line to your own Flask/Django site, and I'd like feedback

**Body:**

> I'm the author. It's aimed at people who have never programmed:
>
> - 13 short Python lessons where the code runs in the browser (nothing to install)
> - 78 exercises with automatic checking, hints and plain-language error explanations
> - how a website works: requests, routes, templates, databases, sign-in, REST APIs, testing, Git
> - a first project (to-do list) in Flask or Django step by step, then publishing it on PythonAnywhere
>
> Free, no account, no ads. https://pywebguide.github.io/en/
>
> What would you change for a total beginner? Anything confusing or missing?

### r/SideProject (позже, если первые два зашли)

**Title:** PyWeb Guide: a static GitHub Pages site that runs Python, Flask and SQLite in the browser to teach web development

Текст — короткая версия поста для r/flask с упором на техническое устройство: Pyodide, Web Worker,
`test_client`, CI, который прогоняет все примеры.

---

## 4. Hacker News: Show HN (EN)

Show HN — для того, что можно попробовать сразу без регистрации, это ваш случай. Публикуйте во вторник–четверг,
около 15:00–17:00 по Астане (утро в США). Заголовок без восклицаний и слов вроде «best».

**Title (≤ 80 символов):** Show HN: PyWeb Guide – learn Python web dev with Flask running in the browser

**URL:** https://pywebguide.github.io/en/

**Первый комментарий от вас сразу после публикации:**

> I'm a student in Kazakhstan and built this free course for people who have never programmed: from print()
> to a to-do list in Flask or Django, then deploying it.
>
> It's a static site on GitHub Pages, no backend. Python is Pyodide in a Web Worker, loaded on the first Run.
> Infinite loops are handled by terminating the worker after 10 seconds, since GitHub Pages can't send the
> COOP/COEP headers needed for SharedArrayBuffer interrupts. For the Flask project, a small iframe "browser"
> intercepts links and forms and passes them to app.test_client() inside the worker, so you can click through
> the app before installing Python.
>
> CI runs every code example in all three language versions (English, Russian, Kazakh) and compares the
> terminal output shown on the pages with real runs of the Django and FastAPI steps.
>
> No accounts, no ads, cookie-free analytics. Feedback very welcome.

---

## 5. Dev.to (EN)

Перевод статьи с Хабра (раздел 2) на английский, сокращённый до двух частей: «Flask without a server» и
«Every example is tested in CI». Теги: `python, flask, webassembly, beginners`. В конце — ссылка на сайт и
репозиторий. Если статья на Хабре вышла раньше, в настройках поста на Dev.to можно указать её адрес в поле
Canonical URL, чтобы поисковики не считали тексты дублями.

---

## 6. Telegram (РУС)

Каналы для начинающих, подборки бесплатных IT-ресурсов, студенческие чаты. Админам пишите лично и коротко,
а пост публикуйте только там, где это разрешено правилами.

**Сообщение админу:**

> Здравствуйте! Я студент СКУ и сделал бесплатный учебник по Python для новичков: Python и даже Flask
> работают прямо в браузере, без установки и регистрации. Есть 13 уроков, 78 задач с автопроверкой
> и первый сайт на Flask или Django по шагам. Если подходит вашим читателям — буду рад упоминанию,
> текст поста ниже. Рекламы и платных разделов на сайте нет.

**Пост:**

> 🐍 PyWeb Guide — бесплатный учебник: от первой строки на Python до своего сайта
>
> • Python работает прямо в браузере — ничего не нужно устанавливать
> • 13 уроков с нуля и 78 задач с автопроверкой и подсказками
> • Как устроен сайт: запросы, шаблоны, базы данных, вход, API
> • Первый проект — список задач на Flask или Django по шагам, с публикацией в интернете
> • Без регистрации и рекламы, есть версии на казахском и английском
>
> https://pywebguide.github.io/

---

## 7. Казахстан: чаты вузов и преподаватели (ҚАЗ)

Казахская ниша почти пустая — это главное преимущество. Покажите текст носителю языка перед публикацией.

**Пост для студенческих чатов:**

> 🐍 PyWeb Guide — Python мен веб-әзірлеуді нөлден үйренуге арналған тегін оқулық
>
> • Python тікелей браузерде жұмыс істейді — ештеңе орнатудың қажеті жоқ
> • Нөлден 13 сабақ және автоматты тексерілетін 78 тапсырма
> • Сайт қалай жұмыс істейді: сұраулар, шаблондар, дерекқор, API
> • Алғашқы жоба — Flask немесе Django-дағы тапсырмалар тізімі, қадам-қадаммен
> • Тіркелусіз, жарнамасыз, қазақ тілінде
>
> https://pywebguide.github.io/kk/

**Письмо преподавателю информатики (можно на русском или казахском):**

> Здравствуйте! Я студент СКУ, сделал бесплатный учебный сайт по Python и веб-разработке на казахском,
> русском и английском. Задачи проверяются автоматически прямо в браузере, ничего устанавливать не нужно,
> регистрация не нужна — удобно как дополнительная практика на занятиях или для домашней работы.
> Буду благодарен за замечания: что добавить или изменить, чтобы сайт подошёл для ваших занятий.
> https://pywebguide.github.io/kk/

---

## 8. GitHub: подборки (EN)

Пулреквесты в чужие репозитории делаются с вашего аккаунта. Перед каждым прочитайте CONTRIBUTING.md
подборки: формат строки, порядок по алфавиту, иногда нужен минимум звёзд или лицензия.

- **EbookFoundation/free-programming-books** — разделы интерактивных курсов (`more/free-programming-interactive-tutorials-*.md`)
  на английском и русском; проверьте, есть ли раздел на казахском.
  Строка: `* [PyWeb Guide](https://pywebguide.github.io/en/) - Python, Flask and Django for beginners, runs in the browser`
  (для русского раздела — ссылка `https://pywebguide.github.io/` и описание по-русски).
- **awesome-flask** (их несколько, выберите живой — с недавними коммитами), раздел Tutorials:
  `* [PyWeb Guide](https://pywebguide.github.io/en/project.html) - Step-by-step to-do app with Flask you can try in the browser (Pyodide).`
- Подборки по Pyodide и WebAssembly-проектам, если найдёте живые: раздел «Projects using Pyodide».

Описание PR: «Adds PyWeb Guide, a free interactive course (EN/RU/KK) for beginners; no sign-up; I'm the author.»
