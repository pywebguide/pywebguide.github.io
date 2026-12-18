/* Service worker PyWeb Guide: офлайн и быстрые повторные визиты.
   VERSION, SHELL, PAGES и REVISIONS вписывает tools/build_sw.py по содержимому файлов сайта: любая правка
   меняет версию, новый worker ставится, а кэш прошлой версии удаляется. Руками не править. */
const VERSION = "pyweb-b324fba3c3";
// Оболочка сайта и лёгкие страницы каждого языка. Тяжёлые уроки и служебные страницы сохраняются
// при первом открытии: так первый визит не тянет весь курс на трёх языках
const SHELL = ["/styles.css", "/script.js", "/features.js", "/assets/icon.svg", "/assets/icon-192.png", "/manifest.webmanifest"];
const PAGES = {"ru": ["/", "/api.html", "/auth.html", "/cheatsheet.html", "/csv.html", "/dates.html", "/deploy.html", "/exam.html", "/exceptions.html", "/files.html", "/functions.html", "/generators.html", "/git.html", "/json.html", "/playground.html", "/progress.html", "/project2.html", "/setup.html", "/templates.html", "/testing.html", "/types.html"], "kk": ["/assets/i18n.js", "/kk/", "/kk/api.html", "/kk/auth.html", "/kk/cheatsheet.html", "/kk/csv.html", "/kk/dates.html", "/kk/deploy.html", "/kk/exam.html", "/kk/exceptions.html", "/kk/files.html", "/kk/functions.html", "/kk/generators.html", "/kk/git.html", "/kk/json.html", "/kk/playground.html", "/kk/progress.html", "/kk/project2.html", "/kk/setup.html", "/kk/templates.html", "/kk/testing.html", "/kk/types.html"], "en": ["/assets/i18n.js", "/en/", "/en/api.html", "/en/auth.html", "/en/cheatsheet.html", "/en/csv.html", "/en/dates.html", "/en/deploy.html", "/en/exam.html", "/en/exceptions.html", "/en/files.html", "/en/functions.html", "/en/generators.html", "/en/git.html", "/en/json.html", "/en/playground.html", "/en/progress.html", "/en/project2.html", "/en/setup.html", "/en/templates.html", "/en/testing.html", "/en/types.html"]};
const REVISIONS = {"/styles.css": "32a3f8e7ba", "/script.js": "37d32c42c1", "/features.js": "c8171ba346", "/assets/icon.svg": "0073e0c0d7", "/assets/icon-192.png": "8b5a25f526", "/manifest.webmanifest": "e6e50635a4", "/": "3b7404a1ba", "/api.html": "8f606a85af", "/auth.html": "b289a4e07e", "/cheatsheet.html": "0bb9e50803", "/csv.html": "be32eb2c74", "/dates.html": "982d6c8ddc", "/deploy.html": "096ef70d85", "/exam.html": "3c057f1b9b", "/exceptions.html": "86e7f76ccc", "/files.html": "65b6922a6f", "/functions.html": "404efd4e7a", "/generators.html": "e1d35423ee", "/git.html": "bfe7f08224", "/json.html": "556da8a836", "/playground.html": "08d87a76e5", "/progress.html": "8127409023", "/project2.html": "479284415d", "/setup.html": "bfb70d01aa", "/templates.html": "7cc9ed7114", "/testing.html": "40fbea6074", "/types.html": "bbe71a4a8a", "/assets/i18n.js": "6ccb458cee", "/kk/": "629dd29150", "/kk/api.html": "472773d756", "/kk/auth.html": "7b9c851c17", "/kk/cheatsheet.html": "4a033dd43a", "/kk/csv.html": "af227131ee", "/kk/dates.html": "86d25ad27e", "/kk/deploy.html": "27d5647f90", "/kk/exam.html": "7788ac68cf", "/kk/exceptions.html": "38adc69168", "/kk/files.html": "87e2c9c768", "/kk/functions.html": "5c68eac9f0", "/kk/generators.html": "b79663eab5", "/kk/git.html": "d0a02864b1", "/kk/json.html": "57c3f4d93f", "/kk/playground.html": "3e2b06ffdb", "/kk/progress.html": "280b290ff1", "/kk/project2.html": "f667129eeb", "/kk/setup.html": "aac96e897c", "/kk/templates.html": "2782dc3a9f", "/kk/testing.html": "3af2125dc2", "/kk/types.html": "088ba4c078", "/en/": "12c7e0a5f2", "/en/api.html": "e8f3e9f00b", "/en/auth.html": "71dbe3795c", "/en/cheatsheet.html": "3bd8e68145", "/en/csv.html": "0baecbf9c1", "/en/dates.html": "6eab02bea9", "/en/deploy.html": "8d8cd98a0e", "/en/exam.html": "f1ff9a90e2", "/en/exceptions.html": "87bdb0d0f7", "/en/files.html": "eaccf76d6c", "/en/functions.html": "327e16bc33", "/en/generators.html": "575a55790d", "/en/git.html": "ff54bb2701", "/en/json.html": "6066073c33", "/en/playground.html": "e48118c3ef", "/en/progress.html": "032fff1572", "/en/project2.html": "402bdb322b", "/en/setup.html": "a6902a3259", "/en/templates.html": "9aa43285bc", "/en/testing.html": "9f3ad0c518", "/en/types.html": "8ce2213441"};

const SITE_CACHE = "site-" + VERSION;
// Открытые страницы, картинки и шрифты. Кэш не зависит от версии сайта: после обновления
// уже открытые уроки по-прежнему работают без сети
const VISITED_CACHE = "visited-v1";
// Pyodide и колёса Flask лежат по адресам с номером версии и не меняются: им отдельный кэш без версии сайта.
// Адреса — как в features.js (PYODIDE_MIRRORS): jsDelivr, его второй адрес и копия на самом сайте
const RUNTIME_CACHE = "python-runtime-v1";
const PYTHON_HOSTS = ["cdn.jsdelivr.net", "fastly.jsdelivr.net"];
const PYTHON_PATHS = /^\/assets\/(?:pyodide|wheels)\//;

// Экономия трафика или медленная сеть (2G): страницы заранее не качаем, только стили, скрипты и иконки.
// Страницы попадут в кэш, когда ученик их откроет
function lowData() {
  const connection = self.navigator && self.navigator.connection;
  return Boolean(connection && (connection.saveData || /2g/.test(connection.effectiveType || "")));
}

// Под этим адресом в кэше лежат хеши сохранённых в нём файлов. На сайте такого файла нет
const REVISIONS_KEY = "/sw-revisions.json";

// Язык по адресу: /kk/… и /en/… — казахский и английский, остальное — русский
function langOf(url) {
  const first = new URL(url, self.location.origin).pathname.split("/")[1];
  return first === "kk" || first === "en" ? first : "ru";
}

function isPage(url) {
  return /(\.html|\/)$/.test(url);
}

function previousCache() {
  return caches.keys().then(function (keys) {
    const old = keys.filter(function (key) { return key.indexOf("site-") === 0 && key !== SITE_CACHE; });
    return old.length ? caches.open(old[old.length - 1]) : null;
  });
}

function readRevisions(cache) {
  if (!cache) return Promise.resolve({});
  return cache.match(REVISIONS_KEY).then(function (hit) { return hit ? hit.json() : {}; });
}

function saveRevisions(cache, saved) {
  return readRevisions(cache).then(function (all) {
    Object.keys(saved).forEach(function (url) { all[url] = saved[url]; });
    return cache.put(REVISIONS_KEY, new Response(JSON.stringify(all), { headers: { "Content-Type": "application/json" } }));
  });
}

// Установка и сообщения от страниц пишут в один кэш и один список хешей — по очереди
let queue = Promise.resolve();
function serial(task) {
  queue = queue.then(task, task);
  return queue;
}

// Оболочка и страницы этих языков; при экономии трафика — без страниц
function wanted(langs) {
  const urls = SHELL.slice();
  langs.forEach(function (lang) {
    (PAGES[lang] || []).forEach(function (url) { if (urls.indexOf(url) === -1) urls.push(url); });
  });
  return lowData() ? urls.filter(function (url) { return !isPage(url); }) : urls;
}

// По одному адресу, а не cache.addAll: addAll отклоняется целиком при любом сбое (404 после переименования,
// 502 от GitHub, обрыв сети), и тогда worker не ставится, а офлайна нет совсем. Что не сохранилось,
// попадёт в кэш при первом открытии (обработчик fetch ниже) или при следующем сообщении «precache»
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

// Сохраняет адреса в кэш этой версии. Файл не изменился с прошлой версии (тот же хеш в REVISIONS) —
// переносим копию из старого кэша, иначе качаем заново. Возвращает хеши сохранённого
function fill(cache, urls, old, oldRevisions) {
  const download = [];
  return Promise.all(urls.map(function (url) {
    if (!old || !oldRevisions[url] || oldRevisions[url] !== REVISIONS[url]) { download.push(url); return null; }
    return old.match(url).then(function (hit) {
      if (hit) return cache.put(url, hit);
      download.push(url);
      return null;
    });
  })).then(function () { return precache(cache, download); }).then(function (failed) {
    // Не скачалось — оставляем копию прошлой версии, если она есть: старый кэш удалится при активации,
    // а без сети лучше открыть прежнюю страницу, чем «Нет сети». Хеш такой копии не записываем,
    // и следующее обновление скачает файл заново
    return Promise.all(failed.map(function (url) {
      return old && old.match(url).then(function (hit) { if (hit) return cache.put(url, hit); });
    })).then(function () {
      const saved = {};
      urls.forEach(function (url) { if (failed.indexOf(url) === -1) saved[url] = REVISIONS[url]; });
      return saved;
    });
  });
}

// Страницу, на которой ученик был при установке, worker ещё не видел: сохраняем и её.
// Без cache: "reload" — её только что скачали, копия берётся из HTTP-кэша браузера
function rememberOpen(windows) {
  if (lowData()) return null;
  return caches.open(VISITED_CACHE).then(function (visited) {
    return Promise.all(windows.map(function (client) {
      const url = new URL(client.url);
      if (url.origin !== self.location.origin || REVISIONS[url.pathname]) return null;
      return visited.match(url.pathname).then(function (hit) {
        return hit || fetch(url.pathname).then(function (response) {
          if (response.ok) return visited.put(url.pathname, response);
        }).catch(function () {});
      });
    }));
  });
}

self.addEventListener("install", function (event) {
  event.waitUntil(serial(function () {
    return Promise.all([caches.open(SITE_CACHE), previousCache(), self.clients.matchAll({ type: "window", includeUncontrolled: true })]).then(function (all) {
      const cache = all[0];
      const old = all[1];
      const windows = all[2];
      return readRevisions(old).then(function (oldRevisions) {
        // Языки открытых вкладок (worker ещё не управляет ими, но видит адреса), а после обновления сайта —
        // и языки, страницы которых уже лежали в кэше: их обновляем, а не теряем
        const langs = windows.map(function (client) { return langOf(client.url); });
        Object.keys(oldRevisions).forEach(function (url) {
          if (isPage(url) && (PAGES[langOf(url)] || []).indexOf(url) !== -1) langs.push(langOf(url));
        });
        return fill(cache, wanted(langs.length ? langs : ["ru"]), old, oldRevisions);
      }).then(function (saved) {
        return saveRevisions(cache, saved);
      }).then(function () { return rememberOpen(windows); });
    });
  }).then(function () { return self.skipWaiting(); }));
});

// Страница сообщает свой язык (script.js): после смены языка сохраняются страницы этого языка,
// а заодно то, что не пришло при установке. Уже сохранённое не скачивается заново
self.addEventListener("message", function (event) {
  const data = event.data || {};
  if (data.type !== "precache" || !PAGES[data.lang]) return;
  event.waitUntil(serial(function () {
    return caches.open(SITE_CACHE).then(function (cache) {
      return readRevisions(cache).then(function (have) {
        const missing = wanted([data.lang]).filter(function (url) { return have[url] !== REVISIONS[url]; });
        if (!missing.length) return null;
        return fill(cache, missing, null, {}).then(function (saved) { return saveRevisions(cache, saved); });
      });
    });
  }));
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      const old = keys.filter(function (key) { return key.indexOf("site-") === 0 && key !== SITE_CACHE; });
      return Promise.all([caches.open(VISITED_CACHE), caches.open(SITE_CACHE)]).then(function (both) {
        const visited = both[0];
        const current = both[1];
        return Promise.all(old.map(function (key) {
          // Кэш прошлой версии не выбрасываем целиком: то, чего нет ни в новом кэше, ни среди открытых,
          // переносим в visited. Раньше в нём лежали все страницы сайта на трёх языках, и без переноса
          // ученик потерял бы их без сети
          return caches.open(key).then(function (cache) {
            return cache.keys().then(function (requests) {
              return Promise.all(requests.map(function (request) {
                if (new URL(request.url).pathname === REVISIONS_KEY) return null;
                return Promise.all([current.match(request), visited.match(request)]).then(function (hits) {
                  return hits[0] || hits[1] || cache.match(request).then(function (response) { return response && visited.put(request, response); });
                });
              }));
            });
          }).then(function () { return caches.delete(key); });
        }));
      });
    }).then(function () { return self.clients.claim(); })
  );
});

// Сначала кэш этой версии, потом открытые раньше. /kk/ и /kk/index.html — одна страница
function fromCache(request) {
  const path = new URL(request.url).pathname;
  const twin = /\/$/.test(path) ? path + "index.html" : /\/index\.html$/.test(path) ? path.slice(0, -"index.html".length) : null;
  function lookup(key) {
    return caches.open(SITE_CACHE).then(function (cache) { return cache.match(key, { ignoreSearch: true }); }).then(function (hit) {
      return hit || caches.open(VISITED_CACHE).then(function (cache) { return cache.match(key, { ignoreSearch: true }); });
    });
  }
  return lookup(request).then(function (hit) { return hit || (twin ? lookup(twin) : undefined); });
}

function remember(request, response) {
  if (response.ok) {
    const copy = response.clone();
    caches.open(VISITED_CACHE).then(function (cache) { cache.put(request, copy); });
  }
  return response;
}

// Сеть молчит дольше этого — показываем копию из кэша, если она есть
const SLOW_MS = 3000;

/* Сначала сеть, чтобы новая страница не получила старый скрипт. Но если сеть молчит дольше SLOW_MS
   («интернет есть, но не грузит») или сервер ответил ошибкой 5xx, а копия уже есть — отдаём копию.
   Раньше так работали только страницы, а styles.css и скрипты ждали сеть без срока: страница из кэша
   открывалась через 3 секунды, но оставалась белым листом без стилей, пока браузер не сдастся (минуты).
   Свежий ответ всё равно сохраняется в кэш (waitUntil держит worker, пока он не придёт) */
function networkFirst(event, fallback) {
  const request = event.request;
  const network = fetch(request).then(function (response) {
    return remember(request, response);
  });
  event.waitUntil(network.catch(function () {}));
  const fromNetwork = network.then(function (response) {
    if (response.status < 500) return response;
    return fromCache(request).then(function (hit) { return hit || response; });
  }, function () {
    return fromCache(request).then(function (hit) { return hit || fallback(); });
  });
  let timer = 0;
  const slow = new Promise(function (resolve) {
    timer = setTimeout(function () {
      fromCache(request).then(function (hit) { if (hit) resolve(hit); });
    }, SLOW_MS);
  });
  return Promise.race([fromNetwork, slow]).then(function (response) {
    clearTimeout(timer);
    return response;
  });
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

  // Страницы, скрипты, стили и данные: сначала сеть, без сети или при долгом молчании — копия из кэша.
  // Страница без копии — «Нет сети» на языке адреса
  if (request.mode === "navigate") {
    event.respondWith(networkFirst(event, function () { return offlinePage(request.url); }));
    return;
  }
  if (["script", "style", "manifest", "worker"].indexOf(request.destination) !== -1 || /\.(js|css|py|json|webmanifest)$/.test(url.pathname)) {
    event.respondWith(networkFirst(event, function () { return Response.error(); }));
    return;
  }

  // Шрифты и картинки: из кэша сразу, в фоне обновляем копию
  event.respondWith(fromCache(request).then(function (hit) {
    const network = fetch(request).then(function (response) {
      return remember(request, response);
    }).catch(function () { return hit || Response.error(); });
    return hit || network;
  }));
});
