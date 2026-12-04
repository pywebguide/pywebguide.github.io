/* Service worker PyWeb Guide: офлайн и быстрые повторные визиты.
   VERSION и PRECACHE вписывает tools/build_sw.py по содержимому файлов сайта: любая правка
   меняет версию, новый worker ставится, а кэш прошлой версии удаляется. Руками не править. */
const VERSION = "pyweb-8e67f98bc7";
const PRECACHE = ["/", "/kk/", "/en/", "/about.html", "/api.html", "/assets/demo/books-2.html", "/assets/demo/books.html", "/assets/demo/en/books-2.html", "/assets/demo/en/books.html", "/assets/demo/kk/books-2.html", "/assets/demo/kk/books.html", "/async.html", "/auth.html", "/cheatsheet.html", "/contacts.html", "/course.html", "/csv.html", "/databases.html", "/dates.html", "/debugging.html", "/deploy.html", "/django-next.html", "/en/about.html", "/en/api.html", "/en/async.html", "/en/auth.html", "/en/cheatsheet.html", "/en/contacts.html", "/en/course.html", "/en/csv.html", "/en/databases.html", "/en/dates.html", "/en/debugging.html", "/en/deploy.html", "/en/django-next.html", "/en/exam.html", "/en/exceptions.html", "/en/fastapi.html", "/en/files.html", "/en/frameworks.html", "/en/functions.html", "/en/generators.html", "/en/git.html", "/en/glossary.html", "/en/html-css.html", "/en/idioms.html", "/en/index.html", "/en/javascript.html", "/en/json.html", "/en/modules.html", "/en/oop.html", "/en/parser.html", "/en/playground.html", "/en/practice.html", "/en/privacy.html", "/en/progress.html", "/en/project.html", "/en/project2.html", "/en/regex.html", "/en/requests.html", "/en/setup.html", "/en/start-2.html", "/en/start-3.html", "/en/start-4.html", "/en/start-5.html", "/en/start.html", "/en/telegram-bot.html", "/en/templates.html", "/en/terms.html", "/en/testing.html", "/en/types.html", "/exam.html", "/exceptions.html", "/fastapi.html", "/files.html", "/frameworks.html", "/functions.html", "/generators.html", "/git.html", "/glossary.html", "/html-css.html", "/idioms.html", "/index.html", "/javascript.html", "/json.html", "/kk/about.html", "/kk/api.html", "/kk/async.html", "/kk/auth.html", "/kk/cheatsheet.html", "/kk/contacts.html", "/kk/course.html", "/kk/csv.html", "/kk/databases.html", "/kk/dates.html", "/kk/debugging.html", "/kk/deploy.html", "/kk/django-next.html", "/kk/exam.html", "/kk/exceptions.html", "/kk/fastapi.html", "/kk/files.html", "/kk/frameworks.html", "/kk/functions.html", "/kk/generators.html", "/kk/git.html", "/kk/glossary.html", "/kk/html-css.html", "/kk/idioms.html", "/kk/index.html", "/kk/javascript.html", "/kk/json.html", "/kk/modules.html", "/kk/oop.html", "/kk/parser.html", "/kk/playground.html", "/kk/practice.html", "/kk/privacy.html", "/kk/progress.html", "/kk/project.html", "/kk/project2.html", "/kk/regex.html", "/kk/requests.html", "/kk/setup.html", "/kk/start-2.html", "/kk/start-3.html", "/kk/start-4.html", "/kk/start-5.html", "/kk/start.html", "/kk/telegram-bot.html", "/kk/templates.html", "/kk/terms.html", "/kk/testing.html", "/kk/types.html", "/modules.html", "/oop.html", "/parser.html", "/playground.html", "/practice.html", "/privacy.html", "/progress.html", "/project.html", "/project2.html", "/regex.html", "/requests.html", "/setup.html", "/start-2.html", "/start-3.html", "/start-4.html", "/start-5.html", "/start.html", "/telegram-bot.html", "/templates.html", "/terms.html", "/testing.html", "/types.html", "/styles.css", "/script.js", "/features.js", "/assets/i18n.js", "/assets/checker.py", "/assets/icon.svg", "/assets/icon-192.png", "/manifest.webmanifest"];

const SITE_CACHE = "site-" + VERSION;
// Pyodide и пакеты с PyPI лежат по адресам с номером версии и не меняются: им отдельный кэш без версии сайта
const RUNTIME_CACHE = "python-runtime-v1";
const PYTHON_HOSTS = ["cdn.jsdelivr.net", "files.pythonhosted.org", "pypi.org"];

// Экономия трафика или медленная сеть (2G): весь курс заранее не качаем (это около 1,7 МБ),
// только стили, скрипты и иконки. Страницы попадут в кэш, когда ученик их откроет
function lowData() {
  const connection = self.navigator && self.navigator.connection;
  return Boolean(connection && (connection.saveData || /2g/.test(connection.effectiveType || "")));
}

self.addEventListener("install", function (event) {
  const list = lowData() ? PRECACHE.filter(function (url) { return !/(\.html|\/)$/.test(url); }) : PRECACHE;
  event.waitUntil(
    caches.open(SITE_CACHE)
      .then(function (cache) { return cache.addAll(list); })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (key) {
        return key.indexOf("site-") === 0 && key !== SITE_CACHE;
      }).map(function (key) { return caches.delete(key); }));
    }).then(function () { return self.clients.claim(); })
  );
});

function offlinePage() {
  return new Response(
    '<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">' +
    "<title>Нет сети — PyWeb Guide</title><body style=\"font:18px/1.6 sans-serif;max-width:40em;margin:10vh auto;padding:0 16px\">" +
    "<h1>Нет подключения к интернету</h1><p>Эту страницу вы ещё не открывали, поэтому её нет в памяти браузера. " +
    "Уже открытые страницы и уроки работают без сети.</p><p><a href=\"/\">На главную</a></p></body></html>",
    { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } }
  );
}

self.addEventListener("fetch", function (event) {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);

  // Python в браузере: сначала кэш, потом сеть (около 15 МБ загружаются один раз)
  if (PYTHON_HOSTS.indexOf(url.hostname) !== -1) {
    // Список версий пакета на PyPI может обновиться: сеть, а без неё — сохранённая копия
    const fresh = url.hostname === "pypi.org";
    // importScripts в потоке Python просит pyodide.js без CORS: такой ответ «непрозрачный», его нельзя
    // ни проверить, ни сохранить, и без сети Python не запускался бы. Просим тот же адрес с CORS
    const wanted = request.mode === "no-cors" ? new Request(request.url, { mode: "cors", credentials: "omit" }) : request;
    event.respondWith(caches.open(RUNTIME_CACHE).then(function (cache) {
      const network = fetch(wanted).then(function (response) {
        if (response.ok) cache.put(request, response.clone());
        return response;
      });
      if (fresh) return network.catch(function () { return cache.match(request); });
      return cache.match(request).then(function (hit) { return hit || network; });
    }));
    return;
  }

  if (url.origin !== self.location.origin) return;

  // Страницы, скрипты, стили и данные: сначала сеть, чтобы новая страница не получила старый скрипт;
  // без сети — копия из кэша
  if (request.mode === "navigate" || ["script", "style", "manifest", "worker"].indexOf(request.destination) !== -1 || /\.(js|css|py|json|webmanifest)$/.test(url.pathname)) {
    if (request.mode !== "navigate") {
      event.respondWith(fetch(request).then(function (response) {
        const copy = response.clone();
        if (response.ok) caches.open(SITE_CACHE).then(function (cache) { cache.put(request, copy); });
        return response;
      }).catch(function () {
        return caches.match(request, { ignoreSearch: true });
      }));
      return;
    }
    // Страница: сеть, но если она молчит дольше 3 секунд, а копия страницы уже есть — показываем копию.
    // Свежий ответ всё равно сохранится в кэш и откроется в следующий раз
    const network = fetch(request).then(function (response) {
      const copy = response.clone();
      if (response.ok) caches.open(SITE_CACHE).then(function (cache) { cache.put(request, copy); });
      return response;
    });
    const cached = function () { return caches.match(request, { ignoreSearch: true }); };
    const slow = new Promise(function (resolve) {
      setTimeout(function () { cached().then(function (hit) { if (hit) resolve(hit); }); }, 3000);
    });
    event.respondWith(Promise.race([
      network.catch(function () { return cached().then(function (hit) { return hit || offlinePage(); }); }),
      slow
    ]));
    return;
  }

  // Шрифты и картинки: из кэша сразу, в фоне обновляем копию
  event.respondWith(caches.open(SITE_CACHE).then(function (cache) {
    return cache.match(request).then(function (hit) {
      const network = fetch(request).then(function (response) {
        if (response.ok) cache.put(request, response.clone());
        return response;
      }).catch(function () { return hit; });
      return hit || network;
    });
  }));
});
