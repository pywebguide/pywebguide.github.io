/* Service worker PyWeb Guide: офлайн и быстрые повторные визиты.
   VERSION и PRECACHE вписывает tools/build_sw.py по содержимому файлов сайта: любая правка
   меняет версию, новый worker ставится, а кэш прошлой версии удаляется. Руками не править. */
const VERSION = "pyweb-49fd33a57c";
const PRECACHE = ["/", "/kk/", "/en/", "/about.html", "/algorithms.html", "/api.html", "/assets/demo/books-2.html", "/assets/demo/books.html", "/assets/demo/en/books-2.html", "/assets/demo/en/books.html", "/assets/demo/kk/books-2.html", "/assets/demo/kk/books.html", "/async.html", "/auth.html", "/cheatsheet.html", "/contacts.html", "/course.html", "/csv.html", "/databases.html", "/dates.html", "/debugging.html", "/deploy.html", "/django-next.html", "/en/about.html", "/en/algorithms.html", "/en/api.html", "/en/async.html", "/en/auth.html", "/en/cheatsheet.html", "/en/contacts.html", "/en/course.html", "/en/csv.html", "/en/databases.html", "/en/dates.html", "/en/debugging.html", "/en/deploy.html", "/en/django-next.html", "/en/ent.html", "/en/env.html", "/en/exam.html", "/en/exceptions.html", "/en/fastapi.html", "/en/files.html", "/en/frameworks.html", "/en/functions.html", "/en/generators.html", "/en/git.html", "/en/glossary.html", "/en/html-css.html", "/en/idioms.html", "/en/index.html", "/en/javascript.html", "/en/json.html", "/en/lists.html", "/en/modules.html", "/en/oop.html", "/en/parser.html", "/en/playground.html", "/en/practice.html", "/en/privacy.html", "/en/progress.html", "/en/project.html", "/en/project2.html", "/en/regex.html", "/en/requests.html", "/en/setup.html", "/en/start-2.html", "/en/start-3.html", "/en/start-4.html", "/en/start-5.html", "/en/start.html", "/en/strings.html", "/en/telegram-bot.html", "/en/templates.html", "/en/terms.html", "/en/testing.html", "/en/types.html", "/en/venv.html", "/ent.html", "/env.html", "/exam.html", "/exceptions.html", "/fastapi.html", "/files.html", "/frameworks.html", "/functions.html", "/generators.html", "/git.html", "/glossary.html", "/html-css.html", "/idioms.html", "/index.html", "/javascript.html", "/json.html", "/kk/about.html", "/kk/algorithms.html", "/kk/api.html", "/kk/async.html", "/kk/auth.html", "/kk/cheatsheet.html", "/kk/contacts.html", "/kk/course.html", "/kk/csv.html", "/kk/databases.html", "/kk/dates.html", "/kk/debugging.html", "/kk/deploy.html", "/kk/django-next.html", "/kk/ent.html", "/kk/env.html", "/kk/exam.html", "/kk/exceptions.html", "/kk/fastapi.html", "/kk/files.html", "/kk/frameworks.html", "/kk/functions.html", "/kk/generators.html", "/kk/git.html", "/kk/glossary.html", "/kk/html-css.html", "/kk/idioms.html", "/kk/index.html", "/kk/javascript.html", "/kk/json.html", "/kk/lists.html", "/kk/modules.html", "/kk/oop.html", "/kk/parser.html", "/kk/playground.html", "/kk/practice.html", "/kk/privacy.html", "/kk/progress.html", "/kk/project.html", "/kk/project2.html", "/kk/regex.html", "/kk/requests.html", "/kk/setup.html", "/kk/start-2.html", "/kk/start-3.html", "/kk/start-4.html", "/kk/start-5.html", "/kk/start.html", "/kk/strings.html", "/kk/telegram-bot.html", "/kk/templates.html", "/kk/terms.html", "/kk/testing.html", "/kk/types.html", "/kk/venv.html", "/lists.html", "/modules.html", "/oop.html", "/parser.html", "/playground.html", "/practice.html", "/privacy.html", "/progress.html", "/project.html", "/project2.html", "/regex.html", "/requests.html", "/setup.html", "/start-2.html", "/start-3.html", "/start-4.html", "/start-5.html", "/start.html", "/strings.html", "/telegram-bot.html", "/templates.html", "/terms.html", "/testing.html", "/types.html", "/venv.html", "/styles.css", "/script.js", "/features.js", "/assets/i18n.js", "/assets/checker.py", "/assets/icon.svg", "/assets/icon-192.png", "/manifest.webmanifest"];
const REVISIONS = {"/": "f97a2c045e", "/kk/": "ba2a561a56", "/en/": "fafd6d9f12", "/about.html": "6efa6bd6ff", "/algorithms.html": "247816e212", "/api.html": "7d3776913d", "/assets/demo/books-2.html": "7981d9f77b", "/assets/demo/books.html": "b88aaf1a65", "/assets/demo/en/books-2.html": "7865bd4ba6", "/assets/demo/en/books.html": "588e3d358f", "/assets/demo/kk/books-2.html": "4ed797412f", "/assets/demo/kk/books.html": "74d624322c", "/async.html": "aa079039e1", "/auth.html": "3dd0595832", "/cheatsheet.html": "4580ff9f82", "/contacts.html": "dfe55fb0db", "/course.html": "0f3c2d06f2", "/csv.html": "0d0714bd3b", "/databases.html": "546a4cb83c", "/dates.html": "3eb673c611", "/debugging.html": "99a57f1fe4", "/deploy.html": "89b0c938ac", "/django-next.html": "b6917cc8f9", "/en/about.html": "6f403e5305", "/en/algorithms.html": "deda83675e", "/en/api.html": "1e9782d8c3", "/en/async.html": "f0d714eb39", "/en/auth.html": "cb0f940545", "/en/cheatsheet.html": "d1418df817", "/en/contacts.html": "d8ed438164", "/en/course.html": "3c0e765e1d", "/en/csv.html": "d6cd758935", "/en/databases.html": "7bc1134f24", "/en/dates.html": "32fdf75827", "/en/debugging.html": "94df3cef42", "/en/deploy.html": "e7f166e780", "/en/django-next.html": "66486906ef", "/en/ent.html": "1ddda03113", "/en/env.html": "006831577f", "/en/exam.html": "a119221055", "/en/exceptions.html": "6e33e75d6a", "/en/fastapi.html": "7b22510338", "/en/files.html": "59ccd75036", "/en/frameworks.html": "5ff40a5bff", "/en/functions.html": "b7fea7299c", "/en/generators.html": "7723e831ca", "/en/git.html": "da8453fee1", "/en/glossary.html": "e82a96732e", "/en/html-css.html": "1b5a44b30a", "/en/idioms.html": "35e838fc28", "/en/index.html": "fafd6d9f12", "/en/javascript.html": "2079308d3b", "/en/json.html": "72101b095a", "/en/lists.html": "2fb4f8c2fc", "/en/modules.html": "c205b3f77e", "/en/oop.html": "aaa146a57a", "/en/parser.html": "74ce39f3ba", "/en/playground.html": "d21dd1eade", "/en/practice.html": "7db44dc77c", "/en/privacy.html": "96b69e1d21", "/en/progress.html": "9cb82778bb", "/en/project.html": "acea4c881d", "/en/project2.html": "21d9272579", "/en/regex.html": "893819565e", "/en/requests.html": "5dc3f571eb", "/en/setup.html": "f1e556bc8b", "/en/start-2.html": "97f4f8541d", "/en/start-3.html": "0c8a9cfea5", "/en/start-4.html": "f0147891f7", "/en/start-5.html": "9ceee69476", "/en/start.html": "dcb6d877b1", "/en/strings.html": "5ab662e76f", "/en/telegram-bot.html": "040aefb856", "/en/templates.html": "5c766148c7", "/en/terms.html": "ba462a8cb8", "/en/testing.html": "d785f4343b", "/en/types.html": "62836c5548", "/en/venv.html": "dffb0c8023", "/ent.html": "0e34e322c9", "/env.html": "05aeb25a73", "/exam.html": "38dae09e01", "/exceptions.html": "997aa557f0", "/fastapi.html": "0a7a841183", "/files.html": "4058e9427b", "/frameworks.html": "19e8c71042", "/functions.html": "b8a646b52b", "/generators.html": "f32e1468b6", "/git.html": "0e8c179319", "/glossary.html": "50539d6502", "/html-css.html": "624f9b9c33", "/idioms.html": "96d8861107", "/index.html": "f97a2c045e", "/javascript.html": "c10aece2dd", "/json.html": "06676ce450", "/kk/about.html": "360db87a20", "/kk/algorithms.html": "a826796966", "/kk/api.html": "d883286af7", "/kk/async.html": "e61cfa0064", "/kk/auth.html": "d6459e43e0", "/kk/cheatsheet.html": "2cd8085569", "/kk/contacts.html": "80eb57f270", "/kk/course.html": "b02e49bf0c", "/kk/csv.html": "cbd4379748", "/kk/databases.html": "19dc7128f5", "/kk/dates.html": "13ef384e45", "/kk/debugging.html": "017508f6b2", "/kk/deploy.html": "12d5416bf0", "/kk/django-next.html": "398787ff7f", "/kk/ent.html": "a1442dac3c", "/kk/env.html": "1dddb56469", "/kk/exam.html": "c45f0cbaa4", "/kk/exceptions.html": "14bb847139", "/kk/fastapi.html": "dcc61fb66e", "/kk/files.html": "35898c5c36", "/kk/frameworks.html": "059af97831", "/kk/functions.html": "f875cfedb3", "/kk/generators.html": "9a0cb2466a", "/kk/git.html": "2bf4b71066", "/kk/glossary.html": "f484763b33", "/kk/html-css.html": "00147f32c7", "/kk/idioms.html": "38ab0bfcc6", "/kk/index.html": "ba2a561a56", "/kk/javascript.html": "3311f7e208", "/kk/json.html": "000910d07f", "/kk/lists.html": "f5c8a30ee3", "/kk/modules.html": "50683c8136", "/kk/oop.html": "77e9533c28", "/kk/parser.html": "284bb402d7", "/kk/playground.html": "d899869973", "/kk/practice.html": "188552f488", "/kk/privacy.html": "404959fa65", "/kk/progress.html": "7d980035f3", "/kk/project.html": "beaec9ff3f", "/kk/project2.html": "43fea13270", "/kk/regex.html": "262e2e97c7", "/kk/requests.html": "737d900533", "/kk/setup.html": "17b54460ee", "/kk/start-2.html": "afeb7bfef5", "/kk/start-3.html": "05c6c074d9", "/kk/start-4.html": "6718c2fb31", "/kk/start-5.html": "363d26effe", "/kk/start.html": "08a88ed80d", "/kk/strings.html": "ac16f22f20", "/kk/telegram-bot.html": "635f12c2a0", "/kk/templates.html": "1be325c811", "/kk/terms.html": "5b23c793e2", "/kk/testing.html": "ded047a302", "/kk/types.html": "bcc4c3ae9f", "/kk/venv.html": "7d170876e0", "/lists.html": "e0438735de", "/modules.html": "e32356003b", "/oop.html": "cf50355e38", "/parser.html": "ea52270133", "/playground.html": "65302727df", "/practice.html": "c229e45cc9", "/privacy.html": "0bcd44c66e", "/progress.html": "99f4f543dc", "/project.html": "bdc8cce87b", "/project2.html": "5ad1b243fe", "/regex.html": "2647ef71af", "/requests.html": "dd940d83a3", "/setup.html": "23e0669816", "/start-2.html": "b471d57947", "/start-3.html": "76d39e1617", "/start-4.html": "309bf15104", "/start-5.html": "779a4b1380", "/start.html": "4f86d7976b", "/strings.html": "9bf905f424", "/telegram-bot.html": "9f3bea568c", "/templates.html": "9c5eb6c7cb", "/terms.html": "d646056cd4", "/testing.html": "112a2e3d47", "/types.html": "a7a9d3124d", "/venv.html": "884218816f", "/styles.css": "99afd0fb7d", "/script.js": "9cbf125412", "/features.js": "e3fe9a2554", "/assets/i18n.js": "e8b90b01a2", "/assets/checker.py": "6e2c57d614", "/assets/icon.svg": "0073e0c0d7", "/assets/icon-192.png": "8b5a25f526", "/manifest.webmanifest": "e6e50635a4"};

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
