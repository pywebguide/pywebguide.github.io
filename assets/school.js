/* Курс «Python мектепке» (school.html, school-1…40.html, school-test-1…3.html): страница курса, отметка урока,
   пробные тесты на время и условие сертификата. Запуск кода, проверка задач и сам сертификат — в features.js.
   Страницы собирает tools/build_course.py; здесь нет текста уроков, только подписи.
   Память браузера: отметки уроков — pyweb_progress.school, решённые задачи — pyweb_tasks (school-…),
   результаты тестов — pyweb_school {"tests": {"1": {best, total, date}}, "final": {…}},
   начатые тесты — pyweb_school_run {"1": {"start": 1766600000000, "answers": {…}}} */
(function () {
  "use strict";

  const KK = document.documentElement.lang === "kk";
  const PASS = 16;

  // Подписи на двух языках рядом: английской версии у курса нет
  function say(kk, ru, vars) {
    return (KK ? kk : ru).replace(/\{(\w+)\}/g, function (match, key) {
      return vars && key in vars ? String(vars[key]) : match;
    });
  }

  function read(key) {
    try {
      const value = JSON.parse(localStorage.getItem(key));
      return value !== null && typeof value === "object" && !Array.isArray(value) ? value : {};
    } catch (error) {
      return {};
    }
  }

  function write(key, value) {
    try {
      if (value === null) localStorage.removeItem(key);
      else localStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch (error) {
      return false; // память браузера запрещена или полна: курс работает, но не запоминает
    }
  }

  // Прогресс изменили в другой вкладке, или страницу вернула кнопка «Назад»: показать свежие данные
  function onOutsideChange(render) {
    window.addEventListener("storage", render);
    window.addEventListener("pageshow", function (event) { if (event.persisted) render(); });
  }

  function doneLessons() {
    const list = read("pyweb_progress").school;
    return Array.isArray(list) ? list : [];
  }

  function solved(ids) {
    const tasks = read("pyweb_tasks");
    return ids.filter(function (id) { return tasks[id] === true; }).length;
  }

  // Номера задач урока идут подряд: school-5-1, school-5-2…
  function lessonIds(lesson, count) {
    return Array.from({ length: count }, function (item, i) { return "school-" + lesson + "-" + (i + 1); });
  }

  /* ---------- Страница курса ---------- */
  const board = document.querySelector("[data-school]");

  if (board) {
    const more = document.querySelector("[data-school-next]");
    const startLabel = more ? more.textContent : "";

    const renderBoard = function () {
      const done = doneLessons();
      let next = null;

      board.querySelectorAll("[data-lesson]").forEach(function (item) {
        const n = item.dataset.lesson;
        const total = Number(item.dataset.count);
        const count = solved(lessonIds(n, total));
        const passed = done.indexOf(n) !== -1;
        const link = item.querySelector("a");
        let state = item.querySelector(".lesson-state");
        item.classList.toggle("is-done", passed);
        if (!state) {
          state = document.createElement("small");
          state.className = "lesson-state";
          link.appendChild(state);
        }
        state.textContent = passed && count === total
          ? say("Өтілді, есептер: {d} / {n}", "Пройден, задачи: {d} из {n}", { d: count, n: total })
          : passed ? say("Өтілді, шешілген есеп: {d} / {n}", "Пройден, решено задач: {d} из {n}", { d: count, n: total })
            : count ? say("Шешілген есеп: {d} / {n}", "Решено задач: {d} из {n}", { d: count, n: total })
              : say("{n} есеп", "Задач: {n}", { n: total });
        if (!passed && !next) next = item;
      });

      board.querySelectorAll("[data-block]").forEach(function (block) {
        const items = block.querySelectorAll("[data-lesson]");
        const count = block.querySelectorAll(".is-done").length;
        const line = block.querySelector("[data-block-count]");
        if (line) line.textContent = say("Өтілгені: {d} / {n}", "Пройдено: {d} из {n}", { d: count, n: items.length });
      });

      if (more && next) {
        const link = next.querySelector("a");
        more.href = link.getAttribute("href");
        more.textContent = done.length
          ? say("Жалғастыру: {n}-сабақ", "Продолжить: урок {n}", { n: next.dataset.lesson })
          : startLabel;
      }

      const tests = read("pyweb_school").tests || {};
      board.querySelectorAll("[data-test-result]").forEach(function (item) {
        const result = tests[item.dataset.testResult];
        item.textContent = result && typeof result.best === "number"
          ? say("Үздік нәтиже: {d} / {n} балл", "Лучший результат: {d} из {n} баллов", { d: result.best, n: result.total })
          : say("Әлі тапсырылған жоқ", "Ещё не сдан");
      });
    };

    renderBoard();
    onOutsideChange(renderBoard);
    // «Сбросить прогресс» снимает отметки уроков: script.js уже записал их, когда событие дошло сюда
    document.addEventListener("click", function (event) {
      if (event.target.closest("[data-progress-reset]")) setTimeout(renderBoard, 0);
    });
  }

  /* ---------- Урок: сам отмечается пройденным, когда решены все задачи ---------- */
  const lesson = document.querySelector("[data-school-lesson]");

  if (lesson) {
    const tasks = Array.prototype.slice.call(document.querySelectorAll(".task[data-task]"));
    const ids = tasks.map(function (task) { return task.dataset.task; });
    const box = document.querySelector('input[data-step="' + lesson.dataset.schoolLesson + '"]');
    const line = document.querySelector("[data-lesson-solved]");

    const renderSolved = function () {
      const count = solved(ids);
      if (line) line.textContent = say("Шешілгені: {d} / {n}", "Решено: {d} из {n}", { d: count, n: ids.length });
      // В уроках проекта хватает общих задач и одного из вариантов: А (игра) или Ә (бот)
      const finished = function (kind) {
        const own = tasks.filter(function (task) { return (task.dataset.project || "") === kind; }).map(function (task) { return task.dataset.task; });
        return solved(own) === own.length;
      };
      const both = tasks.some(function (task) { return task.dataset.project; });
      return finished("") && (!both || finished("a") || finished("b"));
    };

    renderSolved();
    onOutsideChange(renderSolved);
    document.addEventListener("pyweb:solved", function () {
      // click(), а не checked: отметку сохраняет обработчик в script.js
      if (renderSolved() && ids.length && box && !box.checked) box.click();
      renderCertificate();
    });
  }

  /* ---------- Сертификат: итоговый тест и задачи одного из двух проектов ---------- */
  const conditions = document.querySelector("[data-school-conditions]");

  function projects() {
    return ["a", "b"].map(function (kind) {
      const ids = conditions.dataset[kind].split(" ");
      return { count: solved(ids), total: ids.length };
    });
  }

  function renderCertificate() {
    if (!conditions) return;
    const best = read("pyweb_school").final;
    const points = best && typeof best.best === "number" ? best.best : 0;
    const both = projects();
    const lines = [
      { ok: points >= PASS, text: say("Қорытынды тест: {d} / 20, кемінде {p} керек", "Итоговый тест: {d} из 20, нужно не меньше {p}", { d: points, p: PASS }) },
      { ok: both.some(function (item) { return item.count === item.total; }),
        text: say("Жоба есептері: А нұсқасы {a} / {n}, Ә нұсқасы {b} / {m}. Бір нұсқаны толық шешсеңіз жетеді",
          "Задачи проекта: вариант А — {a} из {n}, вариант Б — {b} из {m}. Достаточно полностью решить один вариант",
          { a: both[0].count, n: both[0].total, b: both[1].count, m: both[1].total }) }
    ];
    conditions.textContent = "";
    lines.forEach(function (item) {
      const row = document.createElement("li");
      const mark = document.createElement("strong");
      mark.textContent = item.ok ? say("Орындалды. ", "Готово. ") : say("Әлі жоқ. ", "Ещё нет. ");
      row.appendChild(mark);
      row.appendChild(document.createTextNode(item.text));
      conditions.appendChild(row);
    });
    if (window.pywebExam) window.pywebExam.reopen();
  }

  if (conditions) {
    window.pywebSchoolReady = function () {
      return projects().some(function (item) { return item.count === item.total; });
    };
    renderCertificate();
    onOutsideChange(renderCertificate);
    document.addEventListener("pyweb:exam", renderCertificate);
  }

  /* ---------- Пробный тест на время ---------- */
  const test = document.getElementById("school-test");
  if (!test) return;

  const RUN = "pyweb_school_run";
  const id = test.dataset.test;
  const limit = Number(test.dataset.minutes) * 60000;
  const groups = Array.prototype.slice.call(test.querySelectorAll("fieldset[data-type]"));
  const intro = document.querySelector("[data-test-intro]");
  const begin = document.querySelector("[data-test-start]");
  const clock = document.querySelector("[data-test-clock]");
  const timeLine = clock.querySelector("[data-test-time]");
  const countLine = clock.querySelector("[data-test-count]");
  const spoken = document.querySelector("[data-test-spoken]");
  const result = document.querySelector("[data-test-summary]");
  const again = document.querySelector("[data-test-again]");
  const finish = test.querySelector("[data-test-finish]");
  const finishLabel = finish.textContent;
  let timer = 0;
  let started = 0;
  let running = false;
  let asked = false;
  let warned = {};

  // У каждого теста свой черновик: начатый второй тест не стирает ответы первого
  function readRun() {
    const run = read(RUN)[id];
    return run !== null && typeof run === "object" && typeof run.start === "number" ? run : null;
  }

  function writeRun(run) {
    const all = read(RUN);
    if (run) all[id] = run;
    else delete all[id];
    write(RUN, Object.keys(all).length ? all : null);
  }

  function answerOf(group) {
    if (group.dataset.type === "match") {
      const values = Array.prototype.map.call(group.querySelectorAll("select"), function (field) { return field.value; });
      return values.some(Boolean) ? values.join(",") : "";
    }
    return Array.prototype.map.call(group.querySelectorAll("input:checked"), function (field) { return field.value; }).join("");
  }

  function restoreAnswer(group, value) {
    if (group.dataset.type === "match") {
      const values = String(value || "").split(",");
      group.querySelectorAll("select").forEach(function (field, i) { field.value = values[i] || ""; });
      return;
    }
    group.querySelectorAll("input").forEach(function (field) { field.checked = String(value || "").indexOf(field.value) !== -1; });
  }

  // Баллы: один ответ — 0 или 1; несколько ответов — 2 без ошибок, 1 при одной ошибке; соответствие — по баллу за пару
  function pointsOf(group) {
    const given = answerOf(group);
    const right = group.dataset.answer;
    if (group.dataset.type === "match") {
      const values = given.split(",");
      return right.split(",").filter(function (value, i) { return values[i] === value; }).length;
    }
    if (group.dataset.type === "many") {
      if (!given) return 0;
      const wrong = given.split("").filter(function (letter) { return right.indexOf(letter) === -1; }).length +
        right.split("").filter(function (letter) { return given.indexOf(letter) === -1; }).length;
      return Math.max(0, 2 - wrong);
    }
    return given === right ? 1 : 0;
  }

  function maxOf(group) {
    return group.dataset.type === "one" ? 1 : 2;
  }

  // Часы телефона могли перевести назад: времени от этого больше не становится
  function left() {
    return Math.min(limit, Math.max(0, started + limit - Date.now()));
  }

  function tick() {
    const ms = left();
    const seconds = Math.ceil(ms / 1000);
    timeLine.textContent = Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
    clock.classList.toggle("is-late", ms <= 5 * 60000);
    [10, 5, 1].forEach(function (minutes) {
      if (warned[minutes] || ms > minutes * 60000 || ms <= (minutes - 1) * 60000) return;
      warned[minutes] = true;
      spoken.textContent = say("{n} минут қалды", "Осталось минут: {n}", { n: minutes });
    });
    if (!ms) complete(true);
  }

  function answersNow() {
    const answers = {};
    groups.forEach(function (group, i) {
      const value = answerOf(group);
      if (value) answers[i + 1] = value;
    });
    countLine.textContent = say("Жауап берілді: {d} / {n}", "Отвечено: {d} из {n}", { d: Object.keys(answers).length, n: groups.length });
    return answers;
  }

  // Список на телефоне может сообщить о выборе уже после конца теста: такой ответ не сохраняем
  function save() {
    if (!running) return;
    asked = false;
    finish.textContent = finishLabel;
    writeRun({ start: started, answers: answersNow() });
  }

  function lock(on) {
    test.querySelectorAll("input, select").forEach(function (field) { field.disabled = on; });
    finish.hidden = on;
  }

  function restore(run) {
    started = run ? Math.min(run.start, Date.now()) : Date.now();
    groups.forEach(function (group, i) { restoreAnswer(group, run && run.answers ? run.answers[i + 1] : ""); });
  }

  function open(run) {
    running = true;
    warned = {};
    restore(run);
    intro.hidden = true;
    result.hidden = true;
    test.hidden = false;
    clock.hidden = false;
    lock(false);
    save();
    clearInterval(timer);
    timer = setInterval(tick, 500);
    tick();
  }

  function clean() {
    groups.forEach(function (group) {
      group.classList.remove("is-right", "is-half", "is-wrong");
      group.querySelector(".check-explain").hidden = true;
      group.querySelector(".test-points").hidden = true;
      group.querySelectorAll(".quiz-option, .match-row").forEach(function (row) { row.classList.remove("is-right", "is-wrong"); });
    });
  }

  function mark(group) {
    const points = pointsOf(group);
    const max = maxOf(group);
    const line = group.querySelector(".test-points");
    const right = group.dataset.answer;
    group.classList.add(points === max ? "is-right" : points ? "is-half" : "is-wrong");
    line.hidden = false;
    line.textContent = say("{d} / {n} балл", "Баллов: {d} из {n}", { d: points, n: max });
    group.querySelector(".check-explain").hidden = false;
    group.querySelectorAll(".quiz-option").forEach(function (row) {
      const field = row.querySelector("input");
      if (right.indexOf(field.value) !== -1) row.classList.add("is-right");
      else if (field.checked) row.classList.add("is-wrong");
    });
    group.querySelectorAll(".match-row").forEach(function (row, i) {
      row.classList.add(row.querySelector("select").value === right.split(",")[i] ? "is-right" : "is-wrong");
    });
    return points;
  }

  function complete(late) {
    running = false;
    clearInterval(timer);
    clean();
    const total = groups.reduce(function (sum, group) { return sum + maxOf(group); }, 0);
    const weak = {};
    const score = groups.reduce(function (sum, group) {
      const points = mark(group);
      if (points < maxOf(group)) weak[group.dataset.lesson] = true;
      return sum + points;
    }, 0);
    const minutes = Math.min(Math.max(1, Math.ceil((Date.now() - started) / 60000)), limit / 60000);
    writeRun(null);
    lock(true);
    clock.hidden = true;

    const all = read("pyweb_school");
    const tests = all.tests !== null && typeof all.tests === "object" && !Array.isArray(all.tests) ? all.tests : {};
    let saved = true;
    if (!tests[id] || typeof tests[id].best !== "number" || score > tests[id].best) {
      tests[id] = { best: score, total: total, date: new Date().toISOString() };
      all.tests = tests;
      saved = write("pyweb_school", all);
    }

    result.hidden = false;
    result.querySelector("[data-test-score]").textContent = say("{d} / {n} балл", "{d} из {n} баллов", { d: score, n: total });
    result.querySelector("[data-test-note]").textContent = (late ? say("Уақыт бітті, жауаптар өзі тексерілді. ", "Время вышло, ответы проверены автоматически. ") : "") +
      say("Жұмсалған уақыт: {m} мин. Үздік нәтиже: {b} балл.", "Потрачено минут: {m}. Лучший результат: {b}.", { m: minutes, b: tests[id].best }) +
      (saved ? "" : say(" Нәтиже сақталмады: браузер жады толы немесе тыйым салынған.", " Результат не сохранился: память браузера переполнена или запрещена."));
    const list = result.querySelector("[data-test-weak]");
    const lessons = Object.keys(weak).sort(function (a, b) { return a - b; });
    list.textContent = "";
    result.querySelector("[data-test-weak-title]").hidden = !lessons.length;
    lessons.forEach(function (n) {
      const row = document.createElement("li");
      const link = document.createElement("a");
      const source = test.querySelector('fieldset[data-lesson="' + n + '"] .check-explain a');
      link.href = "school-" + n + ".html";
      link.textContent = source ? source.textContent : say("{n}-сабақ", "Урок {n}", { n: n });
      row.appendChild(link);
      list.appendChild(row);
    });
    result.scrollIntoView({ block: "start" });
    result.focus();
    if (window.pywebTrack) window.pywebTrack("school-test-" + id);
  }

  intro.hidden = false;
  test.hidden = true;
  function toIntro() {
    clean();
    result.hidden = true;
    test.hidden = true;
    clock.hidden = true;
    intro.hidden = false;
  }

  begin.addEventListener("click", function () {
    clean();
    open(null);
    test.scrollIntoView({ block: "start" });
    // Кнопка скрылась вместе с вступлением: без этого фокус ушёл бы в начало страницы
    groups[0].tabIndex = -1;
    groups[0].focus({ preventScroll: true });
  });
  again.addEventListener("click", function () {
    toIntro();
    begin.focus();
  });
  test.addEventListener("change", save);
  test.addEventListener("submit", function (event) {
    event.preventDefault();
    const empty = groups.length - Object.keys(answersNow()).length;
    // Случайное нажатие не должно обрывать тест: пока есть вопросы без ответа, просим нажать ещё раз
    if (empty && !asked) {
      asked = true;
      finish.textContent = say("Жауапсыз сұрақ: {n}. Аяқтау үшін тағы басыңыз", "Без ответа: {n}. Нажмите ещё раз, чтобы завершить", { n: empty });
      spoken.textContent = finish.textContent;
      return;
    }
    complete(false);
  });

  // Тот же тест открыт в двух вкладках: ответы общие, а законченный в одной закрывается и в другой
  window.addEventListener("storage", function (event) {
    if (!running || (event.key !== null && event.key !== RUN)) return;
    const run = readRun();
    if (run) {
      restore(run);
      answersNow();
      return;
    }
    running = false;
    clearInterval(timer);
    toIntro();
  });

  // Страницу перезагрузили во время теста: время идёт дальше, ответы на месте. Время вышло — тест проверяется сразу
  const run = readRun();
  if (run) open(run);
})();
