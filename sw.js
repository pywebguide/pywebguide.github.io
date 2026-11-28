/* Service worker PyWeb Guide: офлайн и быстрые повторные визиты.
   VERSION, SHELL и PAGES вписывает tools/build_sw.py по содержимому файлов сайта: любая правка
   меняет версию, новый worker ставится, а кэш прошлой версии удаляется. Руками не править. */
const VERSION = "pyweb-0d34d40e16";
// Оболочка сайта и лёгкие страницы каждого языка. Тяжёлые уроки (больше 50 КБ) и служебные страницы
// сохраняются при первом открытии: так первый визит не тянет все 81 страницу на трёх языках
const SHELL = ["/styles.css", "/script.js", "/features.js", "/assets/icon.svg", "/manifest.webmanifest"];
const PAGES = {"ru": ["/", "/about.html", "/api.html", "/auth.html", "/cheatsheet.html", "/course.html", "/databases.html", "/deploy.html", "/exam.html", "/frameworks.html", "/git.html", "/glossary.html", "/playground.html", "/progress.html", "/project2.html", "/setup.html", "/templates.html", "/testing.html"], "kk": ["/assets/i18n.js", "/kk/", "/kk/about.html", "/kk/api.html", "/kk/auth.html", "/kk/cheatsheet.html", "/kk/course.html", "/kk/databases.html", "/kk/deploy.html", "/kk/exam.html", "/kk/frameworks.html", "/kk/git.html", "/kk/glossary.html", "/kk/playground.html", "/kk/progress.html", "/kk/project2.html", "/kk/setup.html", "/kk/templates.html", "/kk/testing.html"], "en": ["/assets/i18n.js", "/en/", "/en/about.html", "/en/api.html", "/en/auth.html", "/en/cheatsheet.html", "/en/course.html", "/en/databases.html", "/en/deploy.html", "/en/exam.html", "/en/frameworks.html", "/en/git.html", "/en/glossary.html", "/en/playground.html", "/en/progress.html", "/en/project2.html", "/en/setup.html", "/en/templates.html", "/en/testing.html"]};

const SITE_CACHE = "site-" + VERSION;
// Открытые страницы, картинки и шрифты. Кэш не зависит от версии сайта: после обновления
// уже открытые уроки по-прежнему работают без сети
const VISITED_CACHE = "visited-v1";
// Pyodide и пакеты с PyPI лежат по адресам с номером версии и не меняются: им отдельный кэш без версии сайта
const RUNTIME_CACHE = "python-runtime-v1";
const PYTHON_HOSTS = ["cdn.jsdelivr.net", "files.pythonhosted.org", "pypi.org"];

function langOf(url) {
  const first = new URL(url).pathname.split("/")[1];
  return PAGES[first] ? first : "ru";
}

// По одному адресу, а не cache.addAll: addAll отклоняется целиком при любом сбое (404 после переименования,
// 502 от GitHub, обрыв сети), и тогда worker не ставится, а офлайна нет совсем. Что не сохранилось,
// попадёт в кэш при первом открытии (обработчик fetch ниже) или при следующем сообщении «precache»
function precache(cache, urls) {
  return Promise.allSettled(urls.map(function (url) { return cache.add(url); })).then(function (results) {
    const failed = urls.filter(function (url, i) { return results[i].status === "rejected"; });
    if (failed.length) {
      console.warn("PyWeb Guide: не сохранено для работы без сети (" + failed.length + " из " + urls.length + "): " + failed.join(" "));
    }
    return failed;
  });
}

// Оболочка и страницы языка; уже сохранённое не скачивается заново
function precacheLang(lang) {
  const urls = SHELL.concat(PAGES[lang] || []);
  return caches.open(SITE_CACHE).then(function (cache) {
    return Promise.all(urls.map(function (url) { return cache.match(url); })).then(function (hits) {
      const missing = urls.filter(function (url, i) { return !hits[i]; });
      return missing.length ? precache(cache, missing) : [];
    });
  });
}

self.addEventListener("install", function (event) {
  // Язык — по открытым вкладкам сайта: worker ещё не управляет ими, но видит их адреса
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(function (windows) {
      const langs = windows.map(function (client) { return langOf(client.url); });
      return Promise.all((langs.length ? langs : ["ru"]).filter(function (lang, i, all) {
        return all.indexOf(lang) === i;
      }).map(precacheLang));
    }).then(function () { return self.skipWaiting(); })
  );
});

// Страница сообщает свой язык (script.js): после смены языка сохраняются страницы этого языка,
// а заодно то, что не пришло при установке
self.addEventListener("message", function (event) {
  const data = event.data || {};
  if (data.type === "precache" && PAGES[data.lang]) event.waitUntil(precacheLang(data.lang));
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      const old = keys.filter(function (key) { return key.indexOf("site-") === 0 && key !== SITE_CACHE; });
      return caches.open(VISITED_CACHE).then(function (visited) {
        return Promise.all(old.map(function (key) {
          // Кэш прошлой версии не выбрасываем целиком: то, чего нет среди открытых, переносим туда.
          // Раньше в нём лежали все страницы сайта, и без переноса ученик потерял бы их без сети
          return caches.open(key).then(function (cache) {
            return cache.keys().then(function (requests) {
              return Promise.all(requests.map(function (request) {
                return visited.match(request).then(function (hit) {
                  return hit || cache.match(request).then(function (response) { return response && visited.put(request, response); });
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
    event.respondWith(fetch(request).then(function (response) {
      return remember(request, response);
    }).catch(function () {
      return fromCache(request).then(function (hit) { return hit || (request.mode === "navigate" ? offlinePage(request.url) : Response.error()); });
    }));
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
