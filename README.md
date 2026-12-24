# PyWeb Guide

[![Site](https://img.shields.io/badge/site-pywebguide.github.io-ffd249)](https://pywebguide.github.io/en/)
[![Checks](https://github.com/pywebguide/pywebguide.github.io/actions/workflows/checks.yml/badge.svg)](https://github.com/pywebguide/pywebguide.github.io/actions/workflows/checks.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Languages](https://img.shields.io/badge/languages-EN%20%C2%B7%20RU%20%C2%B7%20KK-lightgrey)](https://pywebguide.github.io/)

**A free, interactive course that takes complete beginners from their first line of Python to their own website with Flask or Django. Python runs right in the browser. There is nothing to install and no sign-up.**

**[pywebguide.github.io](https://pywebguide.github.io/en/)** · in English, Russian and Kazakh: [ENG](https://pywebguide.github.io/en/) · [РУС](https://pywebguide.github.io/) · [ҚАЗ](https://pywebguide.github.io/kk/)

![PyWeb Guide home page: “First site with Python” and a small Python program you can run on the page](.github/readme/home.webp)

## What is inside

- **Python from scratch:** 18 short lessons. Every example has a Run button, and the code runs on the page.
- **HTML, CSS and a JavaScript minimum:** tags and forms, then the DOM, events and `fetch` explained through Python, with a to-do list that runs on the page.
- **246 exercises with automatic checking:** hints, a solution and an explanation when the code fails, in plain words.
- **Python for school, in Kazakh and Russian:** a 40-lesson course for school students and for the Python part of Kazakhstan's national university entrance test (UNT). It has 164 exercises in the school course, three timed trial tests, a game or a bot as the final project, and its own certificate.
- **How a website works:** requests and responses, routes, templates and forms, databases and SQL, sign-in and sessions, REST APIs, debugging, testing, Git.
- **Django or Flask:** a mini quiz suggests which one to start with. FastAPI is covered too.
- **First project, a to-do list** with Flask or Django, step by step. Every step shows the terminal output and has its code as a `.zip`. The Flask version can be tried right on the page: the app runs in the browser, and every click goes through Flask's test client.
- **More projects:** a blog API with Flask and SQLite, relations and class-based views in Django, a first API with FastAPI, a Telegram bot with aiogram, a `requests` client for external APIs, a web scraper with Beautiful Soup, and publishing on PythonAnywhere.
- **Sandbox, glossary and cheat sheet:** a Python editor with ready-made samples (including Flask and SQLite), and terms explained in plain words.
- **Final test:** a learning certificate for 16 or more correct answers. Progress stays in your browser and can be saved to a file.

![An exercise from the “Python from scratch” lesson: the task, a code editor, Check, hints and a solution](.github/readme/exercise.webp)

## How it works

The site is plain HTML, CSS and JavaScript on GitHub Pages, with no backend and no build step.

- **Python in the browser.** [Pyodide](https://pyodide.org/) (CPython compiled to WebAssembly) runs in a Web Worker. It downloads only when you first press Run, so pages open fast. Flask, Jinja and SQLite examples run the same way.
- **The examples are tested.** CI runs every runnable code block on all three language versions, executes the steps of the projects in real Flask, Django, FastAPI and aiogram projects, compares the output shown on the page with the real output, and checks every exercise against its reference solution (see [`tools/`](tools) and [`.github/workflows/checks.yml`](.github/workflows/checks.yml)).
- **Three languages from one source.** The Russian pages are the source. `tools/translate.py` builds `kk/` and `en/` from translation memories in [`tools/i18n/`](tools/i18n), including translated code samples and screenshots.
- **Privacy.** There are no accounts, no ads and no cookies. Visits are counted with cookie-free [GoatCounter](https://www.goatcounter.com/). Progress is kept in your browser.

## Run it locally

```sh
python -m http.server 8000
# open http://localhost:8000/
```

To run the same checks as CI:

```sh
pip install -r tools/requirements.txt
python tools/check_site.py
python tools/check_examples.py
python tools/translate.py check
```

## License

The site's code, texts and examples are released under the [MIT License](LICENSE). Third-party materials keep their own licenses. The fonts in [`assets/fonts/`](assets/fonts) come with their license files. The illustrations in [`assets/img/`](assets/img) come from Wikimedia Commons, with sources and licenses in [`credits.json`](assets/img/credits.json) and under each picture on the site.

## Feedback

Found a mistake or have an idea? [Open an issue](https://github.com/pywebguide/pywebguide.github.io/issues). The contact form on the site creates one too.

The course was made by a student of North Kazakhstan University.

---

**РУС.** Бесплатный интерактивный курс: от первой строки на Python до своего сайта на Flask или Django. Python работает прямо в браузере, ничего не нужно устанавливать, регистрация не нужна. Есть 18 уроков, 246 задач с автопроверкой и первый проект по шагам. → [pywebguide.github.io](https://pywebguide.github.io/)

**ҚАЗ.** Тегін интерактивті курс: Python-дағы алғашқы жолдан Flask немесе Django-дағы өз сайтыңызға дейін. Python тікелей браузерде жұмыс істейді, ештеңе орнатудың және тіркелудің қажеті жоқ. 18 сабақ, автоматты тексерілетін 246 тапсырма және қадамдық алғашқы жоба бар. → [pywebguide.github.io/kk](https://pywebguide.github.io/kk/)
