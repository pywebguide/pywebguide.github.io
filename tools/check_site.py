"""Проверка сайта без сети: ссылки, якоря, заголовки, описания, карта сайта. Код выхода 1 при ошибках."""
import posixpath
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from layout import is_service  # noqa: E402  файлы подтверждения Google и Яндекса — не страницы


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.duplicates = []
        self.links = []
        self.h1 = 0
        self.has_description = False
        self.title = ""
        self.in_title = False
        self.h2_count = 0
        self.in_main = False
        self.lang = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            if attrs["id"] in self.ids:
                self.duplicates.append(attrs["id"])
            self.ids.add(attrs["id"])
        if tag == "html":
            self.lang = attrs.get("lang", "")
        if tag == "main":
            self.in_main = True
        if tag == "h1":
            self.h1 += 1
        if tag == "h2" and self.in_main:
            self.h2_count += 1
            self.ids.add(f"sec-{self.h2_count}")
        if tag == "title":
            self.in_title = True
        if tag == "meta" and attrs.get("name") == "description" and attrs.get("content"):
            self.has_description = True
        for name in ("href", "src"):
            value = attrs.get(name)
            if not value:
                continue
            # У <link> проверяем только файлы сайта: стили и иконки (не canonical, alternate, preload)
            if tag == "link" and not (name == "href" and attrs.get("rel") in ("stylesheet", "icon", "apple-touch-icon")):
                continue
            self.links.append(value)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "main":
            self.in_main = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def resolve(name, path):
    """Путь ссылки относительно корня сайта. Переводы лежат в kk/ и en/, у 404.html база — корень
    (у en/404.html и kk/404.html — их папка, как у остальных переводов)."""
    if path.startswith("/"):
        path = path.lstrip("/")
        # Адрес папки (/en/) — это её index.html
        return path + "index.html" if path == "" or path.endswith("/") else path
    folder = "" if name == "404.html" else posixpath.dirname(name)
    target = posixpath.normpath(posixpath.join(folder, path))
    return "index.html" if target == "." else target


# Числа словами рядом со словом «задача» там, где говорится обо всей практике: число задач пишется цифрами
# в метке <data data-tasks-total>. «Девять задач» у раздела практики (ссылка practice.html#раздел) — не общее число.
# Единица не в списке: «одна задача», «бір тапсырма», «one exercise» — обычная речь, а не счёт задач практики
NUMBER_WORDS = (r"дв[ае]|двух|три|трёх|трех|четыр\w*|пят\w*|шест\w*|сем\w*|восем\w*|девят\w*|десят\w*|"
                r"\w+надцат\w*|двадцат\w*|тридцат\w*|сорок\w*|сто|двест\w*|"
                r"екі|үш|төрт|бес|алты|жеті|сегіз|тоғыз|он|жиырма|отыз|қырық|елу|жүз|"
                r"two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|hundred")
TASK_WORDS = r"задач\w*|задани\w*|упражнени\w*|есеп\w*|тапсырма\w*|exercises?|tasks?|problems?"
WORD_COUNT = re.compile(rf"(?<![\w-])(?:{NUMBER_WORDS})(?:[\s-]+(?:{NUMBER_WORDS}))*(?:\s+[\w-]+){{0,2}}?\s+(?:{TASK_WORDS})\b", re.I)
PRACTICE_CARD = re.compile(r'<(li|article|p)\b[^>]*>((?:(?!<\1\b).)*?href="practice\.html"(?:(?!<\1\b).)*?)</\1>', re.S)


def visible(source):
    """Текст страницы без кода, скриптов, меню и подвала: там, где число задач читает человек."""
    source = re.sub(r"<(pre|script|style|textarea|template|code)\b.*?</\1>|<nav id=\"site-nav\".*?</nav>|<footer\b.*?</footer>", " ", source, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", source))


def task_counts(sources):
    """Число задач, написанное руками: словами, устаревшей цифрой или без метки, которую заполняет tools/layout.py.
    Настоящее число — задачи (data-task) на practice.html того же языка и задания в русских уроках."""
    errors = []
    lesson = sum(len(re.findall(r'data-task="(?:lesson-|project-|html-|css-|py-)', text))
                 for name, text in sources.items() if "/" not in name and name != "practice.html")
    for name, text in sources.items():
        folder = name.rsplit("/", 1)[0] + "/" if "/" in name else ""
        practice = sources.get(folder + "practice.html", sources["practice.html"])
        total = len(re.findall(r'\bdata-task="', practice))
        for value in re.findall(r'<data data-tasks-total value="(\d+)">', text):
            if int(value) != total:
                errors.append(f"{name}: в метке data-tasks-total {value} задач, а на practice.html {total} — запустите python tools/layout.py")
        for value in re.findall(r'\bdata-tasks="(\d+)"', text):
            if int(value) != total:
                errors.append(f"{name}: data-tasks=\"{value}\", а на practice.html {total} задач — запустите python tools/layout.py")
        for value in re.findall(r'\bdata-lesson-tasks="(\d+)"', text):
            if int(value) != lesson:
                errors.append(f"{name}: data-lesson-tasks=\"{value}\", а в уроках {lesson} заданий — запустите python tools/layout.py")
        # Карточка практики с описанием (плитка на главной, раздел во «Всём курсе») называет число только меткой
        for card in PRACTICE_CARD.finditer(re.sub(r'<nav id="site-nav".*?</nav>|<footer\b.*?</footer>', "", text, flags=re.S)):
            words = visible(card.group(2)).strip()
            for m in WORD_COUNT.finditer(words):
                errors.append(f"{name}: число задач словами «{m.group(0).strip()}» — пишите <data data-tasks-total value=\"{total}\">{total}</data>")
            if card.group(1) != "p" and len(words) > 30 and "data-tasks-total" not in card.group(2):
                errors.append(f"{name}: карточка практики «{words[:60]}» без числа задач в метке <data data-tasks-total>")
    # README.md: все задачи с автопроверкой — практика и задания в уроках
    total = len(re.findall(r'\bdata-task="', sources["practice.html"])) + lesson
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    found = re.findall(r"(\d+)(?= exercises with automatic checking| задач[а-я]* с автопроверкой| тапсырма және қадамдық)", readme)
    for value in found:
        if int(value) != total:
            errors.append(f"README.md: {value} задач с автопроверкой, а на сайте {total} (практика и уроки) — запустите python tools/layout.py")
    # На трёх языках число стоит цифрами: если его переписали словами, tools/layout.py его не найдёт
    if len(found) != 3:
        errors.append(f"README.md: число задач с автопроверкой цифрами найдено {len(found)} раз, нужно 3 (en, ru, kk)")
    return errors


def main():
    sources = {}
    pages = {}
    for path in sorted([*ROOT.glob("*.html"), *ROOT.glob("kk/*.html"), *ROOT.glob("en/*.html")]):
        if is_service(path):
            continue
        page = Page()
        name = path.relative_to(ROOT).as_posix()
        sources[name] = path.read_text(encoding="utf-8")
        page.feed(sources[name])
        pages[name] = page

    errors = []
    for name, page in pages.items():
        # Язык страницы совпадает с папкой: kk/ — казахский, en/ — английский, корень — русский
        expected_lang = name.split("/")[0] if "/" in name else "ru"
        if page.lang != expected_lang:
            errors.append(f"{name}: <html lang=\"{page.lang}\">, а нужен {expected_lang}")
        if page.h1 != 1:
            errors.append(f"{name}: заголовков h1 — {page.h1}, нужен один")
        for duplicate in page.duplicates:
            errors.append(f"{name}: повторяется id {duplicate}")
        if not page.title.strip():
            errors.append(f"{name}: нет title")
        if not page.has_description and posixpath.basename(name) != "404.html":
            errors.append(f"{name}: нет description")
        for link in page.links:
            parts = urlsplit(link)
            if parts.scheme or link.startswith(("//", "mailto:", "tel:", "data:")):
                continue
            target = resolve(name, unquote(parts.path)) if parts.path else name
            if target.startswith("..") or not (ROOT / target).is_file():
                errors.append(f"{name}: нет файла {link}")
            elif parts.fragment and target in pages and parts.fragment not in pages[target].ids:
                errors.append(f"{name}: нет якоря {link}")

    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    # «https://…/kk/» в карте сайта — это страница kk/index.html
    listed = {(urlsplit(url).path.lstrip("/") + ("index.html" if url.endswith("/") else "")) for url in re.findall(r"<loc>(.*?)</loc>", sitemap)}
    for name in pages:
        if posixpath.basename(name) != "404.html" and name not in listed:
            errors.append(f"sitemap.xml: нет страницы {name}")

    errors += task_counts(sources)

    for error in errors:
        print("ОШИБКА", error)
    print(f"Страниц: {len(pages)}, ошибок: {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
