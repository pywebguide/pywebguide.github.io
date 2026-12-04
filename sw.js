/* Service worker PyWeb Guide: офлайн и быстрые повторные визиты.
   VERSION и PRECACHE вписывает tools/build_sw.py по содержимому файлов сайта: любая правка
   меняет версию, новый worker ставится, а кэш прошлой версии удаляется. Руками не править. */
const VERSION = "pyweb-42b88a4324";
const PRECACHE = ["/", "/kk/", "/en/", "/about.html", "/api.html", "/assets/demo/books-2.html", "/assets/demo/books.html", "/assets/demo/en/books-2.html", "/assets/demo/en/books.html", "/assets/demo/kk/books-2.html", "/assets/demo/kk/books.html", "/async.html", "/auth.html", "/cheatsheet.html", "/contacts.html", "/course.html", "/csv.html", "/databases.html", "/dates.html", "/debugging.html", "/deploy.html", "/django-next.html", "/en/about.html", "/en/api.html", "/en/async.html", "/en/auth.html", "/en/cheatsheet.html", "/en/contacts.html", "/en/course.html", "/en/csv.html", "/en/databases.html", "/en/dates.html", "/en/debugging.html", "/en/deploy.html", "/en/django-next.html", "/en/exam.html", "/en/exceptions.html", "/en/fastapi.html", "/en/files.html", "/en/frameworks.html", "/en/functions.html", "/en/generators.html", "/en/git.html", "/en/glossary.html", "/en/html-css.html", "/en/idioms.html", "/en/index.html", "/en/javascript.html", "/en/json.html", "/en/lists.html", "/en/modules.html", "/en/oop.html", "/en/parser.html", "/en/playground.html", "/en/practice.html", "/en/privacy.html", "/en/progress.html", "/en/project.html", "/en/project2.html", "/en/regex.html", "/en/requests.html", "/en/setup.html", "/en/start-2.html", "/en/start-3.html", "/en/start-4.html", "/en/start-5.html", "/en/start.html", "/en/strings.html", "/en/telegram-bot.html", "/en/templates.html", "/en/terms.html", "/en/testing.html", "/en/types.html", "/en/venv.html", "/exam.html", "/exceptions.html", "/fastapi.html", "/files.html", "/frameworks.html", "/functions.html", "/generators.html", "/git.html", "/glossary.html", "/html-css.html", "/idioms.html", "/index.html", "/javascript.html", "/json.html", "/kk/about.html", "/kk/api.html", "/kk/async.html", "/kk/auth.html", "/kk/cheatsheet.html", "/kk/contacts.html", "/kk/course.html", "/kk/csv.html", "/kk/databases.html", "/kk/dates.html", "/kk/debugging.html", "/kk/deploy.html", "/kk/django-next.html", "/kk/exam.html", "/kk/exceptions.html", "/kk/fastapi.html", "/kk/files.html", "/kk/frameworks.html", "/kk/functions.html", "/kk/generators.html", "/kk/git.html", "/kk/glossary.html", "/kk/html-css.html", "/kk/idioms.html", "/kk/index.html", "/kk/javascript.html", "/kk/json.html", "/kk/lists.html", "/kk/modules.html", "/kk/oop.html", "/kk/parser.html", "/kk/playground.html", "/kk/practice.html", "/kk/privacy.html", "/kk/progress.html", "/kk/project.html", "/kk/project2.html", "/kk/regex.html", "/kk/requests.html", "/kk/setup.html", "/kk/start-2.html", "/kk/start-3.html", "/kk/start-4.html", "/kk/start-5.html", "/kk/start.html", "/kk/strings.html", "/kk/telegram-bot.html", "/kk/templates.html", "/kk/terms.html", "/kk/testing.html", "/kk/types.html", "/kk/venv.html", "/lists.html", "/modules.html", "/oop.html", "/parser.html", "/playground.html", "/practice.html", "/privacy.html", "/progress.html", "/project.html", "/project2.html", "/regex.html", "/requests.html", "/setup.html", "/start-2.html", "/start-3.html", "/start-4.html", "/start-5.html", "/start.html", "/strings.html", "/telegram-bot.html", "/templates.html", "/terms.html", "/testing.html", "/types.html", "/venv.html", "/styles.css", "/script.js", "/features.js", "/assets/i18n.js", "/assets/checker.py", "/assets/icon.svg", "/assets/icon-192.png", "/manifest.webmanifest"];
const REVISIONS = {"/": "561fc12e06", "/kk/": "d035d4de70", "/en/": "17eca1c652", "/about.html": "2c104f7d50", "/api.html": "c8aa4e35a6", "/assets/demo/books-2.html": "7981d9f77b", "/assets/demo/books.html": "b88aaf1a65", "/assets/demo/en/books-2.html": "7865bd4ba6", "/assets/demo/en/books.html": "588e3d358f", "/assets/demo/kk/books-2.html": "4ed797412f", "/assets/demo/kk/books.html": "74d624322c", "/async.html": "8bb558899b", "/auth.html": "408863beed", "/cheatsheet.html": "44792f60d9", "/contacts.html": "0efd307b9d", "/course.html": "3b1d787308", "/csv.html": "a005a81153", "/databases.html": "02d7d3a0f0", "/dates.html": "6a857addfd", "/debugging.html": "2da45bed9b", "/deploy.html": "63ec2b32c4", "/django-next.html": "ac49bd6ab8", "/en/about.html": "7fc2e2880d", "/en/api.html": "914f5894ff", "/en/async.html": "70311f5efc", "/en/auth.html": "31d8af929f", "/en/cheatsheet.html": "084a9f0560", "/en/contacts.html": "44224d162f", "/en/course.html": "eb93912bb1", "/en/csv.html": "ff0be892b3", "/en/databases.html": "9ef922b87d", "/en/dates.html": "b48b470e91", "/en/debugging.html": "858f7f2914", "/en/deploy.html": "88ad469904", "/en/django-next.html": "0627feaae9", "/en/exam.html": "ad568d3590", "/en/exceptions.html": "3d4d3141eb", "/en/fastapi.html": "494e750d64", "/en/files.html": "0b0c8adf69", "/en/frameworks.html": "146ac4cb15", "/en/functions.html": "81691059b7", "/en/generators.html": "db032e0e7a", "/en/git.html": "d508245fa2", "/en/glossary.html": "634e99c42b", "/en/html-css.html": "160de3f4ff", "/en/idioms.html": "4e09021825", "/en/index.html": "17eca1c652", "/en/javascript.html": "d29c3761c7", "/en/json.html": "07d5d5fc46", "/en/lists.html": "d4f7f5103f", "/en/modules.html": "6567253d47", "/en/oop.html": "5ac050bbad", "/en/parser.html": "726655bd77", "/en/playground.html": "011185da90", "/en/practice.html": "dc6f1694d6", "/en/privacy.html": "022d8e4179", "/en/progress.html": "9a586e5c92", "/en/project.html": "bdd9c99ad4", "/en/project2.html": "27694d3ef4", "/en/regex.html": "387d4ba5c7", "/en/requests.html": "a57706c26b", "/en/setup.html": "24f53b6638", "/en/start-2.html": "180c17b9d1", "/en/start-3.html": "1d43481225", "/en/start-4.html": "b56804daad", "/en/start-5.html": "7b4d5550b1", "/en/start.html": "fdd91e53b1", "/en/strings.html": "972e73f3b3", "/en/telegram-bot.html": "3e7b85233d", "/en/templates.html": "d496ec479c", "/en/terms.html": "bde6eeaa78", "/en/testing.html": "c44816afa4", "/en/types.html": "32fb72a0aa", "/en/venv.html": "5341236d23", "/exam.html": "79aa1ab9e1", "/exceptions.html": "537e3143a3", "/fastapi.html": "afb32ad7b1", "/files.html": "c7a843568d", "/frameworks.html": "c2643c8440", "/functions.html": "2b71789642", "/generators.html": "f74e91e29a", "/git.html": "5b2b7deaaf", "/glossary.html": "d8ad9d458e", "/html-css.html": "28de973074", "/idioms.html": "ad20bd4795", "/index.html": "561fc12e06", "/javascript.html": "3228cb2628", "/json.html": "cfb9293e11", "/kk/about.html": "df95c2f430", "/kk/api.html": "bb95c42a0f", "/kk/async.html": "261feaea81", "/kk/auth.html": "b52b0bb456", "/kk/cheatsheet.html": "899e6c578c", "/kk/contacts.html": "d222c76eac", "/kk/course.html": "85197ea998", "/kk/csv.html": "2e40079763", "/kk/databases.html": "6eb48eedc0", "/kk/dates.html": "7809be656f", "/kk/debugging.html": "3942853c5e", "/kk/deploy.html": "4ee669a8e9", "/kk/django-next.html": "82a86ca627", "/kk/exam.html": "094891b5b6", "/kk/exceptions.html": "16eb3ab3dd", "/kk/fastapi.html": "1b47f9f83d", "/kk/files.html": "0b3bab7dd1", "/kk/frameworks.html": "8b4f18f51b", "/kk/functions.html": "4d6204d52f", "/kk/generators.html": "f7e10eb2a1", "/kk/git.html": "fb06fac464", "/kk/glossary.html": "c626089bf0", "/kk/html-css.html": "00d7b533a5", "/kk/idioms.html": "d228d72683", "/kk/index.html": "d035d4de70", "/kk/javascript.html": "d386be4c4e", "/kk/json.html": "5d537d2eda", "/kk/lists.html": "a5481f3fb2", "/kk/modules.html": "e2d53fa667", "/kk/oop.html": "02b66b0383", "/kk/parser.html": "4cb023161f", "/kk/playground.html": "8d69835fcd", "/kk/practice.html": "0cf5b2211f", "/kk/privacy.html": "6e6b0b81c3", "/kk/progress.html": "f2b4c33190", "/kk/project.html": "8cfabfc3f6", "/kk/project2.html": "a6c35a07e9", "/kk/regex.html": "bbe26a28ba", "/kk/requests.html": "866541d2ad", "/kk/setup.html": "aad834366c", "/kk/start-2.html": "d226edf889", "/kk/start-3.html": "77680de79d", "/kk/start-4.html": "82a4efeb26", "/kk/start-5.html": "8e0b9a37f6", "/kk/start.html": "6305a8fe2d", "/kk/strings.html": "7a7bffac8c", "/kk/telegram-bot.html": "e525432059", "/kk/templates.html": "b7bfa7aa13", "/kk/terms.html": "bded2eba24", "/kk/testing.html": "90d7353941", "/kk/types.html": "b067ac5657", "/kk/venv.html": "57ff31c2e1", "/lists.html": "9eff8940f0", "/modules.html": "9049a8ee85", "/oop.html": "ceed890b4f", "/parser.html": "7f68cc50e0", "/playground.html": "2c9de95207", "/practice.html": "992d1096e3", "/privacy.html": "011b5851c9", "/progress.html": "774076dc21", "/project.html": "662a98e485", "/project2.html": "28f3eda82e", "/regex.html": "059cc2583d", "/requests.html": "3681bc48a7", "/setup.html": "1ce38dedb4", "/start-2.html": "29b2c94fbc", "/start-3.html": "4580e098a3", "/start-4.html": "1a52bad94d", "/start-5.html": "a758cbf79f", "/start.html": "2d6229047c", "/strings.html": "91620f5515", "/telegram-bot.html": "abca41f6c9", "/templates.html": "9fe55ff47d", "/terms.html": "0a207a9946", "/testing.html": "c87b176249", "/types.html": "aca5abd2a2", "/venv.html": "81917d9b2a", "/styles.css": "a72045ed19", "/script.js": "c7c2e948e3", "/features.js": "c1500a276c", "/assets/i18n.js": "069fd1ad56", "/assets/checker.py": "6e2c57d614", "/assets/icon.svg": "0073e0c0d7", "/assets/icon-192.png": "8b5a25f526", "/manifest.webmanifest": "e6e50635a4"};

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
