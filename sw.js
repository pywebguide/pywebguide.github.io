/* Service worker PyWeb Guide: офлайн и быстрые повторные визиты.
   VERSION и PRECACHE вписывает tools/build_sw.py по содержимому файлов сайта: любая правка
   меняет версию, новый worker ставится, а кэш прошлой версии удаляется. Руками не править. */
const VERSION = "pyweb-21c4b8cc0f";
const PRECACHE = ["/", "/kk/", "/en/", "/about.html", "/algorithms.html", "/api.html", "/assets/demo/books-2.html", "/assets/demo/books.html", "/assets/demo/en/books-2.html", "/assets/demo/en/books.html", "/assets/demo/kk/books-2.html", "/assets/demo/kk/books.html", "/async.html", "/auth.html", "/cheatsheet.html", "/contacts.html", "/course.html", "/csv.html", "/databases.html", "/dates.html", "/debugging.html", "/deploy.html", "/django-next.html", "/en/about.html", "/en/algorithms.html", "/en/api.html", "/en/async.html", "/en/auth.html", "/en/cheatsheet.html", "/en/contacts.html", "/en/course.html", "/en/csv.html", "/en/databases.html", "/en/dates.html", "/en/debugging.html", "/en/deploy.html", "/en/django-next.html", "/en/ent.html", "/en/env.html", "/en/exam.html", "/en/exceptions.html", "/en/fastapi.html", "/en/files.html", "/en/frameworks.html", "/en/functions.html", "/en/generators.html", "/en/git.html", "/en/glossary.html", "/en/html-css.html", "/en/idioms.html", "/en/index.html", "/en/javascript.html", "/en/json.html", "/en/lists.html", "/en/modules.html", "/en/oop.html", "/en/parser.html", "/en/playground.html", "/en/practice.html", "/en/privacy.html", "/en/progress.html", "/en/project.html", "/en/project2.html", "/en/regex.html", "/en/requests.html", "/en/setup.html", "/en/start-2.html", "/en/start-3.html", "/en/start-4.html", "/en/start-5.html", "/en/start.html", "/en/strings.html", "/en/telegram-bot.html", "/en/templates.html", "/en/terms.html", "/en/testing.html", "/en/types.html", "/en/venv.html", "/ent.html", "/env.html", "/exam.html", "/exceptions.html", "/fastapi.html", "/files.html", "/frameworks.html", "/functions.html", "/generators.html", "/git.html", "/glossary.html", "/html-css.html", "/idioms.html", "/index.html", "/javascript.html", "/json.html", "/kk/about.html", "/kk/algorithms.html", "/kk/api.html", "/kk/async.html", "/kk/auth.html", "/kk/cheatsheet.html", "/kk/contacts.html", "/kk/course.html", "/kk/csv.html", "/kk/databases.html", "/kk/dates.html", "/kk/debugging.html", "/kk/deploy.html", "/kk/django-next.html", "/kk/ent.html", "/kk/env.html", "/kk/exam.html", "/kk/exceptions.html", "/kk/fastapi.html", "/kk/files.html", "/kk/frameworks.html", "/kk/functions.html", "/kk/generators.html", "/kk/git.html", "/kk/glossary.html", "/kk/html-css.html", "/kk/idioms.html", "/kk/index.html", "/kk/javascript.html", "/kk/json.html", "/kk/lists.html", "/kk/modules.html", "/kk/oop.html", "/kk/parser.html", "/kk/playground.html", "/kk/practice.html", "/kk/privacy.html", "/kk/progress.html", "/kk/project.html", "/kk/project2.html", "/kk/regex.html", "/kk/requests.html", "/kk/setup.html", "/kk/start-2.html", "/kk/start-3.html", "/kk/start-4.html", "/kk/start-5.html", "/kk/start.html", "/kk/strings.html", "/kk/telegram-bot.html", "/kk/templates.html", "/kk/terms.html", "/kk/testing.html", "/kk/types.html", "/kk/venv.html", "/lists.html", "/modules.html", "/oop.html", "/parser.html", "/playground.html", "/practice.html", "/privacy.html", "/progress.html", "/project.html", "/project2.html", "/regex.html", "/requests.html", "/setup.html", "/start-2.html", "/start-3.html", "/start-4.html", "/start-5.html", "/start.html", "/strings.html", "/telegram-bot.html", "/templates.html", "/terms.html", "/testing.html", "/types.html", "/venv.html", "/styles.css", "/script.js", "/features.js", "/assets/i18n.js", "/assets/checker.py", "/assets/icon.svg", "/assets/icon-192.png", "/manifest.webmanifest"];
const REVISIONS = {"/": "994482caf9", "/kk/": "603c8f093d", "/en/": "0ae77f0b1a", "/about.html": "c51aacade4", "/algorithms.html": "ac61ba2c8d", "/api.html": "5aaea80c7d", "/assets/demo/books-2.html": "7981d9f77b", "/assets/demo/books.html": "b88aaf1a65", "/assets/demo/en/books-2.html": "7865bd4ba6", "/assets/demo/en/books.html": "588e3d358f", "/assets/demo/kk/books-2.html": "4ed797412f", "/assets/demo/kk/books.html": "74d624322c", "/async.html": "f0c91cb65a", "/auth.html": "783de32b8c", "/cheatsheet.html": "afd7875897", "/contacts.html": "ac64a73550", "/course.html": "6c126bc4f7", "/csv.html": "d56365796e", "/databases.html": "f5e90f0ffb", "/dates.html": "5ea5acf664", "/debugging.html": "1599de70c7", "/deploy.html": "da27910d73", "/django-next.html": "fb9961437b", "/en/about.html": "348982e346", "/en/algorithms.html": "8b73a8355b", "/en/api.html": "fd7b4d376a", "/en/async.html": "fd0b64fbf3", "/en/auth.html": "4e7ef37296", "/en/cheatsheet.html": "20e3a9fbf1", "/en/contacts.html": "30620d1579", "/en/course.html": "3c009a4f11", "/en/csv.html": "3394750b13", "/en/databases.html": "e6c47990ee", "/en/dates.html": "ac2d05123a", "/en/debugging.html": "8dfca5a0f1", "/en/deploy.html": "a6e5feef17", "/en/django-next.html": "50edb589db", "/en/ent.html": "0b3c59dff8", "/en/env.html": "8dc5192e9a", "/en/exam.html": "1702ae151b", "/en/exceptions.html": "9fc961c89b", "/en/fastapi.html": "717e072685", "/en/files.html": "628eac24e5", "/en/frameworks.html": "8b907be287", "/en/functions.html": "4f279935f6", "/en/generators.html": "534290e3c6", "/en/git.html": "8c29c1ef07", "/en/glossary.html": "3c7a8012dd", "/en/html-css.html": "2c0d8531e1", "/en/idioms.html": "74efbd399b", "/en/index.html": "0ae77f0b1a", "/en/javascript.html": "5e96df9a35", "/en/json.html": "f4ff71603e", "/en/lists.html": "f951f0c68e", "/en/modules.html": "0dc0506d10", "/en/oop.html": "b27d799def", "/en/parser.html": "5ad53389f9", "/en/playground.html": "d9d09a8fad", "/en/practice.html": "778f99d48c", "/en/privacy.html": "20c28c101d", "/en/progress.html": "7bacf85e70", "/en/project.html": "ebd68a2add", "/en/project2.html": "44c8051736", "/en/regex.html": "337cf99483", "/en/requests.html": "b114c36561", "/en/setup.html": "9f48e26f2d", "/en/start-2.html": "a4944fde39", "/en/start-3.html": "ea1d2b19e5", "/en/start-4.html": "e1aa76cd28", "/en/start-5.html": "c4f3475771", "/en/start.html": "fc7e19f624", "/en/strings.html": "e875904d35", "/en/telegram-bot.html": "b774c29a49", "/en/templates.html": "7f59ddcf66", "/en/terms.html": "b892f577d4", "/en/testing.html": "957c9410d8", "/en/types.html": "87bfb49591", "/en/venv.html": "96953586bb", "/ent.html": "cca8cf1245", "/env.html": "6d383d16c4", "/exam.html": "9e525e447e", "/exceptions.html": "2b4e751897", "/fastapi.html": "c915081af8", "/files.html": "eb177e12b3", "/frameworks.html": "0b5bb21e00", "/functions.html": "54ab107228", "/generators.html": "56115d82f4", "/git.html": "b5df569120", "/glossary.html": "2caed5a596", "/html-css.html": "6dba09362f", "/idioms.html": "7da8a9f8ab", "/index.html": "994482caf9", "/javascript.html": "7a63a51c61", "/json.html": "b1bef4466b", "/kk/about.html": "94f80bb0ef", "/kk/algorithms.html": "3977c185a4", "/kk/api.html": "4991cc8dbd", "/kk/async.html": "c4d00412d8", "/kk/auth.html": "bd663459ce", "/kk/cheatsheet.html": "ca77b8068d", "/kk/contacts.html": "fd7082a9dd", "/kk/course.html": "d56e8cba8c", "/kk/csv.html": "4d38fa0e8d", "/kk/databases.html": "3651cd6e50", "/kk/dates.html": "3cfbf3574b", "/kk/debugging.html": "2e2b91d1b7", "/kk/deploy.html": "5d039afd6e", "/kk/django-next.html": "01c241dd0a", "/kk/ent.html": "36f601d421", "/kk/env.html": "ecdefde113", "/kk/exam.html": "abee57e411", "/kk/exceptions.html": "def2bce333", "/kk/fastapi.html": "7bd8c08b70", "/kk/files.html": "37c2f6958d", "/kk/frameworks.html": "666f23ba79", "/kk/functions.html": "c760707375", "/kk/generators.html": "54a4992550", "/kk/git.html": "7b832e7f83", "/kk/glossary.html": "f617c07ab7", "/kk/html-css.html": "54bc00e095", "/kk/idioms.html": "23d13df07b", "/kk/index.html": "603c8f093d", "/kk/javascript.html": "89179f5a7a", "/kk/json.html": "5ec26a49e1", "/kk/lists.html": "8348451f5e", "/kk/modules.html": "dc0d34e14e", "/kk/oop.html": "43b9086957", "/kk/parser.html": "2da1bbaa5e", "/kk/playground.html": "f14908fcd1", "/kk/practice.html": "05f99de019", "/kk/privacy.html": "17b7b2f48f", "/kk/progress.html": "4a30cb9232", "/kk/project.html": "8590a935f0", "/kk/project2.html": "c598d7f237", "/kk/regex.html": "f16d04c3b9", "/kk/requests.html": "57598f89fc", "/kk/setup.html": "737636ba4b", "/kk/start-2.html": "42a54a8394", "/kk/start-3.html": "250a935fbc", "/kk/start-4.html": "df407232ae", "/kk/start-5.html": "4a203f6958", "/kk/start.html": "9f3db0b178", "/kk/strings.html": "221aa80641", "/kk/telegram-bot.html": "5206a62097", "/kk/templates.html": "3c426d3feb", "/kk/terms.html": "470739de6f", "/kk/testing.html": "92cb8af767", "/kk/types.html": "bbb3ef6e19", "/kk/venv.html": "be65475fd5", "/lists.html": "e69a779d71", "/modules.html": "15bc4a408a", "/oop.html": "5a249c95aa", "/parser.html": "2d31c20058", "/playground.html": "672eea7485", "/practice.html": "2c1fed556d", "/privacy.html": "52ba801065", "/progress.html": "121529b5cf", "/project.html": "ee21cf86c3", "/project2.html": "90d89b7aae", "/regex.html": "680341ae56", "/requests.html": "b3984008fb", "/setup.html": "a6af3343e7", "/start-2.html": "286c920100", "/start-3.html": "0696a14fa6", "/start-4.html": "87f201822b", "/start-5.html": "64695e966e", "/start.html": "04b79ac3b8", "/strings.html": "6b4eb20441", "/telegram-bot.html": "abe1791607", "/templates.html": "f733c3573c", "/terms.html": "d291899eab", "/testing.html": "5542e79558", "/types.html": "c7cba97802", "/venv.html": "5fb38e2f18", "/styles.css": "cc8a29d0f5", "/script.js": "9cbf125412", "/features.js": "e3fe9a2554", "/assets/i18n.js": "e8b90b01a2", "/assets/checker.py": "6e2c57d614", "/assets/icon.svg": "0073e0c0d7", "/assets/icon-192.png": "8b5a25f526", "/manifest.webmanifest": "e6e50635a4"};

const SITE_CACHE = "site-" + VERSION;
// Pyodide и колёса Flask лежат по адресам с номером версии и не меняются: им отдельный кэш без версии сайта.
// Адреса — как в features.js (PYODIDE_MIRRORS): jsDelivr, его второй адрес и копия на самом сайте
const RUNTIME_CACHE = "python-runtime-v1";
const PYTHON_HOSTS = ["cdn.jsdelivr.net", "fastly.jsdelivr.net"];
const PYTHON_PATHS = /^\/assets\/(?:pyodide|wheels)\//;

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

// По одному адресу, а не cache.addAll: addAll отклоняется целиком при любом сбое (404 после переименования,
// 502 от GitHub, обрыв сети), и тогда worker не ставится, а офлайна нет совсем. Что не скачалось,
// попадёт в кэш при первом открытии (обработчик fetch ниже)
function precache(cache, urls) {
  // cache: "reload" — мимо HTTP-кэша браузера: GitHub Pages разрешает хранить файлы 10 минут,
  // и без этого сразу после обновления сайта в кэш попала бы старая копия
  return Promise.allSettled(urls.map(function (url) {
    return cache.add(new Request(url, { cache: "reload" }));
  })).then(function (results) {
    const failed = urls.filter(function (url, i) { return results[i].status === "rejected"; });
    if (failed.length) {
      console.warn("PyWeb Guide: не сохранено для работы без сети (" + failed.length + " из " + urls.length + "): " + failed.join(" "));
    }
    return failed;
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
        })).then(function () { return precache(cache, download); });
      }).then(function (failed) {
        // Не скачалось — оставляем копию прошлой версии, если она есть: старый кэш удалится при активации,
        // а без сети лучше открыть прежнюю страницу, чем «Нет сети». Хеш такой копии не записываем,
        // и следующее обновление скачает файл заново
        return Promise.all(failed.map(function (url) {
          return old && old.match(url).then(function (hit) { if (hit) return cache.put(url, hit); });
        })).then(function () {
          const saved = {};
          list.forEach(function (url) { if (failed.indexOf(url) === -1) saved[url] = REVISIONS[url]; });
          return cache.put(REVISIONS_KEY, new Response(JSON.stringify(saved), { headers: { "Content-Type": "application/json" } }));
        });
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

// Язык по адресу: /kk/… и /en/… — казахский и английский, остальное — русский
function langOf(url) {
  const first = new URL(url).pathname.split("/")[1];
  return first === "kk" || first === "en" ? first : "ru";
}

// Страница «нет сети» на языке адреса: /kk/… — по-казахски, /en/… — по-английски
const OFFLINE = {
  ru: ["Нет сети", "Нет подключения к интернету", "Эту страницу вы ещё не открывали, поэтому её нет в памяти браузера. Уже открытые страницы и уроки работают без сети.", "На главную", "/"],
  kk: ["Желі жоқ", "Интернет байланысы жоқ", "Бұл бетті сіз әлі ашқан жоқсыз, сондықтан ол браузер жадында сақталмаған. Бұрын ашылған беттер мен сабақтар интернетсіз де ашылады.", "Басты бетке", "/kk/"],
  en: ["Offline", "No internet connection", "You have not opened this page yet, so it is not saved in your browser. Pages and lessons you have already opened work offline.", "Go to the home page", "/en/"]
};

function offlinePage(url) {
  const lang = langOf(url);
  const words = OFFLINE[lang] || OFFLINE.ru;
  return new Response(
    '<!doctype html><html lang="' + lang + '"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">' +
    "<title>" + words[0] + " — PyWeb Guide</title><body style=\"font:18px/1.6 sans-serif;max-width:40em;margin:10vh auto;padding:0 16px\">" +
    "<h1>" + words[1] + "</h1><p>" + words[2] + "</p><p><a href=\"" + words[4] + "\">" + words[3] + "</a></p></body></html>",
    { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } }
  );
}

self.addEventListener("fetch", function (event) {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);

  // Python в браузере: сначала кэш, потом сеть (загружается один раз)
  if (PYTHON_HOSTS.indexOf(url.hostname) !== -1 || (url.origin === self.location.origin && PYTHON_PATHS.test(url.pathname))) {
    // importScripts в потоке Python просит pyodide.js без CORS: такой ответ «непрозрачный», его нельзя
    // ни проверить, ни сохранить, и без сети Python не запускался бы. Просим тот же адрес с CORS
    const wanted = request.mode === "no-cors" ? new Request(request.url, { mode: "cors", credentials: "omit" }) : request;
    event.respondWith(caches.open(RUNTIME_CACHE).then(function (cache) {
      return cache.match(request).then(function (hit) {
        return hit || fetch(wanted).then(function (response) {
          if (response.ok) cache.put(request, response.clone());
          return response;
        });
      });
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
      network.catch(function () { return cached().then(function (hit) { return hit || offlinePage(request.url); }); }),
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
