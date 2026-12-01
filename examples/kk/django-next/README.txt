Санаттары бар Django-дағы тапсырмалар тізімі — PyWeb Guide «Django: келесі қадам» бөлімінің коды (1–9 қадамдар)
https://pywebguide.github.io/kk/django-next.html

Алғашқы жобаның жалғасы (examples/kk/django-todo): Category моделі және ForeignKey,
select_related, ListView және CreateView класс көріністері, тесттер.
Тексерілген: Python 3.13, Django 6.1.

Windows (PowerShell):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

macOS және Linux: дәл солай, бірақ ортаны жасағанда python орнына python3 жазыңыз,
ал оны қосу үшін source .venv/bin/activate пайдаланыңыз.

http://127.0.0.1:8000/ (тізім) және http://127.0.0.1:8000/admin/ (әкімші панелі,
санаттар да сол жерде қосылады) мекенжайларын ашыңыз.
Тексеру: python manage.py test

Маңызды: mysite/settings.py ішіндегі SECRET_KEY кілтін django-admin командасы жасаған, ол тек
өз компьютеріңізде оқуға жарайды. Жарияламас бұрын оны ауыстырып, DEBUG режимін өшіріңіз
(«Жариялау» бөлімін қараңыз: https://pywebguide.github.io/kk/deploy.html).
