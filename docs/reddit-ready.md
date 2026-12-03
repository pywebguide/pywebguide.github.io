# Reddit: готовые посты

Как публиковать: на сайте сабреддита нажмите **Create Post** → вкладка **Text**. Заголовок — в поле Title, текст — в поле Body. Перед постом прочитайте правила сабреддита справа (Rules).

Порядок: сначала r/flask, через 3–4 дня r/learnpython. Время: 19:00–22:00 по Астане (утро в США), лучше вторник–четверг.

Если аккаунт новый: 3–5 дней просто отвечайте на вопросы новичков в r/learnpython, иначе фильтр может скрыть пост.


---

## r/flask

**Title** (скопировать в поле заголовка):

```
I made a free interactive Flask tutorial where the to-do app runs right on the page (Pyodide + test_client)
```

**Body** (скопировать в поле текста):

```
Hi! I'm a student and I built a free course for complete beginners: from the first line of Python to a to-do list in Flask (or Django), step by step.

The part this sub might like: you can try the Flask app before installing anything. Pyodide runs in a Web Worker, Flask is installed with micropip on the first click, and a tiny in-page browser (an iframe) sends every link click and form submit to `app.test_client()`. Redirects after POST are followed like a real browser, and in the SQLite step the database lives in the browser's memory. It's not a real server, just Flask handling requests directly, but for learning the request → route → template → redirect loop it works.

Every step shows the terminal output and has the code as a .zip, and CI runs all the examples.

No sign-up, no ads, free. It's in English, Russian and Kazakh.

https://pywebguide.github.io/en/project.html

I'd really appreciate feedback, especially where a beginner would get stuck.
```


---

## r/learnpython

**Title** (скопировать в поле заголовка):

```
I built a free, no-sign-up course that goes from first Python line to your own Flask/Django site, and I'd like feedback
```

**Body** (скопировать в поле текста):

```
I'm the author. It's aimed at people who have never programmed:

- 13 short Python lessons where the code runs in the browser (nothing to install)
- 78 exercises with automatic checking, hints and plain-language error explanations
- how a website works: requests, routes, templates, databases, sign-in, REST APIs, testing, Git
- a first project (to-do list) in Flask or Django step by step, then publishing it on PythonAnywhere

Free, no account, no ads. https://pywebguide.github.io/en/

What would you change for a total beginner? Anything confusing or missing?
```
