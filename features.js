/* Дополнения курса: меню «Ещё», поиск, оглавление, запуск Python, задачи, схема запроса, прогресс, экзамен */
(function () {
  "use strict";

  // Без assets/i18n.js (русские страницы) строка остаётся русской, но числа {n} подставляются
  const t = window.pywebT || function (text, vars) {
    return vars ? text.replace(/\{(\w+)\}/g, function (match, key) { return key in vars ? String(vars[key]) : match; }) : text;
  };
  // Корень сайта (здесь лежит features.js): страницы на казахском и английском находятся в kk/ и en/
  const ROOT = document.currentScript ? new URL(".", document.currentScript.src).href : "";
  const LANG = window.pywebLang || "ru";

  // Python в браузере (Pyodide 0.29.0): адреса пробуются по очереди. В школьных и офисных сетях jsDelivr
  // бывает закрыт, поэтому последний адрес — копия на самом сайте (assets/pyodide/)
  const PYODIDE_MIRRORS = [
    "https://cdn.jsdelivr.net/pyodide/v0.29.0/full/",
    "https://fastly.jsdelivr.net/pyodide/v0.29.0/full/",
    ROOT + "assets/pyodide/v0.29.0/"
  ];
  // Сколько байт Pyodide 0.29.0 скачивает при запуске в распакованном виде: pyodide.asm.wasm + python_stdlib.zip
  // + pyodide-lock.json. По сети это около 5 МБ (сжатие). tools/test_tools.py сверяет число с копией в assets/pyodide/
  const PYODIDE_BYTES = 11185558;
  // Flask и зависимости — с самого сайта, а не с PyPI: не нужен ещё один внешний адрес, версия одна у всех.
  // jinja2, markupsafe и click берутся из Pyodide
  const FLASK_PACKAGES = ["markupsafe", "jinja2", "click"].concat(["flask-3.1.3", "werkzeug-3.1.9", "itsdangerous-2.2.0", "blinker-1.9.0"].map(function (name) {
    return ROOT + "assets/wheels/" + name + "-py3-none-any.whl";
  }));
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function el(tag, props, children) {
    const node = document.createElement(tag);
    Object.keys(props || {}).forEach(function (key) {
      if (key === "class") node.className = props[key];
      else if (key === "text") node.textContent = props[key];
      else node.setAttribute(key, props[key]);
    });
    (children || []).forEach(function (child) { node.appendChild(child); });
    return node;
  }

  function readJson(key, fallback) {
    try {
      const value = JSON.parse(localStorage.getItem(key));
      return value === null ? fallback : value;
    } catch (error) {
      return fallback;
    }
  }

  // Прогресс и задачи — обычный объект; испорченное значение (строка, число, массив) считаем пустым
  function readObject(key) {
    const value = readJson(key, {});
    return value !== null && typeof value === "object" && !Array.isArray(value) ? value : {};
  }

  function writeJson(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch (error) {
      return false;
    }
  }

  // Заменить несколько записей (null — удалить) или не менять ни одной: если память кончилась на середине,
  // возвращаем прежние значения. Сначала удаляем новые: прежние помещались, значит, поместятся снова
  function replaceAll(values) {
    const keys = Object.keys(values);
    const before = {};
    try {
      keys.forEach(function (key) { before[key] = localStorage.getItem(key); });
    } catch (error) {
      return false;
    }
    try {
      keys.forEach(function (key) {
        if (values[key] === null) localStorage.removeItem(key);
        else localStorage.setItem(key, JSON.stringify(values[key]));
      });
      return true;
    } catch (error) {
      try {
        keys.forEach(function (key) { localStorage.removeItem(key); });
        keys.forEach(function (key) { if (before[key] !== null) localStorage.setItem(key, before[key]); });
      } catch (failure) { /* хранилище запретили во время записи: сделать больше нечего */ }
      return false;
    }
  }

  /* ---------- Дни занятий ---------- */
  // День — номер суток по времени Алматы (UTC+5), одинаково для календаря и «Задачи дня»
  const DAY = 86400000;
  const DAYS_KEPT = 366;

  function dayNow() {
    return Math.floor((Date.now() + 5 * 3600000) / DAY);
  }

  // pyweb_days: {"20809": ["greet", "even"]} — какие задачи решены в этот день. Хранятся id, а не число:
  // повторное решение за день не считается дважды и в двух вкладках. Лишнее отбрасываем по количеству дней,
  // а не по дате: сбитые на годы часы устройства не должны стереть историю
  function cleanDays(value) {
    const days = {};
    if (value === null || typeof value !== "object" || Array.isArray(value)) return days;
    Object.keys(value).filter(function (day) { return /^[1-9]\d{0,5}$/.test(day) && Array.isArray(value[day]); })
      .map(function (day) {
        const ids = value[day].filter(function (id) { return typeof id === "string" && /^[\w-]{1,40}$/.test(id); });
        return { day: day, ids: Array.from(new Set(ids)) };
      })
      // Пустые дни убираем до обрезки: иначе они вытеснили бы настоящие
      .filter(function (item) { return item.ids.length; })
      .sort(function (a, b) { return a.day - b.day; }).slice(-DAYS_KEPT)
      .forEach(function (item) { days[item.day] = item.ids; });
    return days;
  }

  // Возвращает false, только если день не удалось сохранить
  function markDay(id) {
    const days = cleanDays(readJson("pyweb_days", null));
    const today = dayNow();
    const ids = days[today] || [];
    if (ids.indexOf(id) !== -1) return true;
    days[today] = ids.concat(id);
    return writeJson("pyweb_days", cleanDays(days));
  }

  // Названия месяцев свои, а не из Intl: Chrome не знает казахских и пишет «M12 22»
  function dayName(day) {
    const date = new Date(day * DAY);
    const months = t("января февраля марта апреля мая июня июля августа сентября октября ноября декабря").split(" ");
    return date.getUTCDate() + " " + months[date.getUTCMonth()];
  }

  /* ---------- Повторение трудных задач через 1, 3 и 7 дней ---------- */
  // pyweb_review: {"greet": {"first": 20809, "last": 20810, "stage": 1}} — день первого решения, день последнего
  // засчитанного повторения и сколько повторений пройдено (3 — все). До решения вместо этого {"tries": 2}:
  // сколько разных решений не прошло; открытое готовое решение считается за две неудачи.
  // Задания уроков не повторяются: их нет в сборнике, показать их там негде
  const LESSON_TASK = /^(lesson-|project-|html-|css-|py-|school-)/;
  // Курс для школы (school.html) отдельный: его задания не входят в итог основного курса
  const SCHOOL_TASK = /^school-/;
  const SCHOOL_LESSONS = 40;

  // pyweb_school: {"tests": {"1": {"best": 18, "total": 25, "date": "…"}}, "final": {…}} — результаты пробных
  // и итогового тестов курса для школы (assets/school.js). Берём только верные записи
  function cleanSchool(value) {
    const out = {};
    if (value === null || typeof value !== "object" || Array.isArray(value)) return out;
    function result(item) {
      if (item === null || typeof item !== "object" || !Number.isInteger(item.best) || !Number.isInteger(item.total)) return null;
      if (item.best < 0 || item.best > item.total || item.total > 100) return null;
      return { best: item.best, total: item.total, date: typeof item.date === "string" ? item.date.slice(0, 30) : "" };
    }
    const tests = {};
    if (value.tests !== null && typeof value.tests === "object") {
      ["1", "2", "3"].forEach(function (id) {
        const item = result(value.tests[id] || null);
        if (item) tests[id] = item;
      });
    }
    if (Object.keys(tests).length) out.tests = tests;
    const final = result(value.final || null);
    if (final) out.final = final;
    return out;
  }
  const REVIEW_AFTER = [1, 3, 7];

  function cleanReview(value) {
    // Без прототипа: id «constructor» или «__proto__» из чужого файла останется обычным ключом
    const review = Object.create(null);
    if (value === null || typeof value !== "object" || Array.isArray(value)) return review;
    Object.keys(value).forEach(function (id) {
      const item = value[id];
      if (!/^[\w-]{1,40}$/.test(id) || LESSON_TASK.test(id) || item === null || typeof item !== "object") return;
      const isDay = function (day) { return Number.isInteger(day) && day > 0 && day < 1000000; };
      if (isDay(item.first) && isDay(item.last) && item.first <= item.last && [0, 1, 2, 3].indexOf(item.stage) !== -1) {
        review[id] = { first: item.first, last: item.last, stage: item.stage };
      } else if (item.tries === 1 || item.tries === 2) review[id] = { tries: item.tries };
    });
    return review;
  }

  function readReview() {
    return cleanReview(readJson("pyweb_review", null));
  }

  // День следующего повторения; null — повторять не нужно
  function reviewDay(item, today) {
    if (item.stage === undefined || item.stage >= REVIEW_AFTER.length) return null;
    // Запись из будущего: часы устройства спешили. Ждать той даты не нужно
    if (item.last > today) return today;
    return Math.max(item.first + REVIEW_AFTER[item.stage], item.last + 1);
  }

  // Решённые задачи, у которых есть срок: {id: день}. Отметку могли убрать загрузкой старого файла прогресса
  function reviewPlan() {
    const review = readReview();
    const marks = readObject("pyweb_tasks");
    const today = dayNow();
    const plan = Object.create(null);
    Object.keys(review).forEach(function (id) {
      const day = marks[id] === true ? reviewDay(review[id], today) : null;
      if (day !== null) plan[id] = day;
    });
    return plan;
  }

  // Неудачная попытка до первого верного решения
  function markTry(id, count) {
    // Отметку сверяем с хранилищем: задачу могли решить в другой вкладке
    if (LESSON_TASK.test(id) || readObject("pyweb_tasks")[id] === true) return;
    const review = readReview();
    const item = review[id] || { tries: 0 };
    if (item.stage !== undefined || item.tries >= 2) return;
    review[id] = { tries: Math.min(item.tries + count, 2) };
    writeJson("pyweb_review", review);
  }

  // Верное решение. Ответ: saved — удалось ли сохранить, day — следующее повторение,
  // counted — повторение засчитано, done — пройдено последнее
  function markReview(id, level, wasSolved) {
    if (LESSON_TASK.test(id)) return { saved: true };
    const review = readReview();
    const item = review[id];
    const today = dayNow();
    let counted = false;
    if (item && item.stage !== undefined && wasSolved) {
      const day = reviewDay(item, today);
      // Раньше срока или всё уже пройдено: расписание не меняется
      if (day === null || day > today) return { saved: true };
      // Запись из будущего только переносим на сегодня: иначе после перевода часов назад день зачёлся бы дважды
      counted = item.last <= today;
      review[id] = { first: Math.min(item.first, today), last: today, stage: counted ? item.stage + 1 : item.stage };
    } else if (level === "hard" || (item && item.tries !== 1)) {
      review[id] = { first: today, last: today, stage: 0 };
    } else if (item) {
      delete review[id];
      return { saved: writeJson("pyweb_review", review) };
    } else return { saved: true };
    const saved = writeJson("pyweb_review", review);
    return {
      saved: saved, counted: counted, day: saved ? reviewDay(review[id], today) : null,
      done: saved && review[id].stage === REVIEW_AFTER.length
    };
  }

  /* ---------- Меню «Ещё» ---------- */
  const more = document.querySelector(".nav-more details");

  if (more) {
    document.addEventListener("click", function (event) {
      if (more.open && !more.contains(event.target)) more.open = false;
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && more.open) {
        more.open = false;
        more.querySelector("summary").focus();
      }
    });
  }

  /* ---------- Поиск ---------- */
  const themeToggle = document.querySelector(".theme-toggle");

  function normalize(text) {
    return text.toLowerCase().replace(/ё/g, "е");
  }

  function setupSearch() {
    if (!themeToggle || typeof HTMLDialogElement === "undefined") return;

    const open = el("button", { class: "search-toggle", type: "button", "aria-label": t("Поиск по сайту"), title: t("Поиск ( / )") });
    open.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.8-3.8"/></svg>';
    themeToggle.parentNode.insertBefore(open, themeToggle);

    const input = el("input", { type: "search", class: "search-input", placeholder: t("Например: миграции, JSON, venv"), "aria-label": t("Что искать"), autocomplete: "off" });
    const close = el("button", { type: "button", class: "search-close", "aria-label": t("Закрыть поиск"), text: "×" });
    const status = el("p", { class: "search-status", role: "status" });
    const list = el("ul", { class: "search-results" });
    const dialog = el("dialog", { class: "search-dialog", "aria-label": t("Поиск по сайту") }, [
      el("div", { class: "search-bar" }, [input, close]), status, list
    ]);
    document.body.appendChild(dialog);

    let index = null;
    // Основной поиск — Pagefind: индекс собирает GitHub Actions при публикации (.github/workflows/pages.yml).
    // Если папки pagefind/ нет (локальный запуск без сборки), работает прежний индекс assets/search-index*.js
    let pagefind = null;
    let searchRun = 0;

    // Запоминаем сам промис, а не флаг: повторное открытие поиска, пока Pagefind ещё грузится, ждёт ту же загрузку,
    // а не уходит сразу на запасной индекс
    let pagefindPromise = null;
    function loadPagefind() {
      if (!pagefindPromise) {
        pagefindPromise = import(ROOT + "pagefind/pagefind.js").then(function (module) {
          return module.init().then(function () { pagefind = module; return module; });
        }).catch(function () { return null; });
      }
      return pagefindPromise;
    }

    // Отрывок Pagefind приходит строкой с <mark>: собираем узлы сами, без innerHTML
    function excerptNodes(text) {
      const box = el("span", {});
      text.split(/(<mark>[\s\S]*?<\/mark>)/).forEach(function (part) {
        const marked = part.match(/^<mark>([\s\S]*)<\/mark>$/);
        const plain = (marked ? marked[1] : part).replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, "\"").replace(/&#39;/g, "'").replace(/&amp;/g, "&");
        box.appendChild(marked ? el("mark", { text: plain }) : document.createTextNode(plain));
      });
      return box;
    }

    function renderPagefind() {
      const query = input.value.trim();
      const run = ++searchRun;
      list.textContent = "";
      if (!query) {
        status.textContent = t("Начните вводить запрос.");
        return;
      }
      pagefind.debouncedSearch(query, {}, 200).then(function (search) {
        if (!search || run !== searchRun) return null;
        return Promise.all(search.results.slice(0, 10).map(function (r) { return r.data(); }));
      }).then(function (pages) {
        if (!pages || run !== searchRun) return;
        status.textContent = pages.length ? t("Найдено: {n}", { n: pages.length }) : t("Ничего не найдено. Попробуйте другое слово.");
        pages.forEach(function (page) {
          // Если совпадение внутри раздела страницы, ведём сразу к его заголовку
          const sub = (page.sub_results || []).filter(function (s) { return s.url !== page.url; })[0];
          const link = el("a", { href: sub ? sub.url : page.url }, [
            el("strong", { text: sub ? sub.title : page.meta.title }),
            el("small", { text: page.meta.title }),
            excerptNodes(sub ? sub.excerpt : page.excerpt)
          ]);
          link.addEventListener("click", function () { dialog.close(); });
          list.appendChild(el("li", {}, [link]));
        });
      }).catch(function () {
        // Сеть пропала, а части индекса Pagefind не в кэше: дальше ищем по встроенному индексу сайта.
        // Его ещё нужно загрузить (пока работал Pagefind, он не был нужен)
        pagefind = null;
        pagefindPromise = Promise.resolve(null);
        loadIndex().then(function () {
          if (run === searchRun) renderLocal();
        }).catch(function () {
          if (run === searchRun) status.textContent = t("Не удалось загрузить индекс поиска.");
        });
      });
    }

    function render() {
      if (pagefind) renderPagefind();
      else renderLocal();
    }

    let indexPromise = null;
    function loadIndex() {
      if (index) return Promise.resolve(index);
      // Один <script> на все одновременные вызовы; при ошибке следующий вызов попробует снова
      if (indexPromise) return indexPromise;
      indexPromise = new Promise(function (resolve, reject) {
        const script = el("script", { src: ROOT + "assets/search-index" + (LANG === "ru" ? "" : "." + LANG) + ".js" });
        script.onload = function () {
          index = (window.PYWEB_SEARCH || []).map(function (item) {
            return Object.assign({ n: normalize(item.p + " " + item.h + " " + item.x), nh: normalize(item.p + " " + item.h) }, item);
          });
          resolve(index);
        };
        script.onerror = function (error) {
          indexPromise = null;
          script.remove();
          reject(error);
        };
        document.head.appendChild(script);
      });
      return indexPromise;
    }

    function snippet(text, word) {
      const at = normalize(text).indexOf(word);
      const start = Math.max(0, at - 50);
      return (start > 0 ? "…" : "") + text.slice(start, start + 150) + (text.length > start + 150 ? "…" : "");
    }

    function renderLocal() {
      if (!index) return;
      const words = normalize(input.value).split(/\s+/).filter(Boolean);
      list.textContent = "";

      if (!words.length) {
        status.textContent = t("Начните вводить запрос.");
        return;
      }

      const found = index.filter(function (item) {
        return words.every(function (word) { return item.n.indexOf(word) !== -1; });
      }).map(function (item) {
        const score = words.reduce(function (sum, word) { return sum + (item.nh.indexOf(word) !== -1 ? 3 : 1); }, 0);
        return { item: item, score: score };
      }).sort(function (a, b) { return b.score - a.score; }).slice(0, 12);

      status.textContent = found.length ? t("Найдено: {n}", { n: found.length }) : t("Ничего не найдено. Попробуйте другое слово.");

      found.forEach(function (entry) {
        const link = el("a", { href: entry.item.u }, [
          el("strong", { text: entry.item.h }),
          el("small", { text: entry.item.p }),
          el("span", { text: snippet(entry.item.x, words[0]) })
        ]);
        link.addEventListener("click", function () { dialog.close(); });
        list.appendChild(el("li", {}, [link]));
      });
    }

    function show() {
      dialog.showModal();
      input.focus();
      status.textContent = t("Загружаю индекс…");
      loadPagefind().then(function (found) {
        return found || loadIndex();
      }).then(render).catch(function () {
        status.textContent = t("Не удалось загрузить индекс поиска.");
      });
    }

    open.addEventListener("click", show);
    close.addEventListener("click", function () { dialog.close(); });
    input.addEventListener("input", function () { if (pagefind || index) render(); });
    dialog.addEventListener("click", function (event) { if (event.target === dialog) dialog.close(); });

    input.addEventListener("keydown", function (event) {
      const links = Array.prototype.slice.call(list.querySelectorAll("a"));
      if (event.key === "Enter" && links[0]) { event.preventDefault(); links[0].click(); }
      if (event.key === "ArrowDown" && links[0]) { event.preventDefault(); links[0].focus(); }
    });

    list.addEventListener("keydown", function (event) {
      if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
      event.preventDefault();
      const links = Array.prototype.slice.call(list.querySelectorAll("a"));
      const next = links.indexOf(document.activeElement) + (event.key === "ArrowDown" ? 1 : -1);
      if (next < 0) input.focus();
      else if (links[next]) links[next].focus();
    });

    document.addEventListener("keydown", function (event) {
      const tag = (event.target.tagName || "").toLowerCase();
      const typing = tag === "input" || tag === "textarea" || tag === "select" || event.target.isContentEditable;
      if ((event.key === "/" && !typing) || ((event.ctrlKey || event.metaKey) && (event.key.toLowerCase() === "k" || (!/^[a-z]$/i.test(event.key) && event.code === "KeyK")))) {
        event.preventDefault();
        if (!dialog.open) show();
      }
    });
  }

  setupSearch();

  /* ---------- Оглавление страницы ---------- */
  function setupToc() {
    const main = document.getElementById("content");
    if (!main) return;

    // Те же адреса sec-N использует индекс поиска (tools/build_search.py)
    main.querySelectorAll("h2").forEach(function (heading, position) {
      if (!heading.id) heading.id = "sec-" + (position + 1);
    });

    if (location.hash) {
      const target = document.getElementById(location.hash.slice(1));
      if (target) target.scrollIntoView();
    }

    if (document.body.hasAttribute("data-no-toc")) return;

    const headings = Array.prototype.filter.call(main.querySelectorAll("h2, .project-step > h3"), function (heading) {
      return !heading.closest("[hidden]") && !heading.closest(".cta-panel");
    });

    if (headings.length < 5) return;

    headings.forEach(function (heading, position) {
      if (!heading.id) heading.id = "toc-" + (position + 1);
    });

    const links = headings.map(function (heading) {
      const link = el("a", { href: "#" + heading.id, text: heading.textContent.trim() });
      if (heading.tagName === "H3") link.className = "toc-sub";
      return link;
    });

    const list = el("ol", {}, links.map(function (link) { return el("li", {}, [link]); }));
    const panel = el("nav", { class: "page-rail", "aria-label": t("На этой странице"), id: "page-rail" }, [
      el("p", { class: "rail-title", text: t("На этой странице") }), list
    ]);
    const toggle = el("button", { class: "rail-toggle", type: "button", "aria-expanded": "false", "aria-controls": "page-rail", "aria-label": t("На этой странице") }, [
      el("span", { class: "rail-label", "aria-hidden": "true", text: t("На странице") })
    ]);

    document.body.appendChild(panel);
    document.body.appendChild(toggle);

    function setOpen(value) {
      panel.classList.toggle("open", value);
      toggle.setAttribute("aria-expanded", String(value));
    }

    toggle.addEventListener("click", function () { setOpen(!panel.classList.contains("open")); });
    panel.addEventListener("click", function (event) { if (event.target.tagName === "A") setOpen(false); });
    // Esc закрывает оглавление и возвращает фокус на кнопку; щелчок мимо панели тоже закрывает её
    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape" || !panel.classList.contains("open")) return;
      setOpen(false);
      toggle.focus();
    });
    document.addEventListener("click", function (event) {
      if (panel.classList.contains("open") && !panel.contains(event.target) && !toggle.contains(event.target)) setOpen(false);
    });

    if (!("IntersectionObserver" in window)) return;

    const visible = new Set();
    const observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) visible.add(entry.target);
        else visible.delete(entry.target);
      });

      let current = -1;
      headings.forEach(function (heading, position) {
        if (visible.has(heading)) current = current === -1 ? position : current;
      });

      if (current === -1) return;

      links.forEach(function (link, position) {
        if (position === current) {
          link.setAttribute("aria-current", "true");
          if (panel.scrollHeight > panel.clientHeight) {
            panel.scrollTop = link.offsetTop - panel.clientHeight / 2;
          }
        } else {
          link.removeAttribute("aria-current");
        }
      });
    }, { rootMargin: "-80px 0px -55% 0px" });

    headings.forEach(function (heading) { observer.observe(heading); });
  }

  setupToc();

  /* ---------- Поиск по словарю: фильтр карточек терминов ---------- */
  const glossaryFilter = document.querySelector("[data-glossary-filter]");

  if (glossaryFilter) {
    const cards = Array.prototype.slice.call(document.querySelectorAll(".glossary-grid .card"));
    const count = document.querySelector("[data-glossary-count]");

    function filterTerms() {
      const words = normalize(glossaryFilter.value).split(/\s+/).filter(Boolean);
      let shown = 0;
      cards.forEach(function (card) {
        const text = normalize(card.textContent + " " + card.querySelector("h3").id);
        const match = words.every(function (word) { return text.indexOf(word) !== -1; });
        card.hidden = !match;
        if (match) shown++;
      });
      // Раздел без подходящих терминов прячется целиком
      document.querySelectorAll(".glossary-grid").forEach(function (grid) {
        grid.closest("section").hidden = !grid.querySelector(".card:not([hidden])");
      });
      count.textContent = words.length
        ? (shown ? t("Найдено терминов: {n}", { n: shown }) : t("Такого слова в словаре пока нет. Напишите нам, и мы добавим."))
        : "";
    }

    glossaryFilter.addEventListener("input", filterTerms);
    glossaryFilter.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && glossaryFilter.value) {
        glossaryFilter.value = "";
        filterTerms();
      }
    });
  }

  /* ---------- Объяснения частых ошибок Python простыми словами ---------- */
  // Порядок важен: сначала частные случаи, потом общий. {x} — имя или тип из сообщения Python.
  // Переводы строк — в assets/i18n.js
  const ERROR_HINTS = [
    // Flask, шаблоны Jinja и SQLite
    [/^TemplateNotFound: (.+)$/, "Flask не нашёл шаблон {x}. Файл должен лежать в папке templates рядом с app.py, а имя в render_template должно совпадать с именем файла."],
    [/^UndefinedError: '([^']+)' is undefined/, "В шаблоне используется {x}, но это значение в шаблон не передали. Добавьте его в вызов render_template, например render_template(\"page.html\", tasks=tasks)."],
    [/^TemplateSyntaxError/, "В шаблоне ошибка разметки Jinja. Проверьте, что у каждого {% for %} есть {% endfor %}, у каждого {% if %} есть {% endif %}, а двойные фигурные скобки закрыты."],
    [/^BuildError: Could not build url for endpoint '([^']+)'/, "url_for не нашёл функцию {x}. В url_for пишут имя функции-обработчика, а не адрес: url_for(\"index\"). Проверьте имя и обязательные параметры маршрута."],
    [/^BadRequestKeyError/, "В форме нет поля с таким именем. Имя в request.form[...] должно совпадать с атрибутом name у поля в HTML. Через request.form.get(\"title\") ошибки не будет."],
    [/^OperationalError: no such table: (\S+)/, "В базе нет таблицы {x}. Сначала создайте её запросом CREATE TABLE и проверьте, что имя написано одинаково."],
    [/^OperationalError: no such column: (\S+)/, "В таблице нет столбца {x}. Проверьте имя столбца. Если это текст, передайте его через параметр ?, а не вставляйте в запрос."],
    [/^OperationalError: near /, "В SQL-запросе опечатка. Проверьте слова SELECT, FROM, WHERE, запятые между столбцами и скобки."],
    [/^IntegrityError: (?:NOT NULL|UNIQUE) constraint failed: (\S+)/, "База не приняла строку из-за столбца {x}: значение пустое там, где оно обязательно, или повторяется там, где должно быть единственным."],
    [/^ProgrammingError: Incorrect number of bindings/, "Число знаков ? в запросе не совпадает с числом значений. Одно значение передают кортежем с запятой: (title,)."],
    [/^RuntimeError: Working outside of (?:request|application) context/, "request и url_for работают только внутри функции-обработчика, пока Flask отвечает на запрос. Перенесите этот код внутрь функции с @app.get или @app.post."],
    [/^JSONDecodeError/, "Текст не является правильным JSON. В JSON строки и ключи пишут в двойных кавычках, а после последнего элемента нет запятой."],
    // Python
    [/^SyntaxError: expected ':'/, "Python ждал двоеточие. Строка с if, else, for, while, def или class заканчивается двоеточием, например: if x > 5:"],
    [/^SyntaxError: .*was never closed/, "Скобка открыта, но не закрыта. Посчитайте скобки в этой строке и в строке выше: у каждой открывающей должна быть закрывающая."],
    [/^SyntaxError: (?:unterminated string literal|EOL while scanning)/, "Текст не закрыт кавычкой. Строка текста начинается и заканчивается одинаковыми кавычками: \"Привет\"."],
    [/^SyntaxError: Missing parentheses in call to 'print'/, "print — это функция, после неё нужны скобки: print(\"Привет\")."],
    [/^SyntaxError: invalid syntax\. Maybe you meant '=='/, "В условии сравнивают двумя знаками равно: if x == 5. Один знак = записывает значение в переменную."],
    [/^SyntaxError: .*forgot a comma/, "Похоже, пропущена запятая. Значения в списке, словаре и в скобках функции разделяют запятыми."],
    [/^SyntaxError/, "Python не смог прочитать эту строку. Чаще всего забыты двоеточие, скобка, кавычка или запятая. Посмотрите на строку из сообщения и на строку перед ней."],
    [/^IndentationError: expected an indented block/, "После строки с двоеточием нужен отступ. Строки внутри if, for и def сдвигают на 4 пробела вправо."],
    [/^(?:IndentationError|TabError)/, "Отступы не совпадают. Строки одного блока начинаются на одном уровне: 4 пробела на каждый уровень, без смеси пробелов и Tab."],
    [/^NameError: name '([^']+)' is not defined/, "Python не знает имя {x}. Проверьте, нет ли опечатки и создана ли переменная выше по коду. Если это текст, возьмите его в кавычки."],
    [/^UnboundLocalError: .*'([^']+)'/, "Переменная {x} используется внутри функции раньше, чем получила значение. Задайте её в начале функции или передайте как параметр."],
    [/^TypeError: (?:can only concatenate str|unsupported operand type\(s\) for \+: '(?:int|float)' and 'str')/, "Текст и число нельзя сложить напрямую. Превратите число в текст через str(), например str(5), или вставьте его в f-строку."],
    [/^TypeError: .*missing \d+ required positional argument/, "Функцию вызвали без нужных значений в скобках. Посмотрите, сколько параметров в строке def, и передайте столько же."],
    [/^TypeError: .*takes \d+ positional arguments? but \d+ (?:was|were) given/, "В функцию передали больше значений, чем у неё параметров. Сравните вызов со строкой def."],
    [/^TypeError: '([^']+)' object is not callable/, "После значения типа {x} стоят круглые скобки, как будто это функция. Возможно, переменная названа так же, как функция (list, str, print), или здесь нужны квадратные скобки."],
    [/^TypeError: 'NoneType' object is not (?:subscriptable|iterable)/, "Здесь значение None, то есть «ничего». Скорее всего, функция ничего не вернула: проверьте, что в ней есть return."],
    [/^TypeError: '([^']+)' object is not subscriptable/, "У значения типа {x} нельзя взять элемент в квадратных скобках. Так работают списки, словари и строки."],
    [/^TypeError/, "Действие не подходит к этому типу данных. Проверьте, что лежит в переменных: число, текст или список. Тип покажет print(type(x))."],
    [/^ValueError: invalid literal for int\(\)/, "int() превращает в число только текст из цифр. Проверьте, что в строке нет букв, пробелов внутри и точки."],
    [/^ValueError: (?:not enough|too many) values to unpack/, "Слева и справа от знака = разное число значений. Сколько переменных слева, столько значений должно быть справа."],
    [/^ValueError/, "Тип значения подходит, а само значение нет. Выведите его через print() и посмотрите, что в нём."],
    [/^IndexError/, "Элемента с таким номером нет. Счёт идёт с нуля: в списке из 3 элементов номера 0, 1 и 2. Длину покажет len()."],
    [/^KeyError: (.+)$/, "В словаре нет ключа {x}. Проверьте, как он написан. Чтобы ошибки не было, берите значение через .get(), например data.get(\"name\")."],
    [/^AttributeError: 'NoneType' object has no attribute '([^']+)'/, "Вы обращаетесь к .{x} у значения None, то есть «ничего». Скорее всего, функция выше ничего не вернула: проверьте return."],
    [/^AttributeError: .*has no attribute '([^']+)'/, "У этого значения нет .{x}. Проверьте опечатку в названии и тип значения: у строки одни методы, у списка другие."],
    [/^ZeroDivisionError/, "Делить на ноль нельзя. Перед делением проверьте делитель, например: if count != 0:"],
    [/^ModuleNotFoundError: No module named '([^']+)'/, "Python не нашёл модуль {x}. Проверьте название в строке import: возможно, в нём опечатка."],
    [/^ImportError: cannot import name '([^']+)'/, "В модуле нет имени {x}. Проверьте написание и большие буквы, например: from flask import Flask."],
    [/^RecursionError/, "Функция вызывает сама себя без остановки. Добавьте условие, при котором она возвращает ответ и больше себя не вызывает."],
    [/^FileNotFoundError/, "Файла с таким именем нет. Проверьте имя и папку. В браузере есть только те файлы, которые создал ваш код."]
  ];

  function explainError(text) {
    const whole = String(text || "");
    // Flask: две функции с одним именем. Проверка задач оставляет от AssertionError только текст
    const endpoint = whole.match(/View function mapping is overwriting an existing endpoint function: (\S+)/);
    if (endpoint) return t("Две функции-обработчика называются одинаково: {x}. У каждого маршрута должна быть функция со своим именем.", { x: endpoint[1] });

    // Ищем последнюю строку вида «NameError: …»; в проверке задач она идёт после слова «ошибка».
    // Перед именем может стоять модуль: sqlite3.OperationalError, jinja2.exceptions.TemplateNotFound
    const lines = whole.split("\n");
    for (let i = lines.length - 1; i >= 0; i--) {
      const found = lines[i].match(/(?:^|[\s:])((?:[A-Za-z_0-9]+\.)*(?:[A-Z][A-Za-z]*Error|TemplateNotFound)\b.*)$/);
      if (!found) continue;
      const message = found[1].replace(/^(?:[A-Za-z_0-9]+\.)+/, "");
      for (let k = 0; k < ERROR_HINTS.length; k++) {
        const match = message.match(ERROR_HINTS[k][0]);
        if (match) return t(ERROR_HINTS[k][1], { x: match[1] || "" });
      }
      return "";
    }
    return "";
  }

  // Событие для воронки GoatCounter (см. script.js); без счётчика ничего не делает
  function track(name) {
    if (window.pywebTrack) window.pywebTrack(name);
  }

  /* ---------- Python в браузере (Pyodide в отдельном потоке) ---------- */
  // asyncio.run() в Pyodide работает, только если браузер умеет stack switching (JSPI), а умеют не все.
  // Строку asyncio.run(...) на верхнем уровне (и под if __name__ == "__main__") меняем на await ...:
  // Pyodide разрешает await вне функций, вывод тот же. Проверка: tools/check_async.py
  function topAwait(code) {
    return code
      .replace(/^asyncio\.run\((.*)\)[ \t]*$/gm, "await $1")
      .replace(/^(if __name__ == ["']__main__["']:[ \t]*\n[ \t]+)asyncio\.run\((.*)\)[ \t]*$/gm, "$1await $2");
  }

  // input() в примерах: ждать ответа с клавиатуры поток не может, поэтому значения вписывают заранее в поле под кодом
  // (inputField). Приглашение и ответ печатаются, как в терминале. То же делает reader() в assets/checker.py,
  // совпадение проверяет tools/test_tools.py
  const INPUT_PY = [
    "def __make_input(lines):",
    "    rest = iter(lines)",
    "    def read(prompt=''):",
    "        try:",
    "            value = next(rest)",
    "        except StopIteration:",
    "            raise EOFError('input') from None",
    "        print(f'{prompt}{value}')",
    "        return value",
    "    return read",
    "input = __make_input(__lines)",
    "del __make_input, __lines"
  ].join("\n");

  const WORKER_SOURCE = [
    'const MIRRORS = ' + JSON.stringify(PYODIDE_MIRRORS) + ';',
    topAwait.toString(),
    'let py = null; let hasFlask = false; let appNs = null; let appCode = null;',
    // Прогресс загрузки: у loadPyodide нет своего, поэтому считаем байты в fetch (подменяем до importScripts).
    // Тело приходит уже распакованным, отсюда и знаменатель PYODIDE_BYTES
    'let loadedBytes = 0; let shown = -1;',
    'const realFetch = self.fetch.bind(self);',
    'self.fetch = function (input, init) {',
    '  return realFetch(input, init).then(function (response) {',
    '    if (py || !response.body) return response;',
    '    const reader = response.body.getReader();',
    '    const body = new ReadableStream({ pull: function (controller) {',
    '      return reader.read().then(function (part) {',
    '        if (part.done) { controller.close(); return; }',
    '        loadedBytes += part.value.length;',
    // Шаг 25 %: статус в aria-live, и скринридер не должен зачитывать каждый процент
    '        const percent = Math.min(75, Math.floor(loadedBytes / ' + PYODIDE_BYTES + ' * 4) * 25);',
    '        if (percent !== shown) { shown = percent; postMessage({ type: "progress", percent: percent }); }',
    '        controller.enqueue(part.value);',
    '      });',
    // Отмена обёртки (тело проверки адреса не нужно) должна дойти до настоящего ответа, иначе он висит открытым
    '    }, cancel: function (reason) { return reader.cancel(reason); } });',
    '    return new Response(body, { status: response.status, statusText: response.statusText, headers: response.headers });',
    '  });',
    '};',
    'function limit(promise, ms) { return Promise.race([promise, new Promise(function (resolve, reject) { setTimeout(function () { reject(new Error("timeout")); }, ms); })]); }',
    // Первый по порядку адрес, который ответил. Фильтр в сети может не отказывать, а молча не отвечать:
    // у проверки свой срок, и все адреса проверяются сразу, чтобы не ждать каждый по очереди
    // Проверяем pyodide-lock.json, а не pyodide.js: проверка, ответившая позже срока, всё равно попадает в кэш
    // service worker. Будь это pyodide.js, без сети этот адрес казался бы рабочим, а loadPyodide ждал бы файлы,
    // которых в кэше нет, до 3 минут. С lock-файлом importScripts такого адреса без сети падает сразу
    'async function boot() {',
    '  const probes = MIRRORS.map(function (base) {',
    '    return limit(fetch(base + "pyodide-lock.json"), 10000).then(function (r) {',
    '      if (r.body) r.body.cancel().catch(function () {});',
    '      if (!r.ok) throw new Error("HTTP " + r.status);',
    '    });',
    '  });',
    '  probes.forEach(function (probe) { probe.catch(function () {}); });',
    '  for (let i = 0; i < MIRRORS.length; i++) {',
    '    try {',
    '      await probes[i];',
    // Запасной адрес качает всё заново: проценты считаются с нуля
    '      loadedBytes = 0; shown = -1;',
    '      importScripts(MIRRORS[i] + "pyodide.js");',
    '      py = await limit(loadPyodide({ indexURL: MIRRORS[i] }), 180000);',
    '      postMessage({ type: "ready", mirror: MIRRORS[i] });',
    '      return;',
    '    } catch (error) {',
    '      if (i + 1 < MIRRORS.length) postMessage({ type: "status", text: ' + JSON.stringify(t("Адрес с Python не отвечает, пробую запасной…")) + ' });',
    '    }',
    '  }',
    // loadfail: не ответил ни один адрес — страница уберёт этот поток, и следующее нажатие начнёт заново
    '  postMessage({ type: "loadfail" });',
    '  throw new Error(' + JSON.stringify(t("Не удалось загрузить Python: не отвечают ни jsDelivr, ни копия на этом сайте. Проверьте подключение к интернету и попробуйте ещё раз. Тексты уроков доступны и без Python.")) + ');',
    '}',
    'const ready = boot();',
    // Ошибку покажет первый запуск кода (await ready ниже), здесь её только помечаем как замеченную
    'ready.catch(function () {});',
    // «Попробовать в браузере»: приложение Flask живёт между запросами, каждый запрос идёт через test_client
    'const REQUEST = "__r = __client.open(__req[\\"path\\"], method=__req[\\"method\\"], data=__req.get(\\"form\\") or None)\\n" +',
    '  "{\\"status\\": __r.status_code, \\"location\\": __r.headers.get(\\"Location\\"), \\"type\\": __r.content_type, \\"body\\": __r.get_data(as_text=True)}";',
    // Строку без переноса в конце (print(..., end=" ")) Python держит в буфере: без сброса она терялась
    // и всплывала в следующем запуске. flush отдаёт её Pyodide, fsync — странице
    'const FLUSH = "import os, sys\\nfor f in (sys.__stdout__, sys.__stderr__):\\n    f.flush()\\nfor n in (1, 2):\\n    os.fsync(n)";',
    'function flush() { guard(false); try { py.runPython(FLUSH, { globals: py.globals.get("dict")() }); } catch (error) {} }',
    // Бесконечный цикл с print: каждая строка — сообщение странице, и под их потоком вкладка падала от нехватки памяти.
    // Поэтому у вывода есть предел (строка стоит свою длину и ещё 40 знаков). Дальше страница ничего не получает,
    // а программу останавливает KeyboardInterrupt: Pyodide читает stop из этого же потока, Python остаётся загруженным
    'const TOO_MUCH = ' + JSON.stringify(t("Код напечатал слишком много и был остановлен. Возможно, в нём бесконечный цикл.")) + ';',
    'let room = 0; let watching = false; const stop = new Uint8Array(1);',
    // KeyboardInterrupt и SystemExit (exit() в коде ученика) цикл событий Pyodide выбрасывает ещё раз, уже мимо нашего
    // catch: страница видела в этом сбой потока и выгружала Python. Ошибку мы показываем сами, второй раз она не нужна
    'const CALM = "import asyncio\\nloop = asyncio.get_event_loop()\\nloop._keyboard_interrupt_handler = lambda: None\\nloop._system_exit_handler = lambda code: None";',
    'function guard(on) { watching = on; stop[0] = 0; py.setInterruptBuffer(undefined); }',
    'function out(text) {',
    '  if (room > 0) postMessage({ type: "out", text: text.slice(0, room) });',
    '  room -= text.length + 40;',
    '  if (room <= 0 && watching) { stop[0] = 2; py.setInterruptBuffer(stop); }',
    '}',
    // Приёмник вывода отдаёт строку целиком, как batched у Pyodide. Но тот копит строку без переноса бесконечно:
    // print(…, end=" ") в вечном цикле тоже ронял вкладку
    'function lineWriter() {',
    '  let bytes = [];',
    '  function send() { const text = new TextDecoder().decode(new Uint8Array(bytes)); bytes = []; out(text); }',
    '  return {',
    '    write: function (chunk) {',
    '      for (const byte of chunk) {',
    '        if (byte === 10) send();',
    '        else if (byte !== 0) bytes.push(byte);',
    '      }',
    // Кириллица занимает по два байта на букву
    '      if (bytes.length > 2 * Math.max(0, room)) send();',
    '      return chunk.length;',
    '    },',
    '    fsync: function () { if (bytes.length) send(); }',
    '  };',
    '}',
    'onmessage = async function (event) {',
    '  const job = event.data;',
    '  try {',
    '    await ready;',
    '    const quiet = { messageCallback: function () {}, errorCallback: function () {} };',
    '    py.setStdout({ batched: function () {} });',
    '    py.setStderr({ batched: function () {} });',
    '    py.setStdin({ error: true });',
    '    const all = job.code + "\\n" + (job.tests || "");',
    '    if (/^\\s*(from|import)\\s+flask\\b/m.test(all) && !hasFlask) {',
    '      postMessage({ type: "status", text: ' + JSON.stringify(t("Устанавливаю Flask…")) + ' });',
    '      await py.loadPackage(' + JSON.stringify(FLASK_PACKAGES) + ', quiet);',
    '      hasFlask = true;',
    '    }',
    '    await py.loadPackagesFromImports(all, quiet);',
    '    py.setStdout(lineWriter());',
    '    py.setStderr(lineWriter());',
    '    py.runPython(CALM, { globals: py.globals.get("dict")() });',
    '    room = 200000; guard(true);',
    '    postMessage({ type: "started" });',
    '    if (job.kind === "app") {',
    '      if (!appNs || appCode !== job.code) {',
    '        if (appNs) appNs.destroy();',
    '        appNs = py.globals.get("dict")();',
    '        appNs.set("__name__", "app");',
    // У кода из файла есть __file__: шаг 5 кладёт tasks.db рядом с app.py (в памяти браузера)
    '        appNs.set("__file__", "/home/pyodide/app.py");',
    '        await py.runPythonAsync(job.code, { globals: appNs });',
    '        await py.runPythonAsync("__client = app.test_client()", { globals: appNs });',
    '        appCode = job.code;',
    '      }',
    '      appNs.set("__req", py.toPy(job.request));',
    '      const answer = await py.runPythonAsync(REQUEST, { globals: appNs });',
    '      const response = answer.toJs({ dict_converter: Object.fromEntries });',
    '      answer.destroy();',
    '      flush();',
    '      postMessage({ type: "done", ok: true, response: response });',
    '      return;',
    '    }',
    '    const ns = py.globals.get("dict")();',
    // finally: и при ошибке в коде ученика, и при проваленной проверке словарь освобождается, а не копится в памяти WASM
    '    try {',
    '    ns.set("__name__", "__main__");',
    // Задача: проверка через assets/checker.py, она покажет, какой тест не прошёл
    '    if (job.tests && job.checker) {',
    '      await py.runPythonAsync(job.checker, { globals: ns });',
    '      ns.set("__code", job.code); ns.set("__tests", job.tests); ns.set("__lang", job.lang || "ru");',
    '      await py.runPythonAsync("check(__code, __tests, __lang)", { globals: ns });',
    '    } else {',
    '      if (job.input) {',
    '        ns.set("__lines", py.toPy(job.input));',
    '        await py.runPythonAsync(' + JSON.stringify(INPUT_PY) + ', { globals: ns });',
    '      }',
    '      await py.runPythonAsync(topAwait(job.code), { globals: ns });',
    '      if (job.tests) await py.runPythonAsync(job.tests, { globals: ns });',
    '    }',
    '    } finally { ns.destroy(); }',
    '    flush();',
    '    postMessage({ type: "done", ok: true });',
    '  } catch (error) {',
    '    const text = String(error && error.message || error);',
    '    const flooded = room <= 0 && /KeyboardInterrupt/.test(text);',
    '    if (py) flush();',
    '    postMessage({ type: "done", ok: false, error: flooded ? TOO_MUCH : text });',
    '  }',
    '};'
  ].join("\n");

  // Одну строку в десятки тысяч знаков страница верстает секундами: показываем её начало
  function shorten(text) {
    return text.split("\n").map(function (line) { return line.length > 10000 ? line.slice(0, 10000) + "…" : line; }).join("\n");
  }

  const Py = (function () {
    let worker = null;
    let loaded = false;
    let busy = false;
    const TIME_LIMIT = 10000;

    function start() {
      const url = URL.createObjectURL(new Blob([WORKER_SOURCE], { type: "text/javascript" }));
      const own = new Worker(url);
      worker = own;
      loaded = false;
      // «ready» может прийти раньше первого запуска (фоновая загрузка), поэтому слушаем его всё время.
      // Если загрузка без запуска сорвалась (нет сети), поток убираем: нажатие «Запустить» начнёт заново
      own.addEventListener("message", function (event) {
        if (worker !== own) return;
        if (event.data.type === "ready") loaded = true;
        else if (event.data.type === "loadfail" && !busy) drop();
      });
      own.addEventListener("error", function () {
        if (worker === own && !busy) drop();
      });
    }

    function drop() {
      worker.terminate();
      worker = null;
      loaded = false;
    }

    // Фоновая загрузка Python: поток создаётся заранее, и первое нажатие «Запустить» ждёт меньше
    function warm() {
      // Запрет на фоновый поток покажет сам запуск: заранее ученика не беспокоим
      try { if (!worker) start(); } catch (error) { return; }
    }

    function cleanError(text) {
      // Проверки задач: ученику важен только текст подсказки
      const assertion = text.match(/(?:AssertionError|CaseFailed): ?([\s\S]*)$/);
      if (assertion) return assertion[1].trim() || t("Проверка не пройдена.");

      // Внутренние строки Pyodide и проверки убираем: оставляем всё, начиная с первой строки кода ученика.
      // В задачах код ученика называется <code>, в песочнице и примерах — <exec>
      const lines = text.split("\n");
      let first = lines.findIndex(function (line) { return line.indexOf('File "<code>"') !== -1; });
      if (first === -1) first = lines.findIndex(function (line) { return line.indexOf('File "<exec>"') !== -1; });
      const shown = (first === -1 ? text : "Traceback (most recent call last):\n" + lines.slice(first).join("\n")).trim();

      if (/EOFError: input$/m.test(shown)) {
        return shown + t("\n\nПодсказка: программе не хватило данных. Впишите их в поле «Данные для input()» под кодом, каждое значение с новой строки.");
      }
      if (/I\/O error/.test(shown)) {
        return shown + t("\n\nПодсказка: в этой задаче input() не нужен. Задайте значение прямо в коде.");
      }
      return shown;
    }

    /* onEvent: status(текст), out(текст). Возвращает Promise<{ok, error}> */
    function run(job, onEvent) {
      if (busy) return Promise.resolve({ ok: false, error: t("Дождитесь завершения предыдущего запуска.") });
      busy = true;
      try {
        if (!worker) start();
      } catch (error) {
        // Фоновый поток запрещён настройками или расширением браузера: без этого кнопка осталась бы отключённой
        busy = false;
        return Promise.resolve({ ok: false, error: t("Не удалось запустить Python: проверьте интернет. ") + error.message });
      }
      if (!loaded) onEvent("status", t("Загружаю Python: около 5 МБ, только при первом запуске, потом он работает и без интернета. {p} %", { p: 0 }));

      return new Promise(function (resolve) {
        let timer = null;
        let started = false;

        function finish(result) {
          clearTimeout(timer);
          // Код ученика действительно выполнялся: сбой загрузки Python — не ошибка в решении
          result.ran = started;
          busy = false;
          // После остановки по таймеру потока уже нет
          if (worker) {
            worker.onmessage = null;
            worker.onerror = null;
            // Python так и не загрузился (обрыв сети): следующий запуск начнёт загрузку заново
            if (!result.ok && !loaded) drop();
          }
          resolve(result);
        }

        worker.onerror = function (event) {
          worker.terminate();
          worker = null;
          finish({ ok: false, error: t("Не удалось запустить Python: проверьте интернет. ") + (event.message || "") });
        };

        worker.onmessage = function (event) {
          const data = event.data;
          if (data.type === "progress" && !loaded) onEvent("status", t("Загружаю Python: около 5 МБ, только при первом запуске, потом он работает и без интернета. {p} %", { p: data.percent }));
          else if (data.type === "status") onEvent("status", data.text);
          else if (data.type === "out") onEvent("out", shorten(data.text));
          else if (data.type === "started") {
            loaded = true;
            started = true;
            onEvent("status", t("Выполняется…"));
            timer = setTimeout(function () {
              worker.terminate();
              worker = null;
              finish({ ok: false, error: t("Код выполнялся дольше 10 секунд и был остановлен. Возможно, в нём бесконечный цикл.") });
            }, TIME_LIMIT);
          } else if (data.type === "done") {
            finish({ ok: data.ok, error: data.error ? shorten(cleanError(data.error)) : "", response: data.response });
          }
        };

        worker.postMessage(job);
      });
    }

    return { run: run, warm: warm };
  })();

  /* Python начинает грузиться заранее, а не по нажатию «Запустить»:
     - пример с кодом (песочница, задача) появился на экране — после загрузки страницы, в свободное время;
     - человек навёл мышь на кнопку запуска, коснулся её или перешёл на неё клавишей Tab.
     На страницах без кода ничего не грузится. При экономии трафика и на 2G — только по наведению или касанию */
  function warmPython(nodes, buttons) {
    function intent() {
      Py.warm();
      if (document.querySelector(".task[data-task]")) checkerSource();
    }
    buttons.forEach(function (button) {
      button.addEventListener("pointerenter", intent, { once: true, passive: true });
      button.addEventListener("touchstart", intent, { once: true, passive: true });
      button.addEventListener("focus", intent, { once: true });
    });

    const connection = navigator.connection || {};
    if (!nodes.length || connection.saveData || /2g$/.test(connection.effectiveType || "") || !("IntersectionObserver" in window)) return;

    function observe() {
      const observer = new IntersectionObserver(function (entries) {
        if (!entries.some(function (entry) { return entry.isIntersecting; })) return;
        observer.disconnect();
        if (window.requestIdleCallback) requestIdleCallback(intent, { timeout: 2000 });
        else setTimeout(intent, 200);
      }, { rootMargin: "200px 0px" });
      nodes.forEach(function (node) { observer.observe(node); });
    }

    // Сначала страница: первый экран, шрифты и картинки получают канал раньше Python
    if (document.readyState === "complete") observe();
    else window.addEventListener("load", observe, { once: true });
  }

  function outputBox() {
    return el("div", { class: "run-output", role: "status", "aria-live": "polite", hidden: "" }, [
      el("p", { class: "run-status" }), el("pre", { class: "run-text" })
    ]);
  }

  // Отключённая кнопка теряет фокус, и с клавиатуры пришлось бы идти к ней заново. Возвращаем фокус,
  // если человек за это время никуда не перешёл
  function lockButton(button) {
    const focused = document.activeElement === button;
    button.disabled = true;
    return function () {
      button.disabled = false;
      if (focused && document.activeElement === document.body) button.focus({ preventScroll: true });
    };
  }

  // held — кнопка уже отключена через lockButton, и включить её надо этой функцией
  function runInto(box, job, button, isCurrent, held) {
    const status = box.querySelector(".run-status");
    const text = box.querySelector(".run-text");
    const label = button.textContent;
    let explain = box.querySelector(".run-explain");

    if (!explain) {
      explain = el("p", { class: "run-explain" });
      box.appendChild(explain);
    }
    explain.hidden = true;
    box.hidden = false;
    box.classList.remove("is-error", "is-ok");
    text.textContent = "";
    const unlock = held || lockButton(button);
    button.textContent = t("Выполняется…");

    return Py.run(job, function (type, value) {
      if (isCurrent && !isCurrent()) return;
      if (type === "status") status.textContent = value;
      // Отдельный узел на строку: дописывать textContent значит каждый раз копировать весь вывод
      else text.appendChild(document.createTextNode(value + "\n"));
    }).then(function (result) {
      button.textContent = label;
      unlock();
      if (isCurrent && !isCurrent()) return;
      status.textContent = result.ok ? (text.textContent ? t("Готово.") : t("Готово, код ничего не вывел. Добавьте print().")) : t("Ошибка");
      if (!result.ok) {
        const hint = explainError(result.error);
        text.textContent += result.error + "\n";
        box.classList.add("is-error");
        if (hint) {
          explain.textContent = t("Что это значит: ") + hint;
          explain.hidden = false;
        }
      }
      track("run-code");
      return result;
    });
  }

  function codeOf(block) {
    const area = block.querySelector("textarea");
    return area ? area.value : block.querySelector("pre code").textContent;
  }

  // Tab в редакторе вставляет отступ. Esc отпускает фокус: следующий Tab уходит к кнопкам,
  // иначе с клавиатуры из поля не выбраться (WCAG 2.1.2)
  let hintCount = 0;

  function tabInsert(area) {
    let release = false;
    const hint = el("p", { class: "note code-hint", id: "code-hint-" + (++hintCount), text: t("Tab вставляет отступ. Чтобы перейти к кнопкам, нажмите Esc, затем Tab.") });

    area.setAttribute("aria-describedby", [area.getAttribute("aria-describedby"), hint.id].filter(Boolean).join(" "));
    // Поле у примера вставляется в страницу уже после вызова, поэтому подсказка ждёт следующего кадра
    requestAnimationFrame(function () {
      if (area.parentNode && !hint.isConnected) area.insertAdjacentElement("afterend", hint);
    });
    // Показанная подсказка больше не прячется. Если убирать её при потере фокуса, всё ниже поля прыгает вверх
    // между нажатием и отпусканием мыши, и первый клик по кнопке пропадает
    area.addEventListener("focus", function () { hint.classList.add("is-shown"); }, { once: true });

    area.addEventListener("blur", function () { release = false; });
    area.addEventListener("keydown", function (event) {
      if (event.key === "Escape") { release = true; return; }
      // Esc нажали случайно и продолжили печатать: Tab снова вставляет отступ
      if (event.key !== "Tab" && event.key !== "Shift") release = false;
      if (event.key !== "Tab" || event.shiftKey || release) return;
      event.preventDefault();
      const start = area.selectionStart;
      area.setRangeText("    ", start, area.selectionEnd, "end");
      // setRangeText сам не вызывает input.
      area.dispatchEvent(new Event("input", { bubbles: true }));
    });
  }

  // Сброс стирает правки без возврата: первое нажатие только просит подтвердить.
  // needed — необязательная проверка: есть ли что терять. Возвращает функцию, которая снимает ожидание
  function confirmTwice(button, action, needed) {
    let label = "";
    let timer = 0;

    function disarm() {
      if (!button.classList.contains("is-armed")) return;
      clearTimeout(timer);
      button.classList.remove("is-armed");
      button.textContent = label;
    }

    button.addEventListener("blur", disarm);
    button.addEventListener("click", function () {
      if (!button.classList.contains("is-armed") && (!needed || needed())) {
        label = button.textContent;
        button.classList.add("is-armed");
        button.textContent = t("Стереть правки? Нажмите ещё раз");
        timer = setTimeout(disarm, 5000);
        return;
      }
      disarm();
      action();
    });
    return disarm;
  }

  /* Вывод на главной: каждый запуск печатает новый лист, цвет прокатывается, затем поднимаются буквы */
  const POSTER_FIELDS = ["field-pink", "field-cyan", "field-orange", "field-white"];
  let posterField = 0;

  function printPoster(poster, text) {
    poster.textContent = text;
    if (reduced || !poster.animate) return;

    const sheet = poster.parentElement;
    // Быстрый повторный запуск: прошлый лист сразу дописывается, новый ложится поверх
    sheet.querySelectorAll(".poster-plate").forEach(function (old) {
      old.getAnimations().forEach(function (animation) { animation.finish(); });
    });

    posterField = (posterField + 1) % POSTER_FIELDS.length;
    const field = POSTER_FIELDS[posterField];
    const plate = el("div", { class: "poster-plate " + field });
    sheet.insertBefore(plate, poster);

    plate.animate(
      [{ clipPath: "inset(100% 0 0 0)" }, { clipPath: "inset(0 0 0 0)" }],
      { duration: 420, easing: "cubic-bezier(0.77, 0, 0.175, 1)" }
    ).onfinish = function () {
      POSTER_FIELDS.forEach(function (name) { sheet.classList.remove(name); });
      sheet.classList.add(field);
      plate.remove();
    };

    poster.animate(
      [
        { transform: "translateY(100%)", clipPath: "inset(0.3em -1em calc(100% - 0.3em) -1em)" },
        { transform: "translateY(0)", clipPath: "inset(-0.5em -1em -0.3em -1em)" }
      ],
      { duration: 520, delay: 160, fill: "backwards", easing: "cubic-bezier(0.23, 1, 0.32, 1)" }
    );
  }

  /* HTML-пример: страница рисуется в изолированном окне. Скрипты из примера не выполняются и до сайта
     не дотягиваются. Разрешены только ссылки: они открываются в новой вкладке (base target), а не внутри окна */
  function showHtml(box, code) {
    let frame = box.querySelector(".run-preview");
    if (!frame) {
      frame = el("iframe", { class: "run-preview", sandbox: "allow-popups allow-popups-to-escape-sandbox", title: t("Результат: так страница выглядит в браузере") });
      box.appendChild(frame);
    }
    box.hidden = false;
    box.classList.remove("is-error");
    box.classList.add("is-ok");
    box.querySelector(".run-status").textContent = t("Так страница выглядит в браузере:");
    box.querySelector(".run-text").hidden = true;
    frame.srcdoc = '<base target="_blank">' + code;
    track("run-html");
  }

  /* JavaScript-пример. data-run="js": код выполняется на пустой странице, виден только вывод console.log.
     data-run="page": код — целая страница со скриптом, её видно в окне, а вывод консоли — под окном.
     Код работает в изолированном окне без доступа к сайту (sandbox без allow-same-origin): ни к странице,
     ни к localStorage сайта он не дотянется. Консоль окна пересылается сюда через postMessage */
  const JS_HARNESS = "(function () {" +
    "var token = TOKEN;" +
    "function send(kind, text) { parent.postMessage({ pywebConsole: kind, token: token, text: text }, '*'); }" +
    "function show(value, depth) {" +
    "  if (typeof value === 'string') return depth ? \"'\" + value + \"'\" : value;" +
    "  if (value instanceof Error) return value.name + ': ' + value.message;" +
    "  if (typeof value === 'function') return 'ƒ ' + (value.name || '') + '()';" +
    "  if (value === null || typeof value !== 'object') return String(value);" +
    "  if (typeof Element !== 'undefined' && value instanceof Element) return value.outerHTML.length > 300 ? value.outerHTML.slice(0, 300) + '…' : value.outerHTML;" +
    "  if (depth > 2) return Array.isArray(value) ? '[…]' : '{…}';" +
    "  if (Array.isArray(value)) return '[' + value.map(function (item) { return show(item, depth + 1); }).join(', ') + ']';" +
    "  return '{' + Object.keys(value).map(function (key) { return key + ': ' + show(value[key], depth + 1); }).join(', ') + '}';" +
    "}" +
    "['log', 'info', 'warn', 'error', 'debug'].forEach(function (name) {" +
    "  var original = console[name];" +
    "  console[name] = function () {" +
    "    var parts = Array.prototype.map.call(arguments, function (value) { return show(value, 0); });" +
    "    send(name === 'error' ? 'error' : 'log', parts.join(' '));" +
    "    if (original) original.apply(console, arguments);" +
    "  };" +
    "});" +
    "addEventListener('error', function (event) {" +
    "  send('uncaught', 'Uncaught ' + (event.error ? show(event.error, 0) : event.message));" +
    "});" +
    "addEventListener('unhandledrejection', function (event) {" +
    "  send('uncaught', 'Uncaught (in promise) ' + show(event.reason, 0));" +
    "});" +
    "addEventListener('load', function () { setTimeout(function () { send('done', ''); }, 0); });" +
    "})();";
  const jsRuns = [];
  let jsToken = 0;

  window.addEventListener("message", function (event) {
    const data = event.data;
    if (!data || typeof data.pywebConsole !== "string") return;
    jsRuns.forEach(function (item) {
      if (item.frame.contentWindow === event.source && item.token === data.token) item.handle(data);
    });
  });

  function runJs(box, code, mode) {
    let item = jsRuns.find(function (one) { return one.box === box; });
    if (!item) {
      const frame = el("iframe", {
        class: "run-preview",
        sandbox: "allow-scripts allow-forms allow-modals allow-popups allow-popups-to-escape-sandbox",
        title: t("Результат: так страница выглядит в браузере")
      });
      box.insertBefore(frame, box.firstChild);
      item = { box: box, frame: frame, token: 0, handle: null };
      jsRuns.push(item);
    }
    const status = box.querySelector(".run-status");
    const text = box.querySelector(".run-text");
    const isPage = mode === "page";
    let lines = 0;
    let done = false;

    function label() {
      if (lines) status.textContent = t("Консоль:");
      else if (done) status.textContent = t(isPage ? "В консоль ничего не выведено." : "Готово. В консоль ничего не выведено.");
      else status.textContent = t("Выполняется…");
      status.hidden = isPage && !lines && !done;
    }

    item.token = ++jsToken;
    item.handle = function (data) {
      if (data.pywebConsole === "done") {
        done = true;
      } else {
        lines += 1;
        text.textContent += (text.textContent ? "\n" : "") + data.text;
        if (data.pywebConsole !== "log") {
          box.classList.remove("is-ok");
          box.classList.add("is-error");
        }
      }
      label();
    };

    box.hidden = false;
    box.classList.remove("is-error");
    box.classList.add("is-ok");
    text.hidden = false;
    text.textContent = "";
    item.frame.hidden = !isPage;
    label();

    const harness = "<script>" + JS_HARNESS.replace("TOKEN", String(item.token)) + "<\/script>";
    let page;
    if (isPage) {
      // Скрипт-перехватчик встаёт после <!doctype>, иначе браузер включит режим совместимости
      const doctype = code.match(/^\s*<!doctype[^>]*>/i);
      page = doctype ? doctype[0] + harness + '<base target="_blank">' + code.slice(doctype[0].length)
                     : harness + '<base target="_blank">' + code;
    } else {
      page = harness + "<script>\n" + code.replace(/<\/(script)/gi, "<\\/$1") + "\n<\/script>";
    }
    item.frame.srcdoc = page;
    track("run-js");
  }

  // Один наблюдатель на все поля кода: fit вызывается, когда поле близко к экрану
  const fitters = new Map();
  const fitObserver = "IntersectionObserver" in window ? new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      fitObserver.unobserve(entry.target);
      const fit = fitters.get(entry.target);
      fitters.delete(entry.target);
      if (fit) fit();
    });
  }, { rootMargin: "300px 0px" }) : null;

  function fitWhenVisible(area, fit) {
    if (!fitObserver) {
      requestAnimationFrame(fit);
      return;
    }
    fitters.set(area, fit);
    // Поле вставляется в страницу чуть позже (после вызова): наблюдение — со следующего кадра
    requestAnimationFrame(function () { if (area.isConnected) fitObserver.observe(area); });
  }

  /* Поле «Данные для input()» под кодом. Видно, только когда в коде есть input( : остальным примерам оно не нужно */
  let inputCount = 0;

  function inputField(readCode, initial) {
    const id = "code-input-" + (++inputCount);
    const area = el("textarea", { id: id, class: "code-edit", spellcheck: "false" });
    const box = el("div", { class: "code-input" }, [
      el("label", { for: id, text: t("Данные для input(), каждое значение с новой строки") }), area
    ]);
    area.value = initial || "";

    function update() {
      box.hidden = !/\binput\s*\(/.test(readCode());
      area.rows = Math.min(8, area.value.split("\n").length);
    }

    area.addEventListener("input", update);
    update();
    return {
      box: box,
      update: update,
      // Последний перевод строки — не ещё одно пустое значение. Одна пустая строка в поле — это нажатый Enter
      lines: function () {
        if (box.hidden) return null;
        return area.value ? area.value.replace(/\n$/, "").split("\n") : [];
      }
    };
  }

  /* Примеры на страницах: кнопки «Запустить» и «Изменить» */
  document.querySelectorAll(".code-block[data-run]").forEach(function (block) {
    const head = block.querySelector(".code-head");
    const copy = head.querySelector(".copy-btn");
    const isHtml = block.dataset.run === "html";
    const run = el("button", { class: "run-btn", type: "button", text: t(isHtml ? "Показать" : "Запустить") });
    const edit = el("button", { class: "copy-btn-plain", type: "button", text: t("Изменить") });
    const box = outputBox();

    head.insertBefore(edit, copy);
    head.insertBefore(run, edit);
    const data = block.dataset.run === "python" ? inputField(function () { return codeOf(block); }, block.dataset.input) : null;
    // Поле ввода стоит сразу под кодом: сначала данные, потом результат
    if (data) block.insertBefore(data.box, block.querySelector(".code-result"));
    block.appendChild(box);

    function openEditor(focus) {
      const pre = block.querySelector("pre");
      const area = el("textarea", { class: "code-edit", spellcheck: "false", "aria-label": t("Код примера, его можно менять") });
      area.value = pre.querySelector("code").textContent;
      area.rows = Math.min(24, area.value.split("\n").length + 1);
      // Поле растёт вместе с кодом (и с переносами длинных строк на телефоне): всё видно без прокрутки внутри окна
      function fit() {
        if (!area.isConnected || block.classList.contains("is-expanded")) return;
        area.style.height = "";
        if (area.scrollHeight > area.clientHeight) area.style.height = area.scrollHeight + 4 + "px";
      }
      area.addEventListener("input", fit);
      if (data) area.addEventListener("input", data.update);
      window.addEventListener("resize", fit);
      // Первая подгонка — когда поле подходит к экрану: замер высоты раскладывает страницу,
      // и делать его сразу для всех примеров длинного урока — сотни миллисекунд на телефоне
      // Пример в шапке виден сразу: его подгоняем до первой отрисовки, иначе блок сдвинется (CLS)
      if (block.classList.contains("hero-try")) requestAnimationFrame(fit);
      else fitWhenVisible(area, fit);
      tabInsert(area);
      area.addEventListener("keydown", function (event) {
        if ((event.ctrlKey || event.metaKey) && event.key === "Enter") run.click();
      });
      pre.hidden = true;
      pre.parentNode.insertBefore(area, pre.nextSibling);
      edit.remove();
      if (focus) area.focus();
    }

    edit.addEventListener("click", function () { openEditor(true); });
    // В уроках код можно менять сразу, без лишней кнопки
    if (block.hasAttribute("data-open")) openEditor(false);

    // На телефоне окно с кодом узкое: кнопка разворачивает редактор и результат на весь экран
    // (на широком экране кнопку прячет CSS). Свернуть — той же кнопкой или клавишей Esc вне поля кода
    // На главной окно-плакат из двух строк: там кнопка не нужна
    const expand = el("button", { class: "copy-btn-plain expand-btn", type: "button", "aria-pressed": "false", text: t("Во весь экран") });
    if (!block.dataset.poster) head.appendChild(expand);

    function setExpanded(on) {
      block.classList.toggle("is-expanded", on);
      document.documentElement.classList.toggle("has-expanded-code", on);
      expand.setAttribute("aria-pressed", on ? "true" : "false");
      expand.textContent = t(on ? "Свернуть" : "Во весь экран");
      if (!block.querySelector(".code-edit")) openEditor(false);
      const area = block.querySelector(".code-edit");
      if (on) {
        area.style.height = "";
        block.scrollTop = 0;
      } else {
        area.dispatchEvent(new Event("input"));
        block.scrollIntoView({ block: "nearest" });
      }
    }

    expand.addEventListener("click", function () { setExpanded(!block.classList.contains("is-expanded")); });
    block.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && block.classList.contains("is-expanded") && !event.target.classList.contains("code-edit")) {
        setExpanded(false);
        expand.focus();
      }
    });

    run.addEventListener("click", function () {
      if (isHtml) {
        showHtml(box, codeOf(block));
        return;
      }
      if (block.dataset.run === "js" || block.dataset.run === "page") {
        runJs(box, codeOf(block), block.dataset.run);
        return;
      }
      const sample = block.querySelector(".code-result");
      if (sample) sample.hidden = true;
      runInto(box, { code: codeOf(block), input: data ? data.lines() : null }, run).then(function (result) {
        // На главной вывод программы показывается большими буквами
        const poster = block.dataset.poster ? document.querySelector(block.dataset.poster) : null;
        const printed = box.querySelector(".run-text").textContent.trim();
        if (poster && result.ok && printed) {
          printPoster(poster, printed.split("\n")[0].slice(0, 40));
        }
      });
    });
  });

  /* Песочница */
  const playground = document.getElementById("playground");

  if (playground) {
    const area = playground.querySelector("textarea");
    const select = playground.querySelector("select");
    const run = playground.querySelector("[data-run-code]");
    const reset = playground.querySelector("[data-reset-code]");
    const out = playground.querySelector("[data-output]");
    const box = outputBox();
    const samples = {};

    playground.querySelectorAll("template[data-sample]").forEach(function (item) {
      samples[item.dataset.sample] = item.content.textContent.replace(/^\n/, "");
      select.appendChild(el("option", { value: item.dataset.sample, text: item.dataset.title }));
    });

    out.appendChild(box);
    tabInsert(area);

    const saved = readJson("pyweb_playground", null);
    area.value = typeof saved === "string" && saved ? saved : samples[select.options[0].value];
    const data = inputField(function () { return area.value; }, "");
    out.insertBefore(data.box, box);

    area.addEventListener("input", function () {
      writeJson("pyweb_playground", area.value);
      data.update();
    });
    select.addEventListener("change", function () {
      area.value = samples[select.value];
      writeJson("pyweb_playground", area.value);
      data.update();
    });
    confirmTwice(reset, function () {
      area.value = samples[select.value];
      writeJson("pyweb_playground", area.value);
      data.update();
    });
    run.addEventListener("click", function () { runInto(box, { code: area.value, input: data.lines() }, run); });
    area.addEventListener("keydown", function (event) {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") run.click();
    });

    /* Python без интернета: один запуск с Flask и SQLite проводит все файлы через service worker,
       и тот кладёт их в кэш (sw.js, RUNTIME_CACHE). Дальше код запускается без сети */
    if ("serviceWorker" in navigator) {
      const offlineButton = el("button", { class: "btn btn-secondary", type: "button", text: t("Скачать Python для работы без интернета") });
      const offlineNote = el("p", { class: "note", role: "status", text: readJson("pyweb_offline", false) ? t("Python и Flask уже сохранены в этом браузере: код запускается без интернета.") : t("Около 6 МБ. После этого примеры, задачи и песочница запускаются без сети.") });

      offlineButton.addEventListener("click", function () {
        if (!navigator.serviceWorker.controller) {
          offlineNote.textContent = t("Сначала обновите страницу: офлайн-режим включается со второго открытия сайта.");
          return;
        }
        offlineButton.disabled = true;
        offlineNote.textContent = t("Скачиваю Python и Flask…");
        // Заодно проверщик задач (assets/checker.py): service worker сохранит его, и задачи проверяются без сети.
        // «Готово» — только если сохранились и Python с Flask, и проверщик
        Promise.all([
          Py.run({ code: "import sqlite3\nimport json\nimport flask" }, function () {}),
          checkerSource()
        ]).then(function (both) {
          const result = { ok: both[0].ok && Boolean(both[1]) };
          offlineButton.disabled = false;
          if (result.ok) writeJson("pyweb_offline", true);
          offlineNote.textContent = result.ok ? t("Готово: Python и Flask сохранены. Теперь код запускается без интернета.") : t("Не получилось скачать. Проверьте интернет и попробуйте ещё раз.");
        });
      });
      playground.appendChild(el("div", { class: "offline-python" }, [offlineButton, offlineNote]));
    }
  }

  /* Задачи с автопроверкой */
  // Код проверки один для браузера и для CI: assets/checker.py. Если файл не загрузился, тесты
  // запускаются как обычный код, и ученик увидит только текст ошибки
  let checkerPromise = null;
  function checkerSource() {
    if (!checkerPromise) {
      // Не загрузился (нет сети, а файл ещё не в кэше) — пустую строку не запоминаем: следующая проверка попробует снова
      // Сеть молчит дольше 15 секунд — то же самое: пока файл не пришёл, «Проверить» отключена
      const silence = new Promise(function (resolve, reject) { setTimeout(function () { reject(new Error("timeout")); }, 15000); });
      checkerPromise = Promise.race([fetch(ROOT + "assets/checker.py"), silence])
        .then(function (response) {
          if (!response.ok) throw new Error("HTTP " + response.status);
          return response.text();
        })
        .catch(function () {
          checkerPromise = null;
          return "";
        });
    }
    return checkerPromise;
  }

  /* Одна задача: редактор с черновиком, «Проверить», «Сбросить», подсказки по одной.
     Так работают задачи на practice.html и «Задача дня» на главной. onSolved вызывается после верного решения */
  // Черновик у каждого языка свой: в казахской и английской версиях другие строки в коде и тестах.
  // Отметка «решено» (pyweb_tasks) общая: сама задача одна и та же
  function taskKey(id) {
    return "pyweb_task_" + (LANG === "ru" ? "" : LANG + "_") + id;
  }

  function setupTask(node, onSolved, solved) {
    const id = node.dataset.task;
    const area = node.querySelector("textarea");
    const check = node.querySelector("[data-check]");
    const reset = node.querySelector("[data-reset]");
    const tests = node.querySelector('template[data-kind="tests"]').content.textContent;
    // defaultValue — текст из разметки: value браузер мог сам восстановить при обновлении страницы
    const starter = area.defaultValue;
    const draftKey = taskKey(id);
    const box = outputBox();
    const draft = readJson(draftKey, null);
    const passedKey = draftKey + ":passed";
    const undoKey = draftKey + ":beforeRestore";
    let passed = readJson(passedKey, null);
    let previous = readJson(undoKey, null);
    if (previous === passed) previous = null;
    let revision = 0;
    let failed = null;
    const disarm = [];
    const restore = el("button", { type: "button", class: "btn btn-secondary", "data-restore": "" });

    node.querySelector("[data-output]").appendChild(box);
    check.parentNode.appendChild(restore);
    tabInsert(area);
    if (typeof draft === "string") area.value = draft;
    node.classList.toggle("is-solved", Boolean(solved[id]));

    function updateRestore() {
      // Код или верное решение изменились: прежний вопрос «Стереть правки?» уже не о том. На blur надеяться нельзя:
      // в Safari нажатая кнопка не получает фокус
      disarm.forEach(function (stop) { stop(); });
      const undo = area.value === passed;
      restore.hidden = typeof passed !== "string" || (undo && (typeof previous !== "string" || previous === passed));
      if (restore.hidden) return;
      const label = undo ? t("Вернуть черновик") : t("Вернуть верное решение");
      if (restore.textContent !== label) restore.textContent = label;
    }

    // Отметка о пройденной задаче остаётся. Вывод относится только к проверенной версии кода.
    function changed() {
      revision++;
      if (!box.hidden) {
        box.hidden = true;
        box.classList.remove("is-ok", "is-error");
        box.querySelector(".run-status").textContent = "";
        box.querySelector(".run-text").textContent = "";
        const explain = box.querySelector(".run-explain");
        if (explain) explain.hidden = true;
      }
      updateRestore();
    }

    updateRestore();
    area.addEventListener("input", function () {
      changed();
      writeJson(draftKey, area.value);
    });

    function savePrevious() {
      if (previous !== null) { writeJson(undoKey, previous); return; }
      try { localStorage.removeItem(undoKey); } catch (error) { /* без localStorage нечего удалять */ }
    }

    // Место для черновика одно. Если он уже отложен, а возвращённое решение снова правили,
    // черновик остаётся, а новые правки стираются только после подтверждения
    disarm.push(confirmTwice(restore, function () {
      if (area.value === passed) {
        area.value = previous;
        previous = null;
      } else {
        if (typeof previous !== "string" && area.value !== starter) previous = area.value;
        area.value = passed;
      }
      savePrevious();
      area.dispatchEvent(new Event("input", { bubbles: true }));
      // Фокус остаётся на кнопке, чтобы можно было сразу передумать; в поле — только если кнопка скрылась
      if (restore.hidden) area.focus();
    }, function () {
      return area.value !== passed && area.value !== starter && typeof previous === "string" && area.value !== previous;
    }));

    disarm.push(confirmTwice(reset, function () {
      area.value = starter;
      previous = null;
      changed();
      try {
        localStorage.removeItem(draftKey);
        localStorage.removeItem(undoKey);
      } catch (error) { /* черновик просто останется */ }
    }));

    const answer = node.querySelector("details.solution");
    if (answer) {
      // Именно нажатие, а не событие toggle: поиск по странице (Ctrl+F) сам раскрывает решения.
      // Enter и пробел тоже дают click; в этот момент решение ещё закрыто
      answer.querySelector("summary").addEventListener("click", function () {
        if (!answer.open && !node.classList.contains("is-solved")) markTry(id, 2);
      });
    }

    // Подсказки открываются по одной, перед решением
    const hintButton = node.querySelector("[data-hint-next]");
    if (hintButton) {
      const hintItems = node.querySelectorAll(".hint-list li");
      let opened = 0;
      hintButton.addEventListener("click", function () {
        if (opened >= hintItems.length) return;
        hintItems[opened].hidden = false;
        hintItems[opened].focus();
        opened++;
        if (opened >= hintItems.length) {
          hintButton.hidden = true;
        } else {
          hintButton.textContent = t("Подсказка") + " " + (opened + 1) + " / " + hintItems.length;
        }
      });
    }

    check.addEventListener("click", function () {
      // Черновик может измениться и во время загрузки checker.py, и пока работает Python.
      const code = area.value;
      const submitted = revision;
      function isCurrent() { return submitted === revision && area.value === code; }

      const unlock = lockButton(check);
      checkerSource().then(function (checker) {
        if (checker && isCurrent()) return runInto(box, { code: code, tests: tests, checker: checker, lang: LANG }, check, isCurrent, unlock);
        unlock();
        return { ok: false, noChecker: true };
      }).then(function (result) {
        if (!isCurrent()) return;
        const status = box.querySelector(".run-status");
        if (result.noChecker) {
          box.hidden = false;
          box.classList.remove("is-ok");
          box.classList.add("is-error");
          box.querySelector(".run-text").textContent = "";
          status.textContent = t("Не удалось загрузить проверку заданий. Проверьте интернет и нажмите «Проверить» ещё раз.");
          return;
        }
        if (result.ok) {
          status.textContent = t("Верно! Все проверки пройдены.");
          box.classList.add("is-ok");
          passed = code;
          writeJson(passedKey, passed);
          // Отложенный код сам стал верным решением: места под черновик он больше не занимает
          if (previous === passed) { previous = null; savePrevious(); }
          updateRestore();
          // Отметки могли измениться в другой вкладке или в «Задаче дня»: читаем заново
          const marks = readObject("pyweb_tasks");
          const review = markReview(id, node.dataset.level, marks[id] === true);
          marks[id] = true;
          const marked = writeJson("pyweb_tasks", marks);
          if (review.done) status.textContent += " " + t("Все три повторения пройдены.");
          else if (review.day) status.textContent += " " + t("Повторите эту задачу {date}.", { date: dayName(review.day) });
          if (!markDay(id) || !marked || !review.saved) {
            status.textContent += " " + t("Не удалось сохранить прогресс: память браузера переполнена или запрещена.");
          }
          track("task-" + id);
          node.classList.add("is-solved", "just-solved");
          if (review.day || review.done) reviewPassed(node, review);
          if (onSolved) onSolved(marks);
          document.dispatchEvent(new CustomEvent("pyweb:solved", { detail: { id: id } }));
        } else {
          status.textContent = t("Пока не получилось");
          // То же решение, проверенное ещё раз, второй неудачей не считается
          if (result.ran && code !== failed && !node.classList.contains("is-solved")) {
            failed = code;
            markTry(id, 1);
          }
        }
      });
    });
  }

  // Метка «Повторить» на карточках сборника. Код ученика сам не стирается: поле очистит кнопка «Сбросить»
  function showReviews(tasks) {
    const plan = reviewPlan();
    const today = dayNow();
    tasks.forEach(function (node) {
      const id = node.dataset.task;
      const due = plan[id] <= today;
      // Метка всегда стоит сразу после заголовка: искать её по всей карточке 197 раз незачем
      const head = node.querySelector(".task-head");
      let note = head.nextElementSibling.classList.contains("task-review") ? head.nextElementSibling : null;
      node.classList.toggle("is-due", due);
      if (!due) {
        if (note) note.remove();
        return;
      }
      if (!note) {
        note = el("p", { class: "note task-review" });
        head.insertAdjacentElement("afterend", note);
      }
      note.style.minHeight = "";
      // «Сбросить» советуем, только если в поле само верное решение и нет отложенного черновика: их сброс стирает.
      // Верное решение хранится отдельно для каждого языка
      note.textContent = node.querySelector("textarea").value === readJson(taskKey(id) + ":passed", null) &&
        readJson(taskKey(id) + ":beforeRestore", null) === null ?
        t("Пора повторить. Нажмите «Сбросить» и решите задачу ещё раз. Прежнее решение можно вернуть.") :
        t("Пора повторить. Решите задачу ещё раз.");
    });
    return plan;
  }

  // Высота метки остаётся прежней: иначе ответ «Верно!» прыгнул бы вверх
  function reviewPassed(node, review) {
    const note = node.querySelector(".task-review");
    if (!note || !node.classList.contains("is-due")) return;
    note.style.minHeight = note.offsetHeight + "px";
    note.textContent = review.counted ? t("Повторение засчитано.") : t("Повторите эту задачу {date}.", { date: dayName(review.day) });
    node.classList.remove("is-due");
  }

  // Фильтры есть только в сборнике задач. В уроках и «Задаче дня» редактор тот же.
  function setupTaskFilters(tasks) {
    const filters = document.querySelector("[data-task-filters]");
    if (!filters) return;
    const level = filters.querySelector("[data-filter-level]");
    const state = filters.querySelector("[data-filter-state]");
    const count = filters.querySelector("[data-filter-count]");
    // Страница из офлайн-кэша может быть старее скрипта: в ней этого пункта ещё нет
    const dueOption = state.querySelector('[value="due"]') || state.appendChild(el("option", { value: "due" }));
    const toc = document.querySelector(".page-toc");
    const sections = Array.from(document.querySelectorAll(".task-section"), function (section) {
      const link = toc.querySelector('a[href="#' + section.id + '"]');
      const rail = document.querySelector('.page-rail a[href="#' + section.querySelector("h2").id + '"]');
      return { section, link, rail };
    });

    function countDue() {
      const due = Array.from(tasks).filter(function (task) { return task.classList.contains("is-due"); }).length;
      const label = t("Повторить") + " (" + due + ")";
      if (dueOption.textContent !== label) dueOption.textContent = label;
    }

    // Повторять пока нечего: говорим, когда зайти в следующий раз
    function nothing(plan) {
      if (state.value !== "due" || level.value !== "all") return t("Подходящих задач нет. Измените фильтры.");
      const days = Object.keys(plan).map(function (id) { return plan[id]; });
      return days.length ? t("Сегодня повторять нечего. Ближайшее повторение: {date}.", { date: dayName(Math.min.apply(null, days)) }) :
        t("Повторять пока нечего. Трудные задачи появятся здесь на следующий день после решения.");
    }

    function apply() {
      const plan = showReviews(tasks);
      countDue();
      let shown = 0;
      tasks.forEach(function (task) {
        const solved = task.classList.contains("is-solved");
        task.hidden = (level.value !== "all" && task.dataset.level !== level.value) ||
          (state.value === "solved" && !solved) || (state.value === "unsolved" && solved) ||
          (state.value === "due" && !task.classList.contains("is-due"));
        if (!task.hidden) shown++;
      });
      // Оба оглавления должны вести только к видимым разделам.
      sections.forEach(function ({ section, link, rail }) {
        const matches = section.querySelectorAll(".task:not([hidden])").length;
        section.hidden = !matches;
        if (rail) rail.parentNode.hidden = !matches;
        if (link) {
          link.hidden = !matches;
          const label = link.textContent.replace(/\(\d+\)$/, "(" + matches + ")");
          if (link.textContent !== label) link.textContent = label;
        }
      });
      toc.hidden = !shown;
      count.textContent = shown ? t("Показано {n} из {total}", { n: shown, total: tasks.length }) : nothing(plan);
    }

    // Выбор сделан вручную: адрес с #review после обновления страницы не должен его отменить
    function choose() {
      apply();
      if (location.hash !== "#review") return;
      try {
        history.replaceState(history.state, "", location.pathname + location.search);
      } catch (error) { /* встроенный браузер запретил менять адрес: фильтр уже применён */ }
    }

    function clear() {
      level.value = state.value = "all";
      choose();
    }

    filters.hidden = false;
    filters.addEventListener("change", choose);
    filters.querySelector("[data-clear-filters]").addEventListener("click", clear);
    // По кнопке «Назад» браузер возвращает выбор в списках без события change
    window.addEventListener("pageshow", apply);
    // Ссылка из поиска или оглавления может вести в раздел, скрытый фильтром. Кроме того, высота разделов
    // вне экрана приблизительная, и плавная прокрутка браузера к дальнему разделу останавливается не там:
    // переходим сразу и уточняем место, пока соседние разделы получают настоящую высоту
    function showTarget() {
      // Ссылка со страницы «Мой прогресс»
      if (location.hash === "#review") {
        level.value = "all";
        state.value = "due";
        apply();
        filters.scrollIntoView({ behavior: "instant" });
        return;
      }
      const target = document.getElementById(location.hash.slice(1));
      const section = target && target.closest(".task-section");
      if (!section) return;
      if (target.closest("[hidden]")) clear();
      const place = target.closest(".task") || section;
      let left = 5;
      (function settle() {
        place.scrollIntoView({ behavior: "instant" });
        if (--left) requestAnimationFrame(settle);
      })();
    }

    window.addEventListener("hashchange", showTarget);
    // Повторное нажатие на ссылку с тем же якорем не вызывает hashchange
    document.addEventListener("click", function (event) {
      const link = event.target.closest("a[href]");
      if (link && link.hash && link.hash === location.hash && link.pathname === location.pathname) setTimeout(showTarget);
    });

    if (location.hash === "#review") showTarget();
    else apply();
    return countDue;
  }

  const taskNodes = document.querySelectorAll(".task[data-task]");

  if (taskNodes.length) {
    const counter = document.querySelector("[data-tasks-count]");
    const fill = document.querySelector("[data-tasks-fill]");

    function updateTasks(solved) {
      let count = 0;
      taskNodes.forEach(function (node) {
        if (solved[node.dataset.task]) node.classList.add("is-solved");
        if (node.classList.contains("is-solved")) count++;
      });
      if (counter) counter.textContent = count;
      if (fill) fill.style.transform = "scaleX(" + count / taskNodes.length + ")";
    }

    let countDue = null;
    const solvedTasks = readObject("pyweb_tasks");
    taskNodes.forEach(function (node) {
      setupTask(node, function (marks) {
        updateTasks(marks);
        if (countDue) countDue();
      }, solvedTasks);
    });
    updateTasks(solvedTasks);
    // «Назад» может вернуть страницу из памяти браузера, а задачу тем временем решили на главной
    // или загрузили файл прогресса, где её нет. Без localStorage отметки этой страницы не трогаем
    window.addEventListener("pageshow", function (event) {
      if (!event.persisted) return;
      const marks = readObject("pyweb_tasks");
      try {
        localStorage.getItem("pyweb_tasks");
        taskNodes.forEach(function (node) { node.classList.toggle("is-solved", marks[node.dataset.task] === true); });
      } catch (error) { /* хранилище закрыто: сравнивать не с чем */ }
      updateTasks(marks);
    });
    // Решённая при фильтре «Нерешённые» задача остаётся на месте до следующего выбора фильтра:
    // иначе вместе с карточкой пропал бы ответ «Верно!», а страница прыгнула бы
    countDue = setupTaskFilters(taskNodes);
  }

  /* «Задача дня» на главной. Задачи берутся из assets/data/daily/<язык>/<номер>.json (собирает tools/build_practice.py):
     сначала лёгкие из первых разделов. День считается по времени Алматы (UTC+5), поэтому в один день задача
     у всех одна. Серия дней подряд хранится только в этом браузере (pyweb_daily) */
  const daily = document.querySelector("[data-daily]");

  if (daily) {
    // День не пересчитывается после полуночи: на открытой странице осталась задача этого дня
    const today = dayNow();
    const holder = daily.querySelector("[data-daily-task]");
    const status = daily.querySelector("[data-daily-status]");

    function dailyState() {
      const state = readJson("pyweb_daily", null);
      return state && typeof state.day === "number" && typeof state.streak === "number" ? state : { day: -1, streak: 0 };
    }

    function showStatus() {
      const state = dailyState();
      // Серия жива, если последняя задача решена сегодня или вчера
      const streak = state.day >= today - 1 ? state.streak : 0;
      const solvedToday = state.day === today;
      status.textContent = (solvedToday ? t("Решено! Завтра будет новая.") + " " : "") +
        (streak ? t("Дней подряд: {n}", { n: streak }) : "");
      status.hidden = !status.textContent;
      daily.classList.toggle("is-done", solvedToday);
    }

    function solvedNow() {
      const state = dailyState();
      // Вкладка со вчерашней задачей не должна сбросить серию, которую сегодня продолжили в другой
      if (state.day === today || (state.day > today && state.day <= dayNow())) return;
      writeJson("pyweb_daily", { day: today, streak: state.day === today - 1 ? state.streak + 1 : 1 });
      track("daily-solved");
      showStatus();
    }

    function load() {
      // Число задач и день отсчёта вписывает в разметку tools/build_practice.py
      const count = Number(daily.dataset.dailyCount);
      const index = (((today - Number(daily.dataset.dailyEpoch)) % count) + count) % count;
      fetch(ROOT + "assets/data/daily/" + LANG + "/" + index + ".json")
        .then(function (response) { if (!response.ok) throw new Error(response.status); return response.json(); })
        .then(function (item) {
          // Разметка задачи собрана tools/build_practice.py: это файл самого сайта
          holder.innerHTML = item.html;
          const node = holder.querySelector(".task[data-task]");
          setupTask(node, solvedNow, readObject("pyweb_tasks"));
          warmPython([node], [node.querySelector("[data-check]")]);
        })
        .catch(function () {
          holder.querySelector("[data-daily-wait]").textContent = t("Не удалось загрузить задачу. Попробуйте обновить страницу или откройте все задачи.");
        });
    }

    showStatus();
    // Файл с задачами нужен, только когда блок рядом с экраном
    if ("IntersectionObserver" in window) {
      const observer = new IntersectionObserver(function (entries) {
        if (!entries.some(function (entry) { return entry.isIntersecting; })) return;
        observer.disconnect();
        load();
      }, { rootMargin: "600px 0px" });
      observer.observe(daily);
    } else {
      load();
    }
  }

  /* ---------- Вкладки Windows / macOS и Linux для команд терминала ---------- */
  // Выбор один на весь сайт (pyweb_os). Без JavaScript видны обе версии команд с подписями
  const osGroups = document.querySelectorAll("[data-os-tabs]");

  if (osGroups.length) {
    const guess = /Win/i.test(navigator.userAgentData ? navigator.userAgentData.platform : navigator.platform || navigator.userAgent) ? "win" : "unix";
    let current = readJson("pyweb_os", null);
    if (current !== "win" && current !== "unix") current = guess;

    function applyOs(os, focusIn) {
      current = os;
      osGroups.forEach(function (group) {
        group.querySelectorAll('[role="tab"]').forEach(function (tab) {
          const selected = tab.dataset.os === os;
          tab.setAttribute("aria-selected", String(selected));
          tab.tabIndex = selected ? 0 : -1;
          if (selected && focusIn === group) tab.focus();
        });
        group.querySelectorAll("[data-os-panel]").forEach(function (panel) {
          panel.hidden = panel.dataset.osPanel !== os;
        });
      });
    }

    osGroups.forEach(function (group, groupIndex) {
      const list = group.querySelector('[role="tablist"]');
      const tabs = Array.prototype.slice.call(group.querySelectorAll('[role="tab"]'));
      list.hidden = false;
      group.classList.add("is-tabbed");
      tabs.forEach(function (tab, index) {
        const panel = group.querySelector('[data-os-panel="' + tab.dataset.os + '"]');
        tab.id = "os-tab-" + groupIndex + "-" + tab.dataset.os;
        panel.id = "os-panel-" + groupIndex + "-" + tab.dataset.os;
        tab.setAttribute("aria-controls", panel.id);
        panel.setAttribute("aria-labelledby", tab.id);
        tab.addEventListener("click", function () {
          applyOs(tab.dataset.os, null);
          writeJson("pyweb_os", tab.dataset.os);
        });
        tab.addEventListener("keydown", function (event) {
          if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
          event.preventDefault();
          const next = tabs[(index + (event.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length];
          applyOs(next.dataset.os, group);
          writeJson("pyweb_os", next.dataset.os);
        });
      });
    });

    applyOs(current, null);
  }

  /* ---------- «Попробовать в браузере»: приложение Flask из шага прямо на странице ---------- */
  // Pyodide и Flask грузятся только после нажатия. Ответ показывается в iframe без скриптов
  // (sandbox без allow-scripts), а ссылки и формы внутри перехватываются и уходят во Flask.
  document.querySelectorAll("[data-try-app]").forEach(function (holder) {
    const source = holder.closest("li, section").querySelector(".code-block pre code");
    const start = holder.querySelector("[data-try-start]");
    if (!source || !start) return;

    const HOST = "http://127.0.0.1:5000";
    let history = [];
    let frame = null;
    let address = null;
    let back = null;
    let status = null;

    function build() {
      const form = el("form", { class: "mb-address" });
      address = el("input", { type: "text", value: "/", spellcheck: "false", autocomplete: "off", "aria-label": t("Адрес страницы") });
      back = el("button", { type: "button", class: "mb-back", "aria-label": t("Назад"), text: "←" });
      form.appendChild(el("span", { class: "mb-host", "aria-hidden": "true", text: "127.0.0.1:5000" }));
      form.appendChild(address);
      form.appendChild(el("button", { type: "submit", class: "mb-go", text: t("Открыть") }));
      frame = el("iframe", { sandbox: "allow-same-origin allow-forms", title: t("Окно браузера с приложением Flask") });
      status = el("p", { class: "mb-status", role: "status", "aria-live": "polite" });
      const bar = el("div", { class: "mb-bar" }, [back, form]);
      holder.appendChild(el("div", { class: "mini-browser" }, [bar, frame, status]));

      form.addEventListener("submit", function (event) {
        event.preventDefault();
        // Адрес из строки приводим к пути на 127.0.0.1:5000, как ссылки внутри окна
        const path = resolve(address.value.trim() || "/", "/");
        if (path) request("GET", path, null, true);
        else status.textContent = t("Внешние ссылки в учебном окне не открываются.");
      });
      back.addEventListener("click", function () {
        if (history.length < 2) return;
        history.pop();
        request("GET", history.pop(), null, true);
      });
      frame.addEventListener("load", wire);
    }

    function resolve(href, base) {
      let url;
      try {
        url = new URL(href, HOST + (base || "/"));
      } catch (error) {
        return null;  // http://[ и прочие адреса, которые не разобрать
      }
      return url.origin === HOST ? url.pathname + url.search : null;
    }

    // Ссылки и формы внутри окна: браузер их не выполняет, запрос уходит во Flask
    function wire() {
      const doc = frame.contentDocument;
      if (!doc) return;
      const here = history[history.length - 1] || "/";
      doc.addEventListener("click", function (event) {
        const link = event.target.closest("a[href]");
        if (!link) return;
        event.preventDefault();
        const path = resolve(link.getAttribute("href"), here);
        if (path) request("GET", path, null, true);
        else status.textContent = t("Внешние ссылки в учебном окне не открываются.");
      });
      doc.addEventListener("submit", function (event) {
        event.preventDefault();
        const formEl = event.target;
        const method = (formEl.getAttribute("method") || "GET").toUpperCase();
        const path = resolve(formEl.getAttribute("action") || here, here);
        const data = {};
        new FormData(formEl, event.submitter).forEach(function (value, key) { data[key] = String(value); });
        if (!path) return;
        if (method === "GET") {
          request("GET", path.split("?")[0] + "?" + new URLSearchParams(data).toString(), null, true);
        } else {
          request(method, path, data, true);
        }
      });
    }

    function request(method, path, form, remember, trail) {
      const steps = trail || [];
      address.value = path;
      status.textContent = t("Запрос {m} {p}…", { m: method, p: path });
      return Py.run({ kind: "app", code: source.textContent, request: { method: method, path: path, form: form } }, function (type, value) {
        if (type === "status") status.textContent = value;
      }).then(function (result) {
        if (!result.ok) {
          status.textContent = t("Ошибка");
          // Текст ошибки сразу в srcdoc: обработчик load мог бы сработать уже на следующей странице без <pre>
          frame.srcdoc = "<pre style=\"white-space:pre-wrap;font:14px monospace;padding:12px\">" + escapeText(result.error) + "</pre>";
          return false;
        }
        const r = result.response;
        steps.push(method + " " + path + " → " + r.status);
        // Перенаправление после POST: как настоящий браузер, сразу открываем новый адрес через GET
        if (r.status >= 300 && r.status < 400 && r.location && steps.length < 5) {
          const next = resolve(r.location, path);
          if (next) return request("GET", next, null, remember, steps);
        }
        if (remember) history.push(path);
        back.disabled = history.length < 2;
        status.textContent = steps.join(", ");
        frame.srcdoc = /html/.test(r.type || "") ? r.body : "<pre style=\"white-space:pre-wrap;font:14px monospace;padding:12px\">" + escapeText(r.body) + "</pre>";
        return true;
      });
    }

    function escapeText(text) {
      return String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    }

    start.addEventListener("click", function () {
      start.disabled = true;
      if (!frame) build();
      request("GET", "/", null, true).then(function (ok) {
        // Не получилось (например, нет сети) — кнопка остаётся, чтобы попробовать ещё раз
        if (!ok) {
          start.disabled = false;
          return;
        }
        start.hidden = true;
        holder.querySelector("[data-try-note]").hidden = true;
        address.focus();
      });
    });
  });

  /* ---------- Схема пути запроса ---------- */
  document.querySelectorAll("[data-flow]").forEach(function (flow) {
    const steps = Array.prototype.slice.call(flow.querySelectorAll("[data-flow-step]"));
    const nodes = Array.prototype.slice.call(flow.querySelectorAll("[data-node]"));
    const prev = flow.querySelector("[data-flow-prev]");
    const next = flow.querySelector("[data-flow-next]");
    const play = flow.querySelector("[data-flow-play]");
    const counter = flow.querySelector("[data-flow-count]");
    const dot = flow.querySelector(".flow-dot");
    const controls = flow.querySelector(".flow-controls");
    let current = 0;
    let timer = null;

    flow.classList.add("is-live");
    controls.hidden = false;

    function show(position) {
      current = position;
      const step = steps[position];
      const active = step.dataset.flowStep;

      steps.forEach(function (item, i) { item.hidden = i !== position; });
      nodes.forEach(function (node) { node.classList.toggle("is-active", node.dataset.node === active); });

      const target = nodes.filter(function (node) { return node.dataset.node === active; })[0];
      if (target && dot) {
        dot.style.transform = "translate(" + (target.offsetLeft + target.offsetWidth / 2) + "px, " + target.offsetTop + "px)";
      }

      counter.textContent = t("Шаг {i} из {n}", { i: position + 1, n: steps.length });
      prev.disabled = position === 0;
      next.disabled = position === steps.length - 1;
    }

    function stop() {
      clearInterval(timer);
      timer = null;
      play.textContent = t("Показать весь путь");
    }

    prev.addEventListener("click", function () { stop(); show(current - 1); });
    next.addEventListener("click", function () { stop(); show(current + 1); });

    play.addEventListener("click", function () {
      if (timer) { stop(); return; }
      if (current === steps.length - 1) show(0);
      play.textContent = t("Пауза");
      timer = setInterval(function () {
        if (current >= steps.length - 1) { stop(); return; }
        show(current + 1);
      }, reduced ? 3500 : 2400);
    });

    window.addEventListener("resize", function () { show(current); });
    show(0);
  });

  /* ---------- Сертификат для печати и PDF ---------- */
  // Лист сертификата — обычный HTML. При печати остаётся только он (html.print-cert в styles.css),
  // а в окне печати браузера его можно сохранить как PDF
  // Результат теста: { best, total, date }. В тесте 20 вопросов; старые записи без total — из 15 вопросов.
  // Порог — 80%: 16 из 20, у старых записей 12 из 15, чтобы уже полученные сертификаты не пропали
  const EXAM_TOTAL = 20;
  function examTotal(exam) {
    return exam && exam.total === EXAM_TOTAL ? EXAM_TOTAL : 15;
  }
  function examPassed(exam) {
    return Boolean(exam) && typeof exam.best === "number" && exam.best * 5 >= examTotal(exam) * 4;
  }

  const certificatePrint = (function () {
    function sheet(name, score, date, total, text) {
      return el("div", { class: "cert-sheet", lang: document.documentElement.lang }, [
        el("p", { class: "cert-brand", text: "PYWEB GUIDE" }),
        el("p", { class: "cert-kind", text: t("Сертификат о прохождении") }),
        el("p", { class: "cert-name", text: name || t("Ваше имя") }),
        el("p", { class: "cert-text", text: text || t("прошёл(ла) финальный тест курса «Python для веб-разработки»") }),
        el("p", { class: "cert-score", text: t("Результат: {s} из {n} · {d}", { s: score, n: total, d: date }) }),
        el("p", { class: "cert-note", text: t("Учебный сертификат для самопроверки. Не является официальным документом.") })
      ]);
    }

    // В части мобильных браузеров afterprint не приходит при отмене печати: прошлый обработчик снимаем при новом вызове,
    // а после печати убираем сертификат и по возвращению фокуса в окно — иначе класс print-cert ломал бы обычную печать
    let finishPrint = null;
    function print(name, score, date, total, text) {
      if (finishPrint) finishPrint();
      const root = el("div", { id: "cert-print", "aria-hidden": "true" }, [sheet(name, score, date, total, text)]);
      document.body.appendChild(root);
      document.documentElement.classList.add("print-cert");
      const done = function () {
        document.documentElement.classList.remove("print-cert");
        root.remove();
        window.removeEventListener("afterprint", done);
        window.removeEventListener("focus", done);
        if (finishPrint === done) finishPrint = null;
      };
      finishPrint = done;
      window.addEventListener("afterprint", done);
      window.print();
      // window.print() в большинстве браузеров ждёт закрытия окна печати; где не ждёт — сработает focus после него
      setTimeout(function () { if (finishPrint === done) window.addEventListener("focus", done); }, 0);
    }

    return { sheet: sheet, print: print };
  })();

  // Страница «Мой прогресс»: сертификат открывается, если лучший результат теста не ниже порога
  const certBox = document.querySelector("[data-cert-box]");

  if (certBox) {
    const nameField = document.getElementById("cert-print-name");
    const preview = certBox.querySelector("[data-cert-preview]");
    const locked = document.querySelector("[data-cert-locked]");

    function examResult() {
      const exam = readJson("pyweb_exam", null);
      return examPassed(exam) ? exam : null;
    }

    function dateOf(exam) {
      const date = exam.date ? new Date(exam.date) : new Date();
      return (isNaN(date) ? new Date() : date).toLocaleDateString(window.pywebLocale || "ru-RU");
    }

    function refresh() {
      const exam = examResult();
      certBox.hidden = !exam;
      if (locked) locked.hidden = Boolean(exam);
      if (!exam) return;
      preview.textContent = "";
      preview.appendChild(certificatePrint.sheet(nameField.value.trim(), exam.best, dateOf(exam), examTotal(exam)));
    }

    nameField.addEventListener("input", refresh);
    certBox.querySelector("[data-cert-print]").addEventListener("click", function () {
      const exam = examResult();
      if (!exam) return;
      if (!nameField.value.trim()) {
        nameField.focus();
        nameField.setAttribute("aria-invalid", "true");
        return;
      }
      nameField.removeAttribute("aria-invalid");
      certificatePrint.print(nameField.value.trim(), exam.best, dateOf(exam), examTotal(exam));
    });
    window.pywebCertificate = { refresh: refresh };
    refresh();
  }

  /* ---------- Мой прогресс: сводка, экспорт, импорт ---------- */
  const dash = document.getElementById("progress-dash");

  if (dash) {
    const TRACKS = {
      // total = число отметок «пройдено» на странице: в «Python с нуля» 18 уроков и 5 мини-проектов
      "start": { name: t("Python с нуля"), total: 23, url: "start.html" },
      "html": { name: t("HTML и CSS"), total: 5, url: "html-css.html" },
      "js": { name: t("JavaScript"), total: 6, url: "javascript.html" },
      "setup": { name: t("Подготовка компьютера"), total: 2, url: "setup.html" },
      "roadmap": { name: t("Дорожная карта"), total: 5, url: "index.html" },
      "project-flask": { name: t("Первый проект: Flask"), total: 6, url: "project.html#flask" },
      "project-django": { name: t("Первый проект: Django"), total: 10, url: "project.html#django" },
      "project-blog": { name: t("Второй проект: API блога"), total: 7, url: "project2.html" },
      "django-next": { name: t("Django дальше: связи и классы"), total: 9, url: "django-next.html" },
      "fastapi": { name: t("Первое API на FastAPI"), total: 6, url: "fastapi.html" },
      "bot": { name: t("Telegram-бот: список дел"), total: 7, url: "telegram-bot.html" },
      "requests": { name: t("Чужие API: клиент на requests"), total: 7, url: "requests.html" },
      "parser": { name: t("Парсер сайта: requests и Beautiful Soup"), total: 7, url: "parser.html" }
    };
    const body = dash.querySelector("[data-dash-rows]");
    const message = document.querySelector("[data-dash-message]");
    const file = document.querySelector("[data-dash-file]");
    const totalLine = document.querySelector("[data-dash-total]");
    const TASK_TOTAL = Number(dash.dataset.tasks) || 0;
    const LESSON_TASK_TOTAL = Number(dash.dataset.lessonTasks) || 0;

    function row(name, url, done, total) {
      const fill = el("div", { class: "progress-fill" });
      fill.style.transform = "scaleX(" + (total ? done / total : 0) + ")";
      return el("div", { class: "dash-row" }, [
        el("a", { href: url, text: name }),
        el("span", { class: "dash-count", text: t("{d} из {n}", { d: done, n: total }) }),
        el("div", { class: "progress-track", "aria-hidden": "true" }, [fill])
      ]);
    }

    function render() {
      const progress = readObject("pyweb_progress");
      const tasks = readObject("pyweb_tasks");
      const exam = readJson("pyweb_exam", null);

      body.textContent = "";
      const plan = reviewPlan();
      const today = dayNow();
      const due = Object.keys(plan).filter(function (id) { return plan[id] <= today; }).length;
      if (due) {
        body.appendChild(el("p", { class: "dash-review" }, [
          el("a", { href: "practice.html#review", text: t("Пора повторить трудные задачи: {n}", { n: due }) })
        ]));
      }
      let done = 0;
      let total = 0;
      Object.keys(TRACKS).forEach(function (key) {
        const steps = Array.isArray(progress[key]) ? Math.min(progress[key].length, TRACKS[key].total) : 0;
        done += steps;
        total += TRACKS[key].total;
        // «Python с нуля» на четырёх страницах: ссылка ведёт к первому непройденному уроку
        const url = key === "start" && window.pywebStartResume ? window.pywebStartResume(progress[key]) : TRACKS[key].url;
        body.appendChild(row(TRACKS[key].name, url, steps, TRACKS[key].total));
      });
      // Задания из уроков и проектов лежат в том же pyweb_tasks, но считаются отдельной строкой
      const ids = Object.keys(tasks).filter(function (id) { return !SCHOOL_TASK.test(id); });
      const lessonIds = ids.filter(function (id) { return LESSON_TASK.test(id); });
      const solved = Math.min(ids.length - lessonIds.length, TASK_TOTAL);
      done += solved;
      total += TASK_TOTAL;
      body.appendChild(row(t("Задачи с автопроверкой"), "practice.html", solved, TASK_TOTAL));
      if (LESSON_TASK_TOTAL) {
        const lessonSolved = Math.min(lessonIds.length, LESSON_TASK_TOTAL);
        done += lessonSolved;
        total += LESSON_TASK_TOTAL;
        body.appendChild(row(t("Задания в уроках"), "start.html", lessonSolved, LESSON_TASK_TOTAL));
      }
      const passed = examPassed(exam);
      total += 1;
      if (passed) done += 1;
      body.appendChild(row(t("Финальный тест"), "exam.html", passed ? 1 : 0, 1));
      body.appendChild(el("p", {
        class: "note",
        text: exam && typeof exam.best === "number" ? t("Лучший результат финального теста: {b} из {n}.", { b: exam.best, n: examTotal(exam) }) : t("Финальный тест пока не пройден.")
      }));
      // Курс для школы идёт отдельно: в процент основного курса он не входит. Английской версии у него нет
      const school = Array.isArray(progress.school) ? Math.min(progress.school.length, SCHOOL_LESSONS) : 0;
      if (school || LANG !== "en") {
        body.appendChild(row(t("Курс «Python для школы»"), LANG === "en" ? "../kk/school.html" : "school.html", school, SCHOOL_LESSONS));
      }
      if (totalLine) totalLine.textContent = t("Пройдено {p}% курса: {d} из {n} отметок.", { p: Math.round(done / total * 100), d: done, n: total });
      if (window.pywebCertificate) window.pywebCertificate.refresh();
      renderDays();
    }

    // Календарь: 12 недель столбцами, неделя с понедельника
    function renderDays() {
      const box = document.querySelector("[data-days]");
      if (!box) return;
      const WEEKS = 12;
      const SHORT = t("янв фев мар апр май июн июл авг сен окт ноя дек").split(" ");
      const WEEKDAYS = t("Пн Вт Ср Чт Пт Сб Вс").split(" ");
      const days = cleanDays(readJson("pyweb_days", null));
      const today = dayNow();
      // Сутки номер 0 — четверг, 1 января 1970 года
      const first = today - (today + 3) % 7 - (WEEKS - 1) * 7;
      const grid = el("div", { class: "days-grid", "aria-hidden": "true" });
      const list = el("ul", { class: "days-list" });
      let active = 0;
      let solved = 0;

      function date(day) { return new Date(day * DAY); }
      function month(week) { return date(first + week * 7).getUTCMonth(); }
      function place(node, column, line) {
        node.style.gridColumn = column;
        node.style.gridRow = line;
        grid.appendChild(node);
      }

      [0, 2, 4].forEach(function (index) { place(el("span", { class: "days-name", text: WEEKDAYS[index] }), 1, index + 2); });
      for (let week = 0; week < WEEKS; week++) {
        // Подпись первого столбца пропускаем, если через неделю уже новый месяц: подписи наехали бы друг на друга
        if (week ? month(week) !== month(week - 1) : month(0) === month(1) && month(0) === month(2)) {
          place(el("span", { class: "days-month", text: SHORT[month(week)] }), week + 2, 1);
        }
      }
      for (let day = first; day <= today; day++) {
        const count = days[day] ? days[day].length : 0;
        const text = t("{date}: решено задач — {n}", { date: dayName(day), n: count });
        const index = day - first;
        const cell = el("span", { class: "days-cell" + (day === today ? " is-today" : ""), title: text, text: count ? String(count) : "" });
        if (count > 99) cell.classList.add("is-wide");
        cell.dataset.level = count > 5 ? 3 : count > 2 ? 2 : count ? 1 : 0;
        place(cell, Math.floor(index / 7) + 2, index % 7 + 2);
        if (!count) continue;
        active++;
        solved += count;
        list.insertBefore(el("li", { text: text }), list.firstChild);
      }

      const wasOpen = box.querySelector("details[open]");
      box.textContent = "";
      box.appendChild(el("p", { class: "days-total", text: active
        ? t("За 12 недель: дней с задачами — {d}, верных решений — {n}.", { d: active, n: solved })
        : t("За последние 12 недель записей нет. Решите любую задачу, и здесь отметится первый день.") }));
      box.appendChild(grid);
      if (!active) return;
      const details = el("details", { class: "days-details" }, [el("summary", { text: t("Список по дням") }), list]);
      details.open = Boolean(wasOpen);
      box.appendChild(details);
    }

    function validBackup(data) {
      if (data === null || typeof data !== "object" || data.format !== "pyweb-progress-1") return false;
      const progressOk = data.progress !== null && typeof data.progress === "object" && !Array.isArray(data.progress) &&
        Object.keys(data.progress).every(function (key) {
          return Array.isArray(data.progress[key]) && data.progress[key].every(function (step) { return typeof step === "string"; });
        });
      const tasksOk = data.tasks !== null && typeof data.tasks === "object" && !Array.isArray(data.tasks);
      // Результат теста — целое число от 0 до числа вопросов: файл с best: 999 не должен рисовать «999 из 20»
      const examOk = data.exam === null || (data.exam !== null && typeof data.exam === "object" && Number.isInteger(data.exam.best) &&
        data.exam.best >= 0 && data.exam.best <= examTotal(data.exam));
      // Календарь появился позже: в старых файлах его нет. Непустой, но без единого верного дня — испорчен
      const daysOk = data.days === undefined || (data.days !== null && typeof data.days === "object" && !Array.isArray(data.days) &&
        (!Object.keys(data.days).length || Object.keys(cleanDays(data.days)).length > 0));
      const reviewOk = data.review === undefined || (data.review !== null && typeof data.review === "object" && !Array.isArray(data.review) &&
        (!Object.keys(data.review).length || Object.keys(cleanReview(data.review)).length > 0));
      const schoolOk = data.school === undefined || (data.school !== null && typeof data.school === "object" && !Array.isArray(data.school) &&
        (!Object.keys(data.school).length || Object.keys(cleanSchool(data.school)).length > 0));
      return progressOk && tasksOk && examOk && daysOk && reviewOk && schoolOk;
    }

    // Blob.text() нет в Safari до 14 и старых WebView: там читаем через FileReader
    function readText(blob) {
      if (blob.text) return blob.text();
      return new Promise(function (resolve, reject) {
        const reader = new FileReader();
        reader.onload = function () { resolve(reader.result); };
        reader.onerror = function () { reject(reader.error); };
        reader.readAsText(blob);
      });
    }

    document.querySelector("[data-dash-export]").addEventListener("click", function () {
      const backup = {
        format: "pyweb-progress-1",
        exported: new Date().toISOString(),
        progress: readObject("pyweb_progress"),
        tasks: readObject("pyweb_tasks"),
        exam: readJson("pyweb_exam", null)
      };
      // Пустые календарь и повторения не записываем: иначе файл стёр бы их на другом устройстве
      const days = cleanDays(readJson("pyweb_days", null));
      if (Object.keys(days).length) backup.days = days;
      const review = readReview();
      if (Object.keys(review).length) backup.review = review;
      const school = cleanSchool(readJson("pyweb_school", null));
      if (Object.keys(school).length) backup.school = school;
      const url = URL.createObjectURL(new Blob([JSON.stringify(backup, null, 2)], { type: "application/json" }));
      const link = el("a", { href: url, download: "pyweb-progress.json" });
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
      message.textContent = t("Файл pyweb-progress.json сохранён. Откройте эту страницу на другом устройстве и загрузите его.");
    });

    file.addEventListener("change", function () {
      const chosen = file.files[0];
      if (!chosen) return;

      readText(chosen).then(function (text) {
        const data = JSON.parse(text);
        if (!validBackup(data)) throw new Error("format");
        // Засчитываются только задачи со значением true: {"greet": false} — не решённая задача
        const tasks = {};
        Object.keys(data.tasks).forEach(function (id) { if (data.tasks[id] === true) tasks[id] = true; });
        // Файл заменяет прогресс целиком: нет теста в файле — нет и здесь
        const values = { pyweb_progress: data.progress, pyweb_tasks: tasks, pyweb_exam: data.exam };
        // Файл без календаря, повторений или тестов курса для школы — старый или с устройства, где их ещё нет: здешние не трогаем
        if (data.days) values.pyweb_days = cleanDays(data.days);
        if (data.review) values.pyweb_review = cleanReview(data.review);
        if (data.school) values.pyweb_school = cleanSchool(data.school);
        const saved = replaceAll(values);
        render();
        message.textContent = saved ? t("Прогресс загружен.") : t("Не удалось сохранить прогресс: память браузера переполнена или запрещена.");
      }).catch(function () {
        message.textContent = t("Это не файл прогресса PyWeb Guide. Текущий прогресс не изменён.");
      }).finally(function () {
        file.value = "";
      });
    });

    render();
    // «Назад» может вернуть страницу из памяти браузера, а задачу тем временем решили
    window.addEventListener("pageshow", function (event) { if (event.persisted) render(); });
    // Задачу решили в другой вкладке
    window.addEventListener("storage", function (event) {
      if (event.key === null || ["pyweb_progress", "pyweb_tasks", "pyweb_exam", "pyweb_days", "pyweb_review", "pyweb_school"].indexOf(event.key) !== -1) render();
    });
  }

  /* ---------- Финальный тест и сертификат ---------- */
  const examForm = document.getElementById("exam-form");

  if (examForm) {
    const PASS = EXAM_TOTAL * 4 / 5;
    const certificate = document.getElementById("certificate");
    const nameInput = document.getElementById("cert-name");
    const canvas = document.getElementById("cert-canvas");
    const download = document.getElementById("cert-download");
    const getButton = document.getElementById("cert-get");
    const certBody = document.getElementById("cert-body");
    const share = document.getElementById("cert-share");
    const shareStatus = document.getElementById("cert-share-status");
    const SITE = "pywebguide.github.io";
    let score = 0;
    let when = new Date();
    // Итоговый тест курса для школы (school-40.html) устроен так же. У его формы есть data-store="school":
    // результат хранится отдельно, а подписи сертификата написаны на самой странице
    const forSchool = examForm.dataset.store === "school";
    const certText = examForm.dataset.certText || t("прошёл(ла) финальный тест курса «Python для веб-разработки»");
    const shareText = examForm.dataset.shareText || t("Я прошёл(ла) финальный тест курса «Python для веб-разработки» на PyWeb Guide");

    function bestResult() {
      return forSchool ? readObject("pyweb_school").final || null : readJson("pyweb_exam", null);
    }

    function saveResult(result) {
      if (!forSchool) return writeJson("pyweb_exam", result);
      const all = readObject("pyweb_school");
      all.final = result;
      return writeJson("pyweb_school", all);
    }

    // Курс для школы открывает сертификат ещё и за проект: условие проверяет school.js.
    // Если school.js не загрузился, условие не проверено, и сертификат остаётся закрытым
    function allowed() {
      return !forSchool || Boolean(window.pywebSchoolReady && window.pywebSchoolReady());
    }

    // Шрифт заголовков как на картинках превью (assets/og): Sofia Sans Extra Condensed, а для казахских букв
    // (ә ғ қ ң ө ұ ү һ і) — Fira Sans Extra Condensed: в Sofia их нет. Казахское имя бывает и на русской странице,
    // поэтому Fira стоит в списке вторым и подхватывает недостающие буквы
    const display = LANG === "kk"
      ? '"Fira Sans Extra Condensed", "Sofia Sans Extra Condensed", Impact, sans-serif'
      : '"Sofia Sans Extra Condensed", "Fira Sans Extra Condensed", Impact, sans-serif';
    const body = "Onest, Arial, sans-serif";

    // Canvas рисует только уже загруженными шрифтами: перед рисованием загружаем нужные буквы
    function fontsFor(name) {
      if (!document.fonts) return Promise.resolve();
      const sample = t("СЕРТИФИКАТ О ПРОХОЖДЕНИИ") + " PYWEB GUIDE " + name;
      return Promise.all([
        document.fonts.load('900 100px "Sofia Sans Extra Condensed"', sample),
        document.fonts.load('900 100px "Fira Sans Extra Condensed"', sample),
        document.fonts.load("500 30px Onest", certText + name),
        document.fonts.load("700 30px Onest", "0123456789")
      ]).catch(function () {});
    }

    // Самый крупный размер до max, при котором текст помещается в ширину
    function fit(ctx, text, weight, max, min, width, family) {
      let size = max;
      ctx.font = weight + " " + size + "px " + family;
      while (ctx.measureText(text).width > width && size > min) {
        size -= 2;
        ctx.font = weight + " " + size + "px " + family;
      }
      return size;
    }

    // Перенос по словам: строки не шире width
    function lines(ctx, text, width) {
      const out = [];
      let line = "";
      text.split(" ").forEach(function (word) {
        const next = line ? line + " " + word : word;
        if (line && ctx.measureText(next).width > width) {
          out.push(line);
          line = word;
        } else {
          line = next;
        }
      });
      if (line) out.push(line);
      return out;
    }

    /* Сертификат 1200×630 в стиле превью сайта: жёлтое поле, крупный чёрный заголовок слева,
       розовая полоса снизу с названием и адресом сайта */
    function draw() {
      const ctx = canvas.getContext("2d");
      const name = nameInput.value.trim() || t("Ваше имя");
      const date = when.toLocaleDateString(window.pywebLocale || "ru-RU");
      const w = canvas.width;
      const h = canvas.height;
      const pad = 64;
      const band = 150;

      ctx.fillStyle = "#ffd249";
      ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = "#0a0a0a";
      ctx.textAlign = "left";
      ctx.textBaseline = "alphabetic";

      fit(ctx, t("СЕРТИФИКАТ О ПРОХОЖДЕНИИ"), "900", 52, 30, w - 2 * pad, display);
      ctx.fillText(t("СЕРТИФИКАТ О ПРОХОЖДЕНИИ"), pad, 96);

      // Имя — главное на картинке, как заголовок на превью страниц
      fit(ctx, name, "900", 150, 48, w - 2 * pad, display);
      ctx.fillText(name, pad, 240);

      ctx.font = "500 34px " + body;
      let y = 310;
      lines(ctx, certText, w - 2 * pad).forEach(function (line) {
        ctx.fillText(line, pad, y);
        y += 44;
      });
      ctx.font = "700 34px " + body;
      ctx.fillText(t("Результат: {s} из {n} · {d}", { s: score, n: EXAM_TOTAL, d: date }), pad, y + 8);

      ctx.fillStyle = "#ffc4ef";
      ctx.fillRect(0, h - band, w, band);
      ctx.fillStyle = "#0a0a0a";
      ctx.font = "900 64px " + display;
      ctx.fillText("PYWEB GUIDE", pad, h - 52);
      ctx.textAlign = "right";
      ctx.font = "500 26px " + body;
      ctx.fillText(t("Учебный сертификат, не официальный документ"), w - pad, h - 92);
      ctx.font = "500 30px " + body;
      ctx.fillText(SITE, w - pad, h - 48);
      ctx.textAlign = "left";
    }

    function redraw() {
      return fontsFor(nameInput.value.trim()).then(draw);
    }

    function hideCertificate() {
      certificate.hidden = true;
      certBody.hidden = true;
      getButton.hidden = false;
      shareStatus.textContent = "";
    }

    // Сертификат курса для школы держится на лучшем сохранённом результате: неудачная пересдача его не отнимает
    function closeCertificate() {
      if (!forSchool || !window.pywebExam.reopen()) hideCertificate();
    }

    getButton.addEventListener("click", function () {
      getButton.hidden = true;
      certBody.hidden = false;
      track("certificate");
      redraw();
      nameInput.focus();
    });

    // Ссылка, которой делятся: страница теста на языке страницы (canonical), а не адрес из строки браузера
    function shareUrl() {
      const canonical = document.querySelector('link[rel="canonical"]');
      return canonical ? canonical.href : location.href.split("#")[0];
    }

    function copyLink(url) {
      const done = function () { shareStatus.textContent = t("Ссылка на тест скопирована: {x}", { x: url }); };
      const fail = function () { shareStatus.textContent = t("Скопируйте ссылку: {x}", { x: url }); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(done, fail);
      else fail();
    }

    share.addEventListener("click", function () {
      const url = shareUrl();
      shareStatus.textContent = "";
      if (!navigator.share) {
        copyLink(url);
        return;
      }
      draw();
      canvas.toBlob(function (blob) {
        const data = { title: "PyWeb Guide", text: shareText, url: url };
        // Картинку прикладываем, если система умеет делиться файлами (телефоны); иначе только ссылка.
        // blob бывает null на старых телефонах при нехватке памяти — тогда тоже только ссылка
        if (blob) try {
          const file = new File([blob], "pyweb-certificate.png", { type: "image/png" });
          if (navigator.canShare && navigator.canShare({ files: [file] })) data.files = [file];
        } catch (error) { /* старый браузер без File: делимся ссылкой */ }
        navigator.share(data).catch(function (error) {
          // Человек закрыл окно — ничего не делаем; другая ошибка — копируем ссылку
          if (!error || error.name !== "AbortError") copyLink(url);
        });
      });
    });

    examForm.addEventListener("submit", function () {
      const groups = examForm.querySelectorAll("fieldset[data-answer]");
      let right = 0;
      let answered = 0;

      groups.forEach(function (group) {
        const chosen = group.querySelector("input:checked");
        if (!chosen) return;
        answered++;
        if (chosen.value === group.dataset.answer) right++;
      });

      if (answered < groups.length) {
        closeCertificate();
        return;
      }

      score = right;
      when = new Date();
      // Лучший результат сравнивается в долях: старый результат мог быть из 15 вопросов
      const previous = bestResult();
      if (!previous || typeof previous.best !== "number" || right / EXAM_TOTAL > previous.best / examTotal(previous)) {
        saveResult({ best: right, total: EXAM_TOTAL, date: when.toISOString() });
      }
      document.dispatchEvent(new CustomEvent("pyweb:exam", { detail: { right: right, total: EXAM_TOTAL } }));

      if (right < PASS || !allowed()) {
        closeCertificate();
        return;
      }
      certificate.hidden = false;
      if (!certBody.hidden) redraw();
    });

    examForm.addEventListener("reset", closeCertificate);
    nameInput.addEventListener("input", redraw);

    const printButton = document.getElementById("cert-print-btn");
    if (printButton) {
      printButton.addEventListener("click", function () {
        certificatePrint.print(nameInput.value.trim(), score, when.toLocaleDateString(window.pywebLocale || "ru-RU"), EXAM_TOTAL, certText);
      });
    }

    // Сертификат курса для школы открывается и при следующем заходе: по лучшему сохранённому результату
    window.pywebExam = {
      reopen: function () {
        const best = bestResult();
        if (!examPassed(best) || !allowed()) return false;
        score = best.best;
        when = best.date && !isNaN(new Date(best.date)) ? new Date(best.date) : new Date();
        certificate.hidden = false;
        return true;
      }
    };

    download.addEventListener("click", function () {
      draw();
      canvas.toBlob(function (blob) {
        // На старых телефонах при нехватке памяти blob бывает null
        if (!blob) return;
        const url = URL.createObjectURL(blob);
        const link = el("a", { href: url, download: "pyweb-certificate.png" });
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
      });
    });
  }

  // Кнопки запуска уже на месте: можно следить за примерами и готовить Python заранее
  warmPython(
    Array.prototype.slice.call(document.querySelectorAll('.code-block[data-run="python"], #playground, .task[data-task]')),
    Array.prototype.slice.call(document.querySelectorAll('.code-block[data-run="python"] .run-btn, #playground [data-run-code], .task [data-check]'))
  );
})();
