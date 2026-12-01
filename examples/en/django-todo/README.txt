To-do list with Django — full code of the PyWeb Guide first project (steps 1–10)
https://pywebguide.github.io/en/project.html#django

Tested with: Python 3.13, Django 6.1.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

macOS and Linux: the same, but use python3 instead of python to create the environment
and source .venv/bin/activate to turn it on.

Open http://127.0.0.1:8000/ (the list) and http://127.0.0.1:8000/admin/ (the admin).
Tests: python manage.py test

Important: the SECRET_KEY in mysite/settings.py was created by django-admin and is only
fit for learning on your own computer. Before publishing, replace it and turn DEBUG off
(see the "Deployment" section: https://pywebguide.github.io/en/deploy.html).
