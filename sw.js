/* Service worker PyWeb Guide: офлайн и быстрые повторные визиты.
   VERSION и PRECACHE вписывает tools/build_sw.py по содержимому файлов сайта: любая правка
   меняет версию, новый worker ставится, а кэш прошлой версии удаляется. Руками не править. */
<<<<<<< HEAD
const VERSION = "pyweb-f7acc1846c";
=======
const VERSION = "pyweb-78ed9d97c5";
>>>>>>> origin/main
const PRECACHE = ["/", "/kk/", "/en/", "/about.html", "/algorithms.html", "/api.html", "/assets/demo/books-2.html", "/assets/demo/books.html", "/assets/demo/en/books-2.html", "/assets/demo/en/books.html", "/assets/demo/kk/books-2.html", "/assets/demo/kk/books.html", "/async.html", "/auth.html", "/cheatsheet.html", "/contacts.html", "/course.html", "/csv.html", "/databases.html", "/dates.html", "/debugging.html", "/deploy.html", "/django-next.html", "/en/about.html", "/en/algorithms.html", "/en/api.html", "/en/async.html", "/en/auth.html", "/en/cheatsheet.html", "/en/contacts.html", "/en/course.html", "/en/csv.html", "/en/databases.html", "/en/dates.html", "/en/debugging.html", "/en/deploy.html", "/en/django-next.html", "/en/env.html", "/en/exam.html", "/en/exceptions.html", "/en/fastapi.html", "/en/files.html", "/en/frameworks.html", "/en/functions.html", "/en/generators.html", "/en/git.html", "/en/glossary.html", "/en/html-css.html", "/en/idioms.html", "/en/index.html", "/en/javascript.html", "/en/json.html", "/en/lists.html", "/en/modules.html", "/en/oop.html", "/en/parser.html", "/en/playground.html", "/en/practice.html", "/en/privacy.html", "/en/progress.html", "/en/project.html", "/en/project2.html", "/en/regex.html", "/en/requests.html", "/en/setup.html", "/en/start-2.html", "/en/start-3.html", "/en/start-4.html", "/en/start-5.html", "/en/start.html", "/en/strings.html", "/en/telegram-bot.html", "/en/templates.html", "/en/terms.html", "/en/testing.html", "/en/types.html", "/en/venv.html", "/env.html", "/exam.html", "/exceptions.html", "/fastapi.html", "/files.html", "/frameworks.html", "/functions.html", "/generators.html", "/git.html", "/glossary.html", "/html-css.html", "/idioms.html", "/index.html", "/javascript.html", "/json.html", "/kk/about.html", "/kk/algorithms.html", "/kk/api.html", "/kk/async.html", "/kk/auth.html", "/kk/cheatsheet.html", "/kk/contacts.html", "/kk/course.html", "/kk/csv.html", "/kk/databases.html", "/kk/dates.html", "/kk/debugging.html", "/kk/deploy.html", "/kk/django-next.html", "/kk/env.html", "/kk/exam.html", "/kk/exceptions.html", "/kk/fastapi.html", "/kk/files.html", "/kk/frameworks.html", "/kk/functions.html", "/kk/generators.html", "/kk/git.html", "/kk/glossary.html", "/kk/html-css.html", "/kk/idioms.html", "/kk/index.html", "/kk/javascript.html", "/kk/json.html", "/kk/lists.html", "/kk/modules.html", "/kk/oop.html", "/kk/parser.html", "/kk/playground.html", "/kk/practice.html", "/kk/privacy.html", "/kk/progress.html", "/kk/project.html", "/kk/project2.html", "/kk/regex.html", "/kk/requests.html", "/kk/setup.html", "/kk/start-2.html", "/kk/start-3.html", "/kk/start-4.html", "/kk/start-5.html", "/kk/start.html", "/kk/strings.html", "/kk/telegram-bot.html", "/kk/templates.html", "/kk/terms.html", "/kk/testing.html", "/kk/types.html", "/kk/venv.html", "/lists.html", "/modules.html", "/oop.html", "/parser.html", "/playground.html", "/practice.html", "/privacy.html", "/progress.html", "/project.html", "/project2.html", "/regex.html", "/requests.html", "/setup.html", "/start-2.html", "/start-3.html", "/start-4.html", "/start-5.html", "/start.html", "/strings.html", "/telegram-bot.html", "/templates.html", "/terms.html", "/testing.html", "/types.html", "/venv.html", "/styles.css", "/script.js", "/features.js", "/assets/i18n.js", "/assets/checker.py", "/assets/icon.svg", "/assets/icon-192.png", "/manifest.webmanifest"];
const REVISIONS = {"/": "95be8d0854", "/kk/": "5cc7cde00c", "/en/": "ee641388ed", "/about.html": "26c66b1a1e", "/algorithms.html": "d94e42c8c5", "/api.html": "a134af23f3", "/assets/demo/books-2.html": "7981d9f77b", "/assets/demo/books.html": "b88aaf1a65", "/assets/demo/en/books-2.html": "7865bd4ba6", "/assets/demo/en/books.html": "588e3d358f", "/assets/demo/kk/books-2.html": "4ed797412f", "/assets/demo/kk/books.html": "74d624322c", "/async.html": "4df58c187e", "/auth.html": "72a9d3bfbe", "/cheatsheet.html": "9ee853e8ec", "/contacts.html": "3bf4d2bd08", "/course.html": "71036abdd4", "/csv.html": "56ab0e29ed", "/databases.html": "17fe85fb00", "/dates.html": "6222a86eab", "/debugging.html": "26726ef0c2", "/deploy.html": "75e2fad189", "/django-next.html": "f3c2c9c68c", "/en/about.html": "86d2782192", "/en/algorithms.html": "6237f2c389", "/en/api.html": "fbddbdb81c", "/en/async.html": "54f7ea0f10", "/en/auth.html": "35b18c036d", "/en/cheatsheet.html": "3667829c67", "/en/contacts.html": "e3c7c88a1c", "/en/course.html": "9d98e4b562", "/en/csv.html": "ccc77ee03b", "/en/databases.html": "4210a784c8", "/en/dates.html": "0d5f09caac", "/en/debugging.html": "90ab8afd3a", "/en/deploy.html": "f214cd8709", "/en/django-next.html": "3954c18773", "/en/env.html": "45f4e9430c", "/en/exam.html": "34f076cc6c", "/en/exceptions.html": "0ee06e2c97", "/en/fastapi.html": "0f583f88ca", "/en/files.html": "92ccfcae21", "/en/frameworks.html": "a354b580cc", "/en/functions.html": "d0304511a6", "/en/generators.html": "4de2d4c8d2", "/en/git.html": "80c6e9b967", "/en/glossary.html": "b0e79f7337", "/en/html-css.html": "b26195be39", "/en/idioms.html": "49096a1449", "/en/index.html": "ee641388ed", "/en/javascript.html": "9e2693cd09", "/en/json.html": "f6f16ccfff", "/en/lists.html": "71504dcd22", "/en/modules.html": "b1f4be6e9f", "/en/oop.html": "cf1fa6ce17", "/en/parser.html": "bdf35cf0e2", "/en/playground.html": "4bce33efa2", "/en/practice.html": "080960c1c7", "/en/privacy.html": "c7f8bbe30f", "/en/progress.html": "cad7daaa6f", "/en/project.html": "432ec834e4", "/en/project2.html": "1366005aee", "/en/regex.html": "5de5ee6d3f", "/en/requests.html": "0cf1ace0cc", "/en/setup.html": "c41baf339d", "/en/start-2.html": "f5b6360f74", "/en/start-3.html": "bee49ef3db", "/en/start-4.html": "f73cf5db8d", "/en/start-5.html": "43b412efe5", "/en/start.html": "fa2b727ebb", "/en/strings.html": "7168d095c6", "/en/telegram-bot.html": "72e8705ab6", "/en/templates.html": "2753fee99d", "/en/terms.html": "e6bb813c22", "/en/testing.html": "e973580014", "/en/types.html": "9ab92f4eaf", "/en/venv.html": "26f26c26ce", "/env.html": "2af37a75ac", "/exam.html": "23277d828b", "/exceptions.html": "af8a857cb7", "/fastapi.html": "915e28cde4", "/files.html": "efe1f7e327", "/frameworks.html": "f91ebb9b77", "/functions.html": "2fbb1d1c04", "/generators.html": "23ba3c3ec7", "/git.html": "c779310679", "/glossary.html": "d8517d67e1", "/html-css.html": "f9f43946ba", "/idioms.html": "8c9970e4b0", "/index.html": "95be8d0854", "/javascript.html": "28a356db45", "/json.html": "ed97ebffae", "/kk/about.html": "e536cb7a15", "/kk/algorithms.html": "2a21849522", "/kk/api.html": "a436b72d7c", "/kk/async.html": "11661e8baa", "/kk/auth.html": "0961ef0bca", "/kk/cheatsheet.html": "610432f094", "/kk/contacts.html": "30589596a0", "/kk/course.html": "815fe182c9", "/kk/csv.html": "97d9085993", "/kk/databases.html": "b7da3c5e79", "/kk/dates.html": "c46948755b", "/kk/debugging.html": "589b67e0c4", "/kk/deploy.html": "e638401f93", "/kk/django-next.html": "c61362541e", "/kk/env.html": "4d3d018739", "/kk/exam.html": "719fd83c36", "/kk/exceptions.html": "690b7b511d", "/kk/fastapi.html": "ef58948f6e", "/kk/files.html": "3ebeff883c", "/kk/frameworks.html": "ff9b0468c4", "/kk/functions.html": "8e1831583f", "/kk/generators.html": "6d75d751dd", "/kk/git.html": "efe4fe5f7a", "/kk/glossary.html": "4d12cb9070", "/kk/html-css.html": "bf5c09f1ca", "/kk/idioms.html": "4f1d8fea22", "/kk/index.html": "5cc7cde00c", "/kk/javascript.html": "ea48f1b0e3", "/kk/json.html": "30551e3f2b", "/kk/lists.html": "15648cd62d", "/kk/modules.html": "25451d566d", "/kk/oop.html": "dce902d2fb", "/kk/parser.html": "594331e6c5", "/kk/playground.html": "74c65a1bad", "/kk/practice.html": "5b57617ea8", "/kk/privacy.html": "ceb28ce9f1", "/kk/progress.html": "86604c0ca7", "/kk/project.html": "f05c9c9bdf", "/kk/project2.html": "0692025ec9", "/kk/regex.html": "4407f5b445", "/kk/requests.html": "037054070f", "/kk/setup.html": "9d8adb7075", "/kk/start-2.html": "d8aa32b638", "/kk/start-3.html": "b510a34987", "/kk/start-4.html": "061ca3cecf", "/kk/start-5.html": "6ecb7f776e", "/kk/start.html": "17fc281912", "/kk/strings.html": "7d7a478c8c", "/kk/telegram-bot.html": "7b819e5886", "/kk/templates.html": "154352e5dc", "/kk/terms.html": "b9a47234d0", "/kk/testing.html": "9448707b38", "/kk/types.html": "9d20984231", "/kk/venv.html": "ff949e5258", "/lists.html": "2449161316", "/modules.html": "802f00ba5a", "/oop.html": "090d17cea8", "/parser.html": "991acdf96f", "/playground.html": "6294024180", "/practice.html": "0daa527b0b", "/privacy.html": "f61747fa1f", "/progress.html": "06d05cb125", "/project.html": "5b850079cc", "/project2.html": "9f1ad6c217", "/regex.html": "96370be394", "/requests.html": "3829990f9b", "/setup.html": "2b37e23eb6", "/start-2.html": "857d7ce4ed", "/start-3.html": "afe14db62c", "/start-4.html": "931fec95ff", "/start-5.html": "d319f4f575", "/start.html": "7d3ea639c2", "/strings.html": "e6205ba2e7", "/telegram-bot.html": "301e223343", "/templates.html": "1b6eff926a", "/terms.html": "3bde4b8d72", "/testing.html": "26527ec9c4", "/types.html": "378138291e", "/venv.html": "733343cfbe", "/styles.css": "cc8a29d0f5", "/script.js": "8a5fbcdbf1", "/features.js": "e1c7431598", "/assets/i18n.js": "0dd2df926f", "/assets/checker.py": "6e2c57d614", "/assets/icon.svg": "0073e0c0d7", "/assets/icon-192.png": "8b5a25f526", "/manifest.webmanifest": "e6e50635a4"};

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
