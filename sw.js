/* Service worker PyWeb Guide: офлайн и быстрые повторные визиты.
   VERSION, SHELL, PAGES и REVISIONS вписывает tools/build_sw.py по содержимому файлов сайта: любая правка
   меняет версию, новый worker ставится, а кэш прошлой версии удаляется. Руками не править. */
const VERSION = "pyweb-ebad47852b";
// Оболочка сайта и лёгкие страницы каждого языка. Тяжёлые уроки и служебные страницы сохраняются
// при первом открытии: так первый визит не тянет весь курс на трёх языках
const SHELL = ["/styles.css", "/script.js", "/features.js", "/assets/icon.svg", "/assets/icon-192.png", "/manifest.webmanifest"];
const PAGES = {"ru": ["/", "/api.html", "/auth.html", "/cheatsheet.html", "/csv.html", "/dates.html", "/deploy.html", "/exam.html", "/exceptions.html", "/files.html", "/functions.html", "/generators.html", "/git.html", "/json.html", "/playground.html", "/progress.html", "/project2.html", "/setup.html", "/templates.html", "/testing.html", "/types.html"], "kk": ["/assets/i18n.js", "/kk/", "/kk/api.html", "/kk/auth.html", "/kk/cheatsheet.html", "/kk/csv.html", "/kk/dates.html", "/kk/deploy.html", "/kk/exam.html", "/kk/exceptions.html", "/kk/files.html", "/kk/functions.html", "/kk/generators.html", "/kk/git.html", "/kk/json.html", "/kk/playground.html", "/kk/progress.html", "/kk/project2.html", "/kk/setup.html", "/kk/templates.html", "/kk/testing.html", "/kk/types.html"], "en": ["/assets/i18n.js", "/en/", "/en/api.html", "/en/auth.html", "/en/cheatsheet.html", "/en/csv.html", "/en/dates.html", "/en/deploy.html", "/en/exam.html", "/en/exceptions.html", "/en/files.html", "/en/functions.html", "/en/generators.html", "/en/git.html", "/en/json.html", "/en/playground.html", "/en/progress.html", "/en/project2.html", "/en/setup.html", "/en/templates.html", "/en/testing.html", "/en/types.html"]};
const REVISIONS = {"/styles.css": "170f0c5450", "/script.js": "6f0fce5ddc", "/features.js": "e38b25fbfc", "/assets/icon.svg": "0073e0c0d7", "/assets/icon-192.png": "8b5a25f526", "/manifest.webmanifest": "c3e95473a3", "/": "d8f66ba576", "/api.html": "7c1f86c8fd", "/auth.html": "56c103ca17", "/cheatsheet.html": "a3b55ffed2", "/csv.html": "0d0714bd3b", "/dates.html": "3eb673c611", "/deploy.html": "02211932a8", "/exam.html": "2471e69ced", "/exceptions.html": "997aa557f0", "/files.html": "4058e9427b", "/functions.html": "b8a646b52b", "/generators.html": "f32e1468b6", "/git.html": "e58058ea4e", "/json.html": "06676ce450", "/playground.html": "7118710a3f", "/progress.html": "a1d142797b", "/project2.html": "cec2d9b84f", "/setup.html": "8ae1867440", "/templates.html": "8c0dac2231", "/testing.html": "1583814901", "/types.html": "a7a9d3124d", "/assets/i18n.js": "44253568e2", "/kk/": "1b9cf5451d", "/kk/api.html": "a5cedaf256", "/kk/auth.html": "2dec7adc41", "/kk/cheatsheet.html": "c7013d1174", "/kk/csv.html": "c865336576", "/kk/dates.html": "bf4f5d70ee", "/kk/deploy.html": "fc1d33349e", "/kk/exam.html": "47ebeb5ab9", "/kk/exceptions.html": "3a63275f78", "/kk/files.html": "8c68c1f62d", "/kk/functions.html": "1d962c9a9c", "/kk/generators.html": "49c923374d", "/kk/git.html": "4ccaad7d9e", "/kk/json.html": "1f3d0b4cb8", "/kk/playground.html": "d33c65a461", "/kk/progress.html": "118f544046", "/kk/project2.html": "268a686ec1", "/kk/setup.html": "8a001da2a9", "/kk/templates.html": "daeb293840", "/kk/testing.html": "1262c89bd2", "/kk/types.html": "92f9c55df1", "/en/": "b87569bf77", "/en/api.html": "4a6a1b531f", "/en/auth.html": "85026d27b2", "/en/cheatsheet.html": "3efbd00bc1", "/en/csv.html": "c203401afd", "/en/dates.html": "e0c560f302", "/en/deploy.html": "912a525561", "/en/exam.html": "9c7da816e1", "/en/exceptions.html": "d74eb6c1e3", "/en/files.html": "5a3b2c1203", "/en/functions.html": "a9deb943eb", "/en/generators.html": "de01a19f6e", "/en/git.html": "f7776ba945", "/en/json.html": "b41733000f", "/en/playground.html": "6c2c038669", "/en/progress.html": "9f4c22cbe7", "/en/project2.html": "51a86daea3", "/en/setup.html": "c204ae1a32", "/en/templates.html": "625d4d225b", "/en/testing.html": "9092ea8db6", "/en/types.html": "3460302068"};

const SITE_CACHE = "site-" + VERSION;
// Открытые страницы, картинки и шрифты. Кэш не зависит от версии сайта: после обновления
// уже открытые уроки по-прежнему работают без сети
const VISITED_CACHE = "visited-v1";
// Pyodide и колёса Flask лежат по адресам с номером версии и не меняются: им отдельный кэш без версии сайта.
// Адреса — как в features.js (PYODIDE_MIRRORS): jsDelivr, его второй адрес и копия на самом сайте
const RUNTIME_CACHE = "python-runtime-v1";
const PYTHON_HOSTS = ["cdn.jsdelivr.net", "fastly.jsdelivr.net"];
// На jsDelivr навсегда кэшируется только Pyodide (адрес с номером версии), а не всё подряд с этого CDN
const PYTHON_CDN_PATHS = /^\/pyodide\/v[\d.]+\//;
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
  if (data.type !== "precache" || !Object.prototype.hasOwnProperty.call(PAGES, data.lang)) return;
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
                // Копия есть и в старом кэше, и среди открытых — остаётся более свежая (по заголовку Date)
                return Promise.all([current.match(request), visited.match(request), cache.match(request)]).then(function (hits) {
                  const old = hits[2];
                  if (hits[0] || !old || (hits[1] && dateOf(hits[1]) >= dateOf(old))) return null;
                  return visited.put(request, old);
                });
              }));
            });
          }).then(function () { return caches.delete(key); });
        }));
      });
    }).then(function () { return self.clients.claim(); })
  );
});

function dateOf(response) {
  return Date.parse(response.headers.get("Date")) || 0;
}

// Сначала кэш этой версии, потом открытые раньше. /kk/ и /kk/index.html — одна страница, и свежая копия
// из кэша версии важнее старой из открытых: оба адреса ищутся сначала в SITE_CACHE, потом в VISITED_CACHE
function fromCache(request) {
  const path = new URL(request.url).pathname;
  const twin = /\/$/.test(path) ? path + "index.html" : /\/index\.html$/.test(path) ? path.slice(0, -"index.html".length) : null;
  const keys = twin ? [request, twin] : [request];
  function firstHit(name) {
    return caches.open(name).then(function (cache) {
      return keys.reduce(function (found, key) {
        return found.then(function (hit) { return hit || cache.match(key, { ignoreSearch: true }); });
      }, Promise.resolve(undefined));
    });
  }
  return firstHit(SITE_CACHE).then(function (hit) { return hit || firstHit(VISITED_CACHE); });
}

// Сайт статический: ?utm_… и другие параметры не меняют страницу. Храним одну копию на адрес без параметров
// и после записи убираем прежние (в том числе с параметрами): иначе поиск с ignoreSearch находил бы
// первую, самую старую из них. Сначала новая копия целиком (put заменяет запись, только когда тело дочитано):
// оборвись загрузка — прежняя страница останется в кэше
function remember(request, response, event) {
  if (response.ok) {
    const copy = response.clone();
    const url = new URL(request.url);
    const key = url.origin + url.pathname;
    const saving = caches.open(VISITED_CACHE).then(function (cache) {
      return cache.put(key, copy).then(function () {
        return cache.keys(key, { ignoreSearch: true });
      }).then(function (requests) {
        return Promise.all(requests.filter(function (old) { return old.url !== key; }).map(function (old) { return cache.delete(old); }));
      });
    }).catch(function (error) { console.warn("PyWeb Guide: страница не сохранена для работы без сети", error); });
    // Картинки и медленные страницы отдаются из кэша сразу, и к приходу свежей копии событие уже завершено:
    // тогда waitUntil недоступен, а запись просто идёт своим ходом
    if (event) {
      try { event.waitUntil(saving); } catch (error) { /* событие уже завершено */ }
    }
  }
  return response;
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
  if ((PYTHON_HOSTS.indexOf(url.hostname) !== -1 && PYTHON_CDN_PATHS.test(url.pathname)) || (url.origin === self.location.origin && PYTHON_PATHS.test(url.pathname))) {
    // importScripts в потоке Python просит pyodide.js без CORS: такой ответ «непрозрачный», его нельзя
    // ни проверить, ни сохранить, и без сети Python не запускался бы. Просим тот же адрес с CORS
    const wanted = request.mode === "no-cors" ? new Request(request.url, { mode: "cors", credentials: "omit" }) : request;
    event.respondWith(caches.open(RUNTIME_CACHE).then(function (cache) {
      return cache.match(request).then(function (hit) {
        return hit || fetch(wanted).then(function (response) {
          // pyodide.asm.wasm — около 9 МБ: без waitUntil браузер может остановить worker, не дописав файл в кэш,
          // и тогда без сети Python не запустится, хотя кнопка сказала «Готово»
          if (response.ok) {
            event.waitUntil(cache.put(request, response.clone()).catch(function (error) {
              console.warn("PyWeb Guide: файл Python не сохранён для работы без сети: " + request.url, error);
            }));
          }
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
        return remember(request, response, event);
      }).catch(function () {
        return fromCache(request).then(function (hit) { return hit || Response.error(); });
      }));
      return;
    }
    // Страница: сеть, но если она молчит дольше 3 секунд, а копия страницы уже есть — показываем копию.
    // Свежий ответ всё равно сохранится в кэш и откроется в следующий раз
    const network = fetch(request).then(function (response) {
      return remember(request, response, event);
    });
    const cached = function () { return fromCache(request); };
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
  event.respondWith(fromCache(request).then(function (hit) {
    const network = fetch(request).then(function (response) {
      return remember(request, response, event);
    }).catch(function () { return hit || Response.error(); });
    return hit || network;
  }));
});
