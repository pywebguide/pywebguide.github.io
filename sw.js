/* Service worker PyWeb Guide: офлайн и быстрые повторные визиты.
   VERSION и PRECACHE вписывает tools/build_sw.py по содержимому файлов сайта: любая правка
   меняет версию, новый worker ставится, а кэш прошлой версии удаляется. Руками не править. */
const VERSION = "pyweb-e7ae356703";
const PRECACHE = ["/", "/kk/", "/en/", "/about.html", "/api.html", "/assets/demo/books-2.html", "/assets/demo/books.html", "/assets/demo/en/books-2.html", "/assets/demo/en/books.html", "/assets/demo/kk/books-2.html", "/assets/demo/kk/books.html", "/async.html", "/auth.html", "/cheatsheet.html", "/contacts.html", "/course.html", "/csv.html", "/databases.html", "/dates.html", "/debugging.html", "/deploy.html", "/django-next.html", "/en/about.html", "/en/api.html", "/en/async.html", "/en/auth.html", "/en/cheatsheet.html", "/en/contacts.html", "/en/course.html", "/en/csv.html", "/en/databases.html", "/en/dates.html", "/en/debugging.html", "/en/deploy.html", "/en/django-next.html", "/en/exam.html", "/en/exceptions.html", "/en/fastapi.html", "/en/files.html", "/en/frameworks.html", "/en/functions.html", "/en/generators.html", "/en/git.html", "/en/glossary.html", "/en/html-css.html", "/en/idioms.html", "/en/index.html", "/en/javascript.html", "/en/json.html", "/en/modules.html", "/en/oop.html", "/en/parser.html", "/en/playground.html", "/en/practice.html", "/en/privacy.html", "/en/progress.html", "/en/project.html", "/en/project2.html", "/en/regex.html", "/en/requests.html", "/en/setup.html", "/en/start-2.html", "/en/start-3.html", "/en/start-4.html", "/en/start-5.html", "/en/start.html", "/en/strings.html", "/en/telegram-bot.html", "/en/templates.html", "/en/terms.html", "/en/testing.html", "/en/types.html", "/en/venv.html", "/exam.html", "/exceptions.html", "/fastapi.html", "/files.html", "/frameworks.html", "/functions.html", "/generators.html", "/git.html", "/glossary.html", "/html-css.html", "/idioms.html", "/index.html", "/javascript.html", "/json.html", "/kk/about.html", "/kk/api.html", "/kk/async.html", "/kk/auth.html", "/kk/cheatsheet.html", "/kk/contacts.html", "/kk/course.html", "/kk/csv.html", "/kk/databases.html", "/kk/dates.html", "/kk/debugging.html", "/kk/deploy.html", "/kk/django-next.html", "/kk/exam.html", "/kk/exceptions.html", "/kk/fastapi.html", "/kk/files.html", "/kk/frameworks.html", "/kk/functions.html", "/kk/generators.html", "/kk/git.html", "/kk/glossary.html", "/kk/html-css.html", "/kk/idioms.html", "/kk/index.html", "/kk/javascript.html", "/kk/json.html", "/kk/modules.html", "/kk/oop.html", "/kk/parser.html", "/kk/playground.html", "/kk/practice.html", "/kk/privacy.html", "/kk/progress.html", "/kk/project.html", "/kk/project2.html", "/kk/regex.html", "/kk/requests.html", "/kk/setup.html", "/kk/start-2.html", "/kk/start-3.html", "/kk/start-4.html", "/kk/start-5.html", "/kk/start.html", "/kk/strings.html", "/kk/telegram-bot.html", "/kk/templates.html", "/kk/terms.html", "/kk/testing.html", "/kk/types.html", "/kk/venv.html", "/modules.html", "/oop.html", "/parser.html", "/playground.html", "/practice.html", "/privacy.html", "/progress.html", "/project.html", "/project2.html", "/regex.html", "/requests.html", "/setup.html", "/start-2.html", "/start-3.html", "/start-4.html", "/start-5.html", "/start.html", "/strings.html", "/telegram-bot.html", "/templates.html", "/terms.html", "/testing.html", "/types.html", "/venv.html", "/styles.css", "/script.js", "/features.js", "/assets/i18n.js", "/assets/checker.py", "/assets/icon.svg", "/assets/icon-192.png", "/manifest.webmanifest"];
const REVISIONS = {"/": "79037ee4f2", "/kk/": "9b49c41494", "/en/": "84b740e3bf", "/about.html": "7f0b5a1260", "/api.html": "3e060ad450", "/assets/demo/books-2.html": "7981d9f77b", "/assets/demo/books.html": "b88aaf1a65", "/assets/demo/en/books-2.html": "7865bd4ba6", "/assets/demo/en/books.html": "588e3d358f", "/assets/demo/kk/books-2.html": "4ed797412f", "/assets/demo/kk/books.html": "74d624322c", "/async.html": "1d26cf0fbb", "/auth.html": "c972e85d19", "/cheatsheet.html": "9d81f78296", "/contacts.html": "09507a5948", "/course.html": "5296603620", "/csv.html": "f724283206", "/databases.html": "18bfb9ab9a", "/dates.html": "fd43138613", "/debugging.html": "9dafbe7f0d", "/deploy.html": "374f8d32b1", "/django-next.html": "49c7425aec", "/en/about.html": "b788a31c03", "/en/api.html": "639c40a9d5", "/en/async.html": "c6d6fe23a2", "/en/auth.html": "3629284ab3", "/en/cheatsheet.html": "0a9cf4fc40", "/en/contacts.html": "f055f01e10", "/en/course.html": "7742210fde", "/en/csv.html": "6a1c0b70c2", "/en/databases.html": "bfc3a18728", "/en/dates.html": "2f3f8976e3", "/en/debugging.html": "a70ddac17c", "/en/deploy.html": "ef4d92cb44", "/en/django-next.html": "e1fd74b3e1", "/en/exam.html": "995e9ace75", "/en/exceptions.html": "dcee94f4db", "/en/fastapi.html": "eff1f3adae", "/en/files.html": "f096ed2790", "/en/frameworks.html": "63b3aa7cff", "/en/functions.html": "1e20e6c896", "/en/generators.html": "317c433a64", "/en/git.html": "ec65fd9f5b", "/en/glossary.html": "bb898f2783", "/en/html-css.html": "21055fb174", "/en/idioms.html": "51f1bc08b0", "/en/index.html": "84b740e3bf", "/en/javascript.html": "19b6eb92e8", "/en/json.html": "78b7000f1e", "/en/modules.html": "a9af40f6d4", "/en/oop.html": "1d419e1053", "/en/parser.html": "fd0f15ae2d", "/en/playground.html": "15d4444f54", "/en/practice.html": "13f45b8630", "/en/privacy.html": "c5033953f9", "/en/progress.html": "48466e8b58", "/en/project.html": "ca7143801c", "/en/project2.html": "222954aac8", "/en/regex.html": "a276c788be", "/en/requests.html": "d8de833884", "/en/setup.html": "f3db6d83a1", "/en/start-2.html": "d945161e3f", "/en/start-3.html": "db81df8fac", "/en/start-4.html": "6f4e72a6bc", "/en/start-5.html": "e59768ef9b", "/en/start.html": "d803d5fd52", "/en/strings.html": "15f104a6f9", "/en/telegram-bot.html": "731038947d", "/en/templates.html": "9c6154b425", "/en/terms.html": "7d842ca887", "/en/testing.html": "24f2846802", "/en/types.html": "6c174818f0", "/en/venv.html": "c418d566d5", "/exam.html": "3fdb4cd0a5", "/exceptions.html": "fa8a57e1bb", "/fastapi.html": "1577980da9", "/files.html": "3b9ba2c8d1", "/frameworks.html": "ad55e46333", "/functions.html": "c51cdf3198", "/generators.html": "5d4c47a88b", "/git.html": "2810d90f7c", "/glossary.html": "85be2b3df2", "/html-css.html": "cb11d0a46a", "/idioms.html": "f8ddd5ddda", "/index.html": "79037ee4f2", "/javascript.html": "5abee9655d", "/json.html": "f7f8d383bf", "/kk/about.html": "037f377e07", "/kk/api.html": "6f5c9a9e4c", "/kk/async.html": "e1d7c7b468", "/kk/auth.html": "968b263987", "/kk/cheatsheet.html": "081a084161", "/kk/contacts.html": "16a4a785da", "/kk/course.html": "863a6b84a7", "/kk/csv.html": "e34ef599bf", "/kk/databases.html": "c6385e0678", "/kk/dates.html": "2f6a04dfe5", "/kk/debugging.html": "5fc0fee205", "/kk/deploy.html": "bcda3f9259", "/kk/django-next.html": "18559b5a1f", "/kk/exam.html": "58fa22f1da", "/kk/exceptions.html": "cca7fa88b1", "/kk/fastapi.html": "4ce0ec252e", "/kk/files.html": "b6209fb619", "/kk/frameworks.html": "eee14d8007", "/kk/functions.html": "4156bea4db", "/kk/generators.html": "30c8bb33b8", "/kk/git.html": "79e60b6d2f", "/kk/glossary.html": "1d8eacb913", "/kk/html-css.html": "767ab6e212", "/kk/idioms.html": "c21eb357e1", "/kk/index.html": "9b49c41494", "/kk/javascript.html": "8faacb0d51", "/kk/json.html": "a4efbe5a55", "/kk/modules.html": "65d010458b", "/kk/oop.html": "b7df0711b9", "/kk/parser.html": "220d6a9058", "/kk/playground.html": "3e2500ccba", "/kk/practice.html": "2cb30c64cb", "/kk/privacy.html": "9b8f7110c3", "/kk/progress.html": "4adef887e9", "/kk/project.html": "a4862e2d1b", "/kk/project2.html": "b0495b292b", "/kk/regex.html": "f52498e14b", "/kk/requests.html": "a29e9df992", "/kk/setup.html": "a77a572d25", "/kk/start-2.html": "b98f2dbff7", "/kk/start-3.html": "61a9486cb1", "/kk/start-4.html": "e76b4abd17", "/kk/start-5.html": "9176660fa9", "/kk/start.html": "adbf1147d9", "/kk/strings.html": "ca1d28b969", "/kk/telegram-bot.html": "927f53fca9", "/kk/templates.html": "7aa31361af", "/kk/terms.html": "ad9313fa56", "/kk/testing.html": "b178a6e57e", "/kk/types.html": "804b969027", "/kk/venv.html": "21639b0b5d", "/modules.html": "2e927f94bc", "/oop.html": "7681879459", "/parser.html": "b8c4dc7267", "/playground.html": "22dd2f6eda", "/practice.html": "561aaf7cb6", "/privacy.html": "5f4ff268ba", "/progress.html": "7ad04ff214", "/project.html": "0704ac6bea", "/project2.html": "430788c4f6", "/regex.html": "c65d0d825e", "/requests.html": "8d81ad5ee0", "/setup.html": "89165eac0e", "/start-2.html": "d9866594fa", "/start-3.html": "5a0b28fc7b", "/start-4.html": "93ee3bd33e", "/start-5.html": "e94272a4a7", "/start.html": "57e179b3ac", "/strings.html": "14a15c97ba", "/telegram-bot.html": "1e56cbda44", "/templates.html": "d0081b7dbb", "/terms.html": "b40b4cd3dc", "/testing.html": "e81605765f", "/types.html": "6746b31b55", "/venv.html": "8d7bbd6333", "/styles.css": "a72045ed19", "/script.js": "c7c2e948e3", "/features.js": "c1500a276c", "/assets/i18n.js": "069fd1ad56", "/assets/checker.py": "6e2c57d614", "/assets/icon.svg": "0073e0c0d7", "/assets/icon-192.png": "8b5a25f526", "/manifest.webmanifest": "e6e50635a4"};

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

// Под этим адресом в кэше лежат хеши файлов той версии, что сохранена в кэше. На сайте такого файла нет
const REVISIONS_KEY = "/sw-revisions.json";

function previousCache() {
  return caches.keys().then(function (keys) {
    const old = keys.filter(function (key) { return key.indexOf("site-") === 0 && key !== SITE_CACHE; });
    return old.length ? caches.open(old[old.length - 1]) : null;
  });
}

self.addEventListener("install", function (event) {
  const list = lowData() ? PRECACHE.filter(function (url) { return !/(\.html|\/)$/.test(url); }) : PRECACHE;
  event.waitUntil(
    Promise.all([caches.open(SITE_CACHE), previousCache()]).then(function (both) {
      const cache = both[0];
      const old = both[1];
      const oldRevisions = old ? old.match(REVISIONS_KEY).then(function (hit) { return hit ? hit.json() : {}; }) : Promise.resolve({});
      return oldRevisions.then(function (revisions) {
        // Файл не изменился с прошлой версии — переносим копию из старого кэша, иначе качаем заново
        const download = [];
        return Promise.all(list.map(function (url) {
          if (!old || !revisions[url] || revisions[url] !== REVISIONS[url]) { download.push(url); return null; }
          return old.match(url).then(function (hit) {
            if (hit) return cache.put(url, hit);
            download.push(url);
            return null;
          });
        })).then(function () {
          // cache: "reload" — мимо HTTP-кэша браузера: GitHub Pages разрешает хранить файлы 10 минут,
          // и без этого сразу после обновления сайта в кэш попала бы старая копия
          return cache.addAll(download.map(function (url) { return new Request(url, { cache: "reload" }); }));
        });
      }).then(function () {
        const saved = {};
        list.forEach(function (url) { saved[url] = REVISIONS[url]; });
        return cache.put(REVISIONS_KEY, new Response(JSON.stringify(saved), { headers: { "Content-Type": "application/json" } }));
      });
    }).then(function () { return self.skipWaiting(); })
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
