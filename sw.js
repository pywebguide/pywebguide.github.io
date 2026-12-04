/* Service worker PyWeb Guide: офлайн и быстрые повторные визиты.
   VERSION и PRECACHE вписывает tools/build_sw.py по содержимому файлов сайта: любая правка
   меняет версию, новый worker ставится, а кэш прошлой версии удаляется. Руками не править. */
const VERSION = "pyweb-8e67f98bc7";
const PRECACHE = ["/", "/kk/", "/en/", "/about.html", "/api.html", "/assets/demo/books-2.html", "/assets/demo/books.html", "/assets/demo/en/books-2.html", "/assets/demo/en/books.html", "/assets/demo/kk/books-2.html", "/assets/demo/kk/books.html", "/async.html", "/auth.html", "/cheatsheet.html", "/contacts.html", "/course.html", "/csv.html", "/databases.html", "/dates.html", "/debugging.html", "/deploy.html", "/django-next.html", "/en/about.html", "/en/api.html", "/en/async.html", "/en/auth.html", "/en/cheatsheet.html", "/en/contacts.html", "/en/course.html", "/en/csv.html", "/en/databases.html", "/en/dates.html", "/en/debugging.html", "/en/deploy.html", "/en/django-next.html", "/en/exam.html", "/en/exceptions.html", "/en/fastapi.html", "/en/files.html", "/en/frameworks.html", "/en/functions.html", "/en/generators.html", "/en/git.html", "/en/glossary.html", "/en/html-css.html", "/en/idioms.html", "/en/index.html", "/en/javascript.html", "/en/json.html", "/en/modules.html", "/en/oop.html", "/en/parser.html", "/en/playground.html", "/en/practice.html", "/en/privacy.html", "/en/progress.html", "/en/project.html", "/en/project2.html", "/en/regex.html", "/en/requests.html", "/en/setup.html", "/en/start-2.html", "/en/start-3.html", "/en/start-4.html", "/en/start-5.html", "/en/start.html", "/en/telegram-bot.html", "/en/templates.html", "/en/terms.html", "/en/testing.html", "/en/types.html", "/exam.html", "/exceptions.html", "/fastapi.html", "/files.html", "/frameworks.html", "/functions.html", "/generators.html", "/git.html", "/glossary.html", "/html-css.html", "/idioms.html", "/index.html", "/javascript.html", "/json.html", "/kk/about.html", "/kk/api.html", "/kk/async.html", "/kk/auth.html", "/kk/cheatsheet.html", "/kk/contacts.html", "/kk/course.html", "/kk/csv.html", "/kk/databases.html", "/kk/dates.html", "/kk/debugging.html", "/kk/deploy.html", "/kk/django-next.html", "/kk/exam.html", "/kk/exceptions.html", "/kk/fastapi.html", "/kk/files.html", "/kk/frameworks.html", "/kk/functions.html", "/kk/generators.html", "/kk/git.html", "/kk/glossary.html", "/kk/html-css.html", "/kk/idioms.html", "/kk/index.html", "/kk/javascript.html", "/kk/json.html", "/kk/modules.html", "/kk/oop.html", "/kk/parser.html", "/kk/playground.html", "/kk/practice.html", "/kk/privacy.html", "/kk/progress.html", "/kk/project.html", "/kk/project2.html", "/kk/regex.html", "/kk/requests.html", "/kk/setup.html", "/kk/start-2.html", "/kk/start-3.html", "/kk/start-4.html", "/kk/start-5.html", "/kk/start.html", "/kk/telegram-bot.html", "/kk/templates.html", "/kk/terms.html", "/kk/testing.html", "/kk/types.html", "/modules.html", "/oop.html", "/parser.html", "/playground.html", "/practice.html", "/privacy.html", "/progress.html", "/project.html", "/project2.html", "/regex.html", "/requests.html", "/setup.html", "/start-2.html", "/start-3.html", "/start-4.html", "/start-5.html", "/start.html", "/telegram-bot.html", "/templates.html", "/terms.html", "/testing.html", "/types.html", "/styles.css", "/script.js", "/features.js", "/assets/i18n.js", "/assets/checker.py", "/assets/icon.svg", "/assets/icon-192.png", "/manifest.webmanifest"];
const REVISIONS = {"/": "e2196d4174", "/kk/": "c61c01c9e4", "/en/": "6f439ade90", "/about.html": "196c88d1c2", "/api.html": "b7daf6445a", "/assets/demo/books-2.html": "7981d9f77b", "/assets/demo/books.html": "b88aaf1a65", "/assets/demo/en/books-2.html": "7865bd4ba6", "/assets/demo/en/books.html": "588e3d358f", "/assets/demo/kk/books-2.html": "4ed797412f", "/assets/demo/kk/books.html": "74d624322c", "/async.html": "5a4d855058", "/auth.html": "a8ed962192", "/cheatsheet.html": "3847b2bd31", "/contacts.html": "8b5735b7e7", "/course.html": "57c3259af5", "/csv.html": "5a2193f14b", "/databases.html": "43f198cd65", "/dates.html": "321df10ce0", "/debugging.html": "b22398313d", "/deploy.html": "f04eaa3692", "/django-next.html": "fc099311eb", "/en/about.html": "b6999212e4", "/en/api.html": "c56da56e55", "/en/async.html": "b4f2e70603", "/en/auth.html": "409a9f330e", "/en/cheatsheet.html": "05f41170a9", "/en/contacts.html": "fec5a73293", "/en/course.html": "905c66e1a0", "/en/csv.html": "848cf1481a", "/en/databases.html": "b43ffe3e41", "/en/dates.html": "f3ea5427ef", "/en/debugging.html": "b85f007c5b", "/en/deploy.html": "05c9346ba6", "/en/django-next.html": "8e68cd35af", "/en/exam.html": "76dbc2b228", "/en/exceptions.html": "98f439187a", "/en/fastapi.html": "ce02535b5c", "/en/files.html": "a0ac97993c", "/en/frameworks.html": "e469582979", "/en/functions.html": "3d87962795", "/en/generators.html": "32a57c1314", "/en/git.html": "7ba44e2e0e", "/en/glossary.html": "9f351fb6f7", "/en/html-css.html": "d0b3c24b6d", "/en/idioms.html": "af241668ee", "/en/index.html": "6f439ade90", "/en/javascript.html": "86f36a3991", "/en/json.html": "9c3488a5cf", "/en/modules.html": "68a8e5f978", "/en/oop.html": "526ae01222", "/en/parser.html": "ce93273ab4", "/en/playground.html": "1d5fc413cf", "/en/practice.html": "24e6fdd691", "/en/privacy.html": "e5e1abf34d", "/en/progress.html": "fb0febdaf0", "/en/project.html": "bf46337fbf", "/en/project2.html": "c3d4c2ad7d", "/en/regex.html": "90d0404c10", "/en/requests.html": "83e1b6cbeb", "/en/setup.html": "1e5f4a990d", "/en/start-2.html": "6835ef825a", "/en/start-3.html": "8a47e52d8c", "/en/start-4.html": "1c0373a67a", "/en/start-5.html": "4a8dc68a7f", "/en/start.html": "05030c42e2", "/en/telegram-bot.html": "df79a3dd0e", "/en/templates.html": "8482e32a91", "/en/terms.html": "fb7e9342fd", "/en/testing.html": "1c62724a6a", "/en/types.html": "86ee14cec7", "/exam.html": "013ed5cb28", "/exceptions.html": "a3a4d25a92", "/fastapi.html": "f5cb0c3912", "/files.html": "71764202e2", "/frameworks.html": "4502e0943d", "/functions.html": "25c35dc183", "/generators.html": "9bab34a9ed", "/git.html": "9ce7895e23", "/glossary.html": "d22d7b7254", "/html-css.html": "52f93d1dec", "/idioms.html": "80d445df09", "/index.html": "e2196d4174", "/javascript.html": "7a46be16f0", "/json.html": "596ef1c7e9", "/kk/about.html": "4c475bc1e7", "/kk/api.html": "57e61e8573", "/kk/async.html": "6f86f4d0a1", "/kk/auth.html": "e207411351", "/kk/cheatsheet.html": "f251cd0f54", "/kk/contacts.html": "a7100e5cac", "/kk/course.html": "590303d8ff", "/kk/csv.html": "8907534ef9", "/kk/databases.html": "bd69498231", "/kk/dates.html": "8f8263cf3e", "/kk/debugging.html": "5b49c135bf", "/kk/deploy.html": "a2ccacfe98", "/kk/django-next.html": "1b8f4f488b", "/kk/exam.html": "959c778593", "/kk/exceptions.html": "c0dfc48cc7", "/kk/fastapi.html": "7d26f09943", "/kk/files.html": "0bc7ce7f74", "/kk/frameworks.html": "72a5355ac7", "/kk/functions.html": "a9adb6276c", "/kk/generators.html": "159b949740", "/kk/git.html": "3164db9cd3", "/kk/glossary.html": "c5ed93482d", "/kk/html-css.html": "0c86837a26", "/kk/idioms.html": "221b915cba", "/kk/index.html": "c61c01c9e4", "/kk/javascript.html": "fa19b5e0d2", "/kk/json.html": "2ee1310679", "/kk/modules.html": "b415a82d84", "/kk/oop.html": "66b912cdf8", "/kk/parser.html": "510d3803aa", "/kk/playground.html": "c084736e21", "/kk/practice.html": "a546c07b91", "/kk/privacy.html": "83ab58ef16", "/kk/progress.html": "520aae3259", "/kk/project.html": "e27660706e", "/kk/project2.html": "80032a60b3", "/kk/regex.html": "78153934ad", "/kk/requests.html": "9b2764f02f", "/kk/setup.html": "0d7938dc13", "/kk/start-2.html": "b1935c1071", "/kk/start-3.html": "4da75e8817", "/kk/start-4.html": "7c709e5a30", "/kk/start-5.html": "200a0c9f12", "/kk/start.html": "78b66a4393", "/kk/telegram-bot.html": "e3e4075805", "/kk/templates.html": "f9ded5c889", "/kk/terms.html": "c0df7a30d5", "/kk/testing.html": "3e856faa1a", "/kk/types.html": "829f3628be", "/modules.html": "5d34f5e2db", "/oop.html": "634015b5aa", "/parser.html": "2534302201", "/playground.html": "2bad388580", "/practice.html": "19ad5b1403", "/privacy.html": "19287b201e", "/progress.html": "178b17a872", "/project.html": "23db31257a", "/project2.html": "9f5e077f2b", "/regex.html": "0d33e7e4fb", "/requests.html": "f4d74077ad", "/setup.html": "48411e0d18", "/start-2.html": "f6c70d4a99", "/start-3.html": "e3f729bc9d", "/start-4.html": "e7fd285d7f", "/start-5.html": "90fc002f7a", "/start.html": "9c9c0453d2", "/telegram-bot.html": "1716c4c1df", "/templates.html": "72a0aa76bd", "/terms.html": "5749054f2d", "/testing.html": "0dd6d50f7e", "/types.html": "3877124f63", "/styles.css": "a72045ed19", "/script.js": "47bd0fe86f", "/features.js": "c1500a276c", "/assets/i18n.js": "069fd1ad56", "/assets/checker.py": "6e2c57d614", "/assets/icon.svg": "0073e0c0d7", "/assets/icon-192.png": "8b5a25f526", "/manifest.webmanifest": "e6e50635a4"};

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
