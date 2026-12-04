/* Service worker PyWeb Guide: офлайн и быстрые повторные визиты.
   VERSION и PRECACHE вписывает tools/build_sw.py по содержимому файлов сайта: любая правка
   меняет версию, новый worker ставится, а кэш прошлой версии удаляется. Руками не править. */
const VERSION = "pyweb-663d59df80";
const PRECACHE = ["/", "/kk/", "/en/", "/about.html", "/api.html", "/assets/demo/books-2.html", "/assets/demo/books.html", "/assets/demo/en/books-2.html", "/assets/demo/en/books.html", "/assets/demo/kk/books-2.html", "/assets/demo/kk/books.html", "/async.html", "/auth.html", "/cheatsheet.html", "/contacts.html", "/course.html", "/csv.html", "/databases.html", "/dates.html", "/debugging.html", "/deploy.html", "/django-next.html", "/en/about.html", "/en/api.html", "/en/async.html", "/en/auth.html", "/en/cheatsheet.html", "/en/contacts.html", "/en/course.html", "/en/csv.html", "/en/databases.html", "/en/dates.html", "/en/debugging.html", "/en/deploy.html", "/en/django-next.html", "/en/exam.html", "/en/exceptions.html", "/en/fastapi.html", "/en/files.html", "/en/frameworks.html", "/en/functions.html", "/en/generators.html", "/en/git.html", "/en/glossary.html", "/en/html-css.html", "/en/idioms.html", "/en/index.html", "/en/javascript.html", "/en/json.html", "/en/modules.html", "/en/oop.html", "/en/parser.html", "/en/playground.html", "/en/practice.html", "/en/privacy.html", "/en/progress.html", "/en/project.html", "/en/project2.html", "/en/regex.html", "/en/requests.html", "/en/setup.html", "/en/start-2.html", "/en/start-3.html", "/en/start-4.html", "/en/start-5.html", "/en/start.html", "/en/telegram-bot.html", "/en/templates.html", "/en/terms.html", "/en/testing.html", "/en/types.html", "/en/venv.html", "/exam.html", "/exceptions.html", "/fastapi.html", "/files.html", "/frameworks.html", "/functions.html", "/generators.html", "/git.html", "/glossary.html", "/html-css.html", "/idioms.html", "/index.html", "/javascript.html", "/json.html", "/kk/about.html", "/kk/api.html", "/kk/async.html", "/kk/auth.html", "/kk/cheatsheet.html", "/kk/contacts.html", "/kk/course.html", "/kk/csv.html", "/kk/databases.html", "/kk/dates.html", "/kk/debugging.html", "/kk/deploy.html", "/kk/django-next.html", "/kk/exam.html", "/kk/exceptions.html", "/kk/fastapi.html", "/kk/files.html", "/kk/frameworks.html", "/kk/functions.html", "/kk/generators.html", "/kk/git.html", "/kk/glossary.html", "/kk/html-css.html", "/kk/idioms.html", "/kk/index.html", "/kk/javascript.html", "/kk/json.html", "/kk/modules.html", "/kk/oop.html", "/kk/parser.html", "/kk/playground.html", "/kk/practice.html", "/kk/privacy.html", "/kk/progress.html", "/kk/project.html", "/kk/project2.html", "/kk/regex.html", "/kk/requests.html", "/kk/setup.html", "/kk/start-2.html", "/kk/start-3.html", "/kk/start-4.html", "/kk/start-5.html", "/kk/start.html", "/kk/telegram-bot.html", "/kk/templates.html", "/kk/terms.html", "/kk/testing.html", "/kk/types.html", "/kk/venv.html", "/modules.html", "/oop.html", "/parser.html", "/playground.html", "/practice.html", "/privacy.html", "/progress.html", "/project.html", "/project2.html", "/regex.html", "/requests.html", "/setup.html", "/start-2.html", "/start-3.html", "/start-4.html", "/start-5.html", "/start.html", "/telegram-bot.html", "/templates.html", "/terms.html", "/testing.html", "/types.html", "/venv.html", "/styles.css", "/script.js", "/features.js", "/assets/i18n.js", "/assets/checker.py", "/assets/icon.svg", "/assets/icon-192.png", "/manifest.webmanifest"];
const REVISIONS = {"/": "1021b1c91d", "/kk/": "a650ec697d", "/en/": "0449f6a31c", "/about.html": "481d4eb74a", "/api.html": "03da3c7f2e", "/assets/demo/books-2.html": "7981d9f77b", "/assets/demo/books.html": "b88aaf1a65", "/assets/demo/en/books-2.html": "7865bd4ba6", "/assets/demo/en/books.html": "588e3d358f", "/assets/demo/kk/books-2.html": "4ed797412f", "/assets/demo/kk/books.html": "74d624322c", "/async.html": "ffad9f8498", "/auth.html": "bc02c9bb76", "/cheatsheet.html": "25377e3ce4", "/contacts.html": "6d32261815", "/course.html": "98e460176a", "/csv.html": "ed82034841", "/databases.html": "ddf7829c55", "/dates.html": "51eadc85de", "/debugging.html": "fdd5e2ab2c", "/deploy.html": "c35c815d73", "/django-next.html": "3d26d28146", "/en/about.html": "6f8f223c30", "/en/api.html": "17566c09d6", "/en/async.html": "3446c0cae7", "/en/auth.html": "86b83e7e15", "/en/cheatsheet.html": "628d4f3f4c", "/en/contacts.html": "792a1af5e0", "/en/course.html": "e645f1cf59", "/en/csv.html": "3bd3006b69", "/en/databases.html": "ffc0513981", "/en/dates.html": "88b38f56e6", "/en/debugging.html": "57f83bca16", "/en/deploy.html": "87f32a1487", "/en/django-next.html": "d025f558ba", "/en/exam.html": "fbe4d8f76d", "/en/exceptions.html": "73cd35fa86", "/en/fastapi.html": "fb190db37a", "/en/files.html": "994fb57c67", "/en/frameworks.html": "bff8df46ea", "/en/functions.html": "7d586968c7", "/en/generators.html": "7199b7f839", "/en/git.html": "f19686ebf3", "/en/glossary.html": "a51f64ceb7", "/en/html-css.html": "14d758e9df", "/en/idioms.html": "f24b30fe40", "/en/index.html": "0449f6a31c", "/en/javascript.html": "5d8e5d7e1a", "/en/json.html": "33ea0214b8", "/en/modules.html": "d190a97396", "/en/oop.html": "c459be7ddc", "/en/parser.html": "9b8899df1c", "/en/playground.html": "f1820c7c42", "/en/practice.html": "9a84b5c5cc", "/en/privacy.html": "adbe9ab9c7", "/en/progress.html": "a2fac3dea2", "/en/project.html": "100d2290c5", "/en/project2.html": "0d9b53ac07", "/en/regex.html": "14caa48233", "/en/requests.html": "962c7ac218", "/en/setup.html": "9a23ce7159", "/en/start-2.html": "be6867c337", "/en/start-3.html": "840a72bf05", "/en/start-4.html": "72a432d6bb", "/en/start-5.html": "035fd37713", "/en/start.html": "b7c2b5105b", "/en/telegram-bot.html": "390ae4ec84", "/en/templates.html": "e9be3e92be", "/en/terms.html": "2428c6da8d", "/en/testing.html": "772589290b", "/en/types.html": "d511655b86", "/en/venv.html": "cbabe65b0f", "/exam.html": "60a0d7595d", "/exceptions.html": "e258311b0b", "/fastapi.html": "e6f34083fa", "/files.html": "eaddd52ea0", "/frameworks.html": "f0a7a40f7b", "/functions.html": "ecf0fc4fd5", "/generators.html": "141d5ecae9", "/git.html": "4de5ec52ce", "/glossary.html": "3ef0c30030", "/html-css.html": "0c67ba3d84", "/idioms.html": "b7787ab2b0", "/index.html": "1021b1c91d", "/javascript.html": "a881e19a0b", "/json.html": "fb1c23d06b", "/kk/about.html": "f705c15b33", "/kk/api.html": "48fdc5d8b4", "/kk/async.html": "337f513ea6", "/kk/auth.html": "940c198e62", "/kk/cheatsheet.html": "57b6747181", "/kk/contacts.html": "71331d2037", "/kk/course.html": "c844bd19c8", "/kk/csv.html": "61a35457be", "/kk/databases.html": "c462abdbb6", "/kk/dates.html": "72d8477a75", "/kk/debugging.html": "08bbc83d58", "/kk/deploy.html": "25614d0fb7", "/kk/django-next.html": "74c819db2d", "/kk/exam.html": "c6d2301138", "/kk/exceptions.html": "55caba12b2", "/kk/fastapi.html": "e2d7bfee06", "/kk/files.html": "f24cfc0f72", "/kk/frameworks.html": "a1aa47e7da", "/kk/functions.html": "44eee18c56", "/kk/generators.html": "b8e2734e8c", "/kk/git.html": "fa26dd984c", "/kk/glossary.html": "6248ea4b80", "/kk/html-css.html": "568198a9fb", "/kk/idioms.html": "592af5ec11", "/kk/index.html": "a650ec697d", "/kk/javascript.html": "957ac1137d", "/kk/json.html": "647ed264f7", "/kk/modules.html": "5d22f0b285", "/kk/oop.html": "0630209722", "/kk/parser.html": "79de69fe9c", "/kk/playground.html": "293bc0f5ca", "/kk/practice.html": "5766503047", "/kk/privacy.html": "af84823044", "/kk/progress.html": "f0a2f8db5a", "/kk/project.html": "d1899aee71", "/kk/project2.html": "8d5d334ab6", "/kk/regex.html": "11c3fd7049", "/kk/requests.html": "bc3587421e", "/kk/setup.html": "dc3ecbe3da", "/kk/start-2.html": "d5040f8463", "/kk/start-3.html": "a2091310bc", "/kk/start-4.html": "d310cdfeeb", "/kk/start-5.html": "bd3b4bdbc2", "/kk/start.html": "b8bb167b54", "/kk/telegram-bot.html": "368b731323", "/kk/templates.html": "1da10b7af1", "/kk/terms.html": "6b4f1c9b2a", "/kk/testing.html": "bba61df424", "/kk/types.html": "fb35b26206", "/kk/venv.html": "098ed5d0f0", "/modules.html": "9d9edf56f2", "/oop.html": "580ef4c288", "/parser.html": "bf47ccf5f4", "/playground.html": "da5ffaef6e", "/practice.html": "0140812a25", "/privacy.html": "a2f65ceacf", "/progress.html": "9ee069b874", "/project.html": "20eb856815", "/project2.html": "c7fd65e75d", "/regex.html": "b9946b7a8d", "/requests.html": "67c04b6f1c", "/setup.html": "a4853d6d6d", "/start-2.html": "19cc90f88a", "/start-3.html": "81f7c0ec9a", "/start-4.html": "fb4150c921", "/start-5.html": "e8bc34e791", "/start.html": "ec8ecc88b1", "/telegram-bot.html": "a3879bb4c5", "/templates.html": "55fa0368d0", "/terms.html": "00bb02057c", "/testing.html": "bf82d899c8", "/types.html": "21aa2a4e51", "/venv.html": "1afb8f5b3d", "/styles.css": "a72045ed19", "/script.js": "47bd0fe86f", "/features.js": "c1500a276c", "/assets/i18n.js": "069fd1ad56", "/assets/checker.py": "6e2c57d614", "/assets/icon.svg": "0073e0c0d7", "/assets/icon-192.png": "8b5a25f526", "/manifest.webmanifest": "e6e50635a4"};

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
