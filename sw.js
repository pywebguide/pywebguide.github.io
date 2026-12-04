/* Service worker PyWeb Guide: офлайн и быстрые повторные визиты.
   VERSION и PRECACHE вписывает tools/build_sw.py по содержимому файлов сайта: любая правка
   меняет версию, новый worker ставится, а кэш прошлой версии удаляется. Руками не править. */
const VERSION = "pyweb-44960f76b2";
const PRECACHE = ["/", "/kk/", "/en/", "/about.html", "/api.html", "/assets/demo/books-2.html", "/assets/demo/books.html", "/assets/demo/en/books-2.html", "/assets/demo/en/books.html", "/assets/demo/kk/books-2.html", "/assets/demo/kk/books.html", "/async.html", "/auth.html", "/cheatsheet.html", "/contacts.html", "/course.html", "/csv.html", "/databases.html", "/dates.html", "/debugging.html", "/deploy.html", "/django-next.html", "/en/about.html", "/en/api.html", "/en/async.html", "/en/auth.html", "/en/cheatsheet.html", "/en/contacts.html", "/en/course.html", "/en/csv.html", "/en/databases.html", "/en/dates.html", "/en/debugging.html", "/en/deploy.html", "/en/django-next.html", "/en/env.html", "/en/exam.html", "/en/exceptions.html", "/en/fastapi.html", "/en/files.html", "/en/frameworks.html", "/en/functions.html", "/en/generators.html", "/en/git.html", "/en/glossary.html", "/en/html-css.html", "/en/idioms.html", "/en/index.html", "/en/javascript.html", "/en/json.html", "/en/lists.html", "/en/modules.html", "/en/oop.html", "/en/parser.html", "/en/playground.html", "/en/practice.html", "/en/privacy.html", "/en/progress.html", "/en/project.html", "/en/project2.html", "/en/regex.html", "/en/requests.html", "/en/setup.html", "/en/start-2.html", "/en/start-3.html", "/en/start-4.html", "/en/start-5.html", "/en/start.html", "/en/strings.html", "/en/telegram-bot.html", "/en/templates.html", "/en/terms.html", "/en/testing.html", "/en/types.html", "/en/venv.html", "/env.html", "/exam.html", "/exceptions.html", "/fastapi.html", "/files.html", "/frameworks.html", "/functions.html", "/generators.html", "/git.html", "/glossary.html", "/html-css.html", "/idioms.html", "/index.html", "/javascript.html", "/json.html", "/kk/about.html", "/kk/api.html", "/kk/async.html", "/kk/auth.html", "/kk/cheatsheet.html", "/kk/contacts.html", "/kk/course.html", "/kk/csv.html", "/kk/databases.html", "/kk/dates.html", "/kk/debugging.html", "/kk/deploy.html", "/kk/django-next.html", "/kk/env.html", "/kk/exam.html", "/kk/exceptions.html", "/kk/fastapi.html", "/kk/files.html", "/kk/frameworks.html", "/kk/functions.html", "/kk/generators.html", "/kk/git.html", "/kk/glossary.html", "/kk/html-css.html", "/kk/idioms.html", "/kk/index.html", "/kk/javascript.html", "/kk/json.html", "/kk/lists.html", "/kk/modules.html", "/kk/oop.html", "/kk/parser.html", "/kk/playground.html", "/kk/practice.html", "/kk/privacy.html", "/kk/progress.html", "/kk/project.html", "/kk/project2.html", "/kk/regex.html", "/kk/requests.html", "/kk/setup.html", "/kk/start-2.html", "/kk/start-3.html", "/kk/start-4.html", "/kk/start-5.html", "/kk/start.html", "/kk/strings.html", "/kk/telegram-bot.html", "/kk/templates.html", "/kk/terms.html", "/kk/testing.html", "/kk/types.html", "/kk/venv.html", "/lists.html", "/modules.html", "/oop.html", "/parser.html", "/playground.html", "/practice.html", "/privacy.html", "/progress.html", "/project.html", "/project2.html", "/regex.html", "/requests.html", "/setup.html", "/start-2.html", "/start-3.html", "/start-4.html", "/start-5.html", "/start.html", "/strings.html", "/telegram-bot.html", "/templates.html", "/terms.html", "/testing.html", "/types.html", "/venv.html", "/styles.css", "/script.js", "/features.js", "/assets/i18n.js", "/assets/checker.py", "/assets/icon.svg", "/assets/icon-192.png", "/manifest.webmanifest"];
const REVISIONS = {"/": "31ab4980ba", "/kk/": "6000920978", "/en/": "aabb17c359", "/about.html": "482151ad4d", "/api.html": "4ee6e4469a", "/assets/demo/books-2.html": "7981d9f77b", "/assets/demo/books.html": "b88aaf1a65", "/assets/demo/en/books-2.html": "7865bd4ba6", "/assets/demo/en/books.html": "588e3d358f", "/assets/demo/kk/books-2.html": "4ed797412f", "/assets/demo/kk/books.html": "74d624322c", "/async.html": "0bbb47b879", "/auth.html": "7542bbfb70", "/cheatsheet.html": "43f04eee3b", "/contacts.html": "1fb7d8206e", "/course.html": "4dffafeeaf", "/csv.html": "68ea086d23", "/databases.html": "4429d1d1c8", "/dates.html": "98c11bf85d", "/debugging.html": "1055f89a17", "/deploy.html": "5b245e9343", "/django-next.html": "0c9c19b6db", "/en/about.html": "3044f6f1d2", "/en/api.html": "8a3214e7fa", "/en/async.html": "0d79d2e231", "/en/auth.html": "d9fabbd97c", "/en/cheatsheet.html": "efd137aa00", "/en/contacts.html": "409983b09f", "/en/course.html": "a832f9cff4", "/en/csv.html": "3882370355", "/en/databases.html": "439af4f102", "/en/dates.html": "58a6f8a207", "/en/debugging.html": "f1b559efa0", "/en/deploy.html": "33174bb1bc", "/en/django-next.html": "81a221dcfb", "/en/env.html": "8463ed17c1", "/en/exam.html": "221213e480", "/en/exceptions.html": "5fa3052bf1", "/en/fastapi.html": "de362f459c", "/en/files.html": "7b3b73a45f", "/en/frameworks.html": "71750f471f", "/en/functions.html": "a0047e84e8", "/en/generators.html": "beed6c774a", "/en/git.html": "610ff845f9", "/en/glossary.html": "873c50fd3f", "/en/html-css.html": "daf40d5e5f", "/en/idioms.html": "8e80ecdd98", "/en/index.html": "aabb17c359", "/en/javascript.html": "28e96fe715", "/en/json.html": "7e6bbd1f6b", "/en/lists.html": "3d9a515c4f", "/en/modules.html": "01e40b40f0", "/en/oop.html": "0621b10117", "/en/parser.html": "d761a72e2c", "/en/playground.html": "3976e21196", "/en/practice.html": "dc7bc0f328", "/en/privacy.html": "75ebaabe21", "/en/progress.html": "bf7c39ea2f", "/en/project.html": "933817e044", "/en/project2.html": "6547dddfc0", "/en/regex.html": "b20b393df3", "/en/requests.html": "7cd739b9d0", "/en/setup.html": "4f5b09543f", "/en/start-2.html": "9114c58b45", "/en/start-3.html": "13f1c05f85", "/en/start-4.html": "645b055b17", "/en/start-5.html": "5233db1480", "/en/start.html": "166964d660", "/en/strings.html": "6243435203", "/en/telegram-bot.html": "39daa16f26", "/en/templates.html": "ad9b966e23", "/en/terms.html": "f1cf2ef106", "/en/testing.html": "171222f6df", "/en/types.html": "192df8899c", "/en/venv.html": "2716e1da57", "/env.html": "49ab99603d", "/exam.html": "8935e574ec", "/exceptions.html": "57c2fc7b28", "/fastapi.html": "0c93b5f6a9", "/files.html": "5cc5c3b0ed", "/frameworks.html": "f61bb23f9f", "/functions.html": "10b9b3b848", "/generators.html": "46026c66ca", "/git.html": "226e42f4cc", "/glossary.html": "e08134cd77", "/html-css.html": "56c15d2939", "/idioms.html": "25d99a54d0", "/index.html": "31ab4980ba", "/javascript.html": "b080aa1ffb", "/json.html": "b6314102cb", "/kk/about.html": "efd085a1d2", "/kk/api.html": "cdda60beeb", "/kk/async.html": "a28c56950a", "/kk/auth.html": "4b4710b9a2", "/kk/cheatsheet.html": "d534657237", "/kk/contacts.html": "e51e7948dc", "/kk/course.html": "397b1556df", "/kk/csv.html": "90e8490026", "/kk/databases.html": "256d4955e4", "/kk/dates.html": "378c713644", "/kk/debugging.html": "798ee24d0b", "/kk/deploy.html": "cb400e6910", "/kk/django-next.html": "ef243b998f", "/kk/env.html": "918c8ce66e", "/kk/exam.html": "bf1b195fdd", "/kk/exceptions.html": "e327f2b7f4", "/kk/fastapi.html": "b86ee0b0bd", "/kk/files.html": "fd32a11a72", "/kk/frameworks.html": "7bf6d32973", "/kk/functions.html": "01a8b1eac3", "/kk/generators.html": "2ec3a919b1", "/kk/git.html": "c914d7e68f", "/kk/glossary.html": "2eba93cdae", "/kk/html-css.html": "c0e8321d83", "/kk/idioms.html": "217ff229e9", "/kk/index.html": "6000920978", "/kk/javascript.html": "01bea61a71", "/kk/json.html": "c02364d958", "/kk/lists.html": "453e96f364", "/kk/modules.html": "526bc4023d", "/kk/oop.html": "32e2abcee5", "/kk/parser.html": "bfd5e55729", "/kk/playground.html": "fc6c509b4c", "/kk/practice.html": "2f88f97bcd", "/kk/privacy.html": "1f40982cd7", "/kk/progress.html": "685b8124f8", "/kk/project.html": "7d48c23443", "/kk/project2.html": "9e0464efcf", "/kk/regex.html": "42237bd66f", "/kk/requests.html": "786c3d178d", "/kk/setup.html": "13f1867431", "/kk/start-2.html": "ffea4ba6d9", "/kk/start-3.html": "9189ed9aac", "/kk/start-4.html": "a631d82066", "/kk/start-5.html": "67d8eec601", "/kk/start.html": "04b7132dfe", "/kk/strings.html": "5c8be7ccd5", "/kk/telegram-bot.html": "0e5304e1b6", "/kk/templates.html": "2ad26f7258", "/kk/terms.html": "1365aa6fa2", "/kk/testing.html": "a4768d3b11", "/kk/types.html": "73c95fc076", "/kk/venv.html": "491574543e", "/lists.html": "4aa986b22b", "/modules.html": "fe15e6446a", "/oop.html": "df46bc3417", "/parser.html": "d11d943de4", "/playground.html": "c5d64cdb63", "/practice.html": "667f42df25", "/privacy.html": "6307e96ffb", "/progress.html": "c7b44cd8c5", "/project.html": "9ba2a07049", "/project2.html": "1a5899949d", "/regex.html": "e068e76bfe", "/requests.html": "bca25e615d", "/setup.html": "cbf36d4c6a", "/start-2.html": "6331c179f2", "/start-3.html": "cc8b551cbc", "/start-4.html": "9268bf0199", "/start-5.html": "94b7c6d628", "/start.html": "8564d9697e", "/strings.html": "9bad1e4318", "/telegram-bot.html": "645f5e5266", "/templates.html": "27153541b3", "/terms.html": "701aa3e6da", "/testing.html": "e8a17ccc42", "/types.html": "7a8baab337", "/venv.html": "546b59f699", "/styles.css": "a72045ed19", "/script.js": "8536a9ddb8", "/features.js": "c1500a276c", "/assets/i18n.js": "069fd1ad56", "/assets/checker.py": "6e2c57d614", "/assets/icon.svg": "0073e0c0d7", "/assets/icon-192.png": "8b5a25f526", "/manifest.webmanifest": "e6e50635a4"};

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
