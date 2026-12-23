/* Регрессии практики на настоящей странице, с локальным Pyodide и checker.py.
   Нужны Playwright и Chromium, как для check_js.cjs; другой Chromium — через CHROMIUM_PATH.

     node tools/check_practice.cjs         # ru, kk, en
     node tools/check_practice.cjs kk      # один язык */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "..");
const SITE = "https://pywebguide.github.io";
const TYPES = { ".wasm": "application/wasm", ".js": "text/javascript", ".woff2": "font/woff2" };

const only = process.argv.slice(2).filter(arg => ["ru", "kk", "en"].includes(arg));
const LANGS = only.length ? only : ["ru", "kk", "en"];

async function localFiles(route) {
  const url = new URL(route.request().url());
  const file = path.resolve(ROOT, "." + decodeURIComponent(url.pathname));
  if (url.origin !== SITE || !file.startsWith(ROOT + path.sep)) return route.abort();
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) return route.fulfill({ status: 404, body: "" });
  return route.fulfill({ path: file, contentType: TYPES[path.extname(file)] });
}

async function practice(browser, touch, lang) {
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 }, isMobile: touch, hasTouch: touch, serviceWorkers: "block"
  });
  try {
    await context.route("**/*", localFiles);
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    const task = page.locator('[data-task="greet"]');
    const area = task.locator("textarea");
    const output = task.locator(".run-output");
    const check = task.locator("[data-check]");
    const reset = task.locator("[data-reset]");
    const restore = task.locator("[data-restore]");
    const level = page.locator("[data-filter-level]");
    const state = page.locator("[data-filter-state]");
    const visible = page.locator(".task:not([hidden])");
    const total = page.locator("[data-tasks-count]");
    const press = button => touch ? button.tap() : button.click();
    const ready = async () => {
      await task.locator(".code-hint").waitFor({ state: "attached" });
      await page.evaluate(() => document.fonts.ready);
      await page.waitForFunction(() => innerWidth === 390 && document.documentElement.scrollWidth === 390);
    };
    const reload = async () => { await page.reload(); await ready(); };
    const cleared = async () => {
      assert.equal(await output.isVisible(), false);
      assert.equal(await output.locator(".run-status").textContent(), "");
      assert.equal(await task.locator(".is-ok").count(), 0);
    };
    await page.goto(SITE + "/" + (lang === "ru" ? "" : lang + "/") + "practice.html#basics");
    await ready();
    assert.equal(await page.evaluate(() => innerWidth), 390);
    assert.equal(await page.evaluate(() => matchMedia("(pointer: fine)").matches), !touch);
    const all = await visible.count();
    const easy = await page.locator('.task[data-level="easy"]').count();
    const starter = await area.inputValue();
    const good = await task.locator(".solution code").textContent();
    const bad = "def greet(name):\n    return 'test'";
    assert.equal(await restore.isVisible(), false);
    // Страница открыта по якорю, и браузер ещё плавно едет к разделу: ждём, пока прокрутка остановится.
    await page.evaluate(() => new Promise(resolve => {
      let still = 0, last = -1;
      (function wait() {
        still = scrollY === last ? still + 1 : 0;
        last = scrollY;
        if (still < 12) requestAnimationFrame(wait); else resolve();
      })();
    }));
    // Клик по исходным координатам, без повторного наведения после blur.
    await area.evaluate(a => window.scrollBy({ top: a.getBoundingClientRect().top - 190, behavior: "instant" }));
    await task.evaluate(n => Promise.all(n.getAnimations().map(a => a.finished)));
    await area.fill(good);
    assert(await area.evaluate(a => document.activeElement === a));
    assert.equal(await task.locator(".code-hint").isVisible(), !touch);
    const rect = await check.boundingBox();
    const x = rect.x + rect.width / 2, y = rect.y + rect.height / 2;
    assert(await check.evaluate((button, pos) => document.elementFromPoint(pos.x, pos.y) === button, { x, y }));
    if (touch) await page.touchscreen.tap(x, y);
    else await page.mouse.click(x, y, { delay: 50 });
    await task.locator(".run-output.is-ok").waitFor({ timeout: 30000 });
    console.log(lang, touch ? "touch" : "mouse", "first check OK");
    assert.equal(await total.textContent(), "1");

    await area.fill(bad);
    await cleared();
    await press(check);
    await task.locator(".run-output.is-error").waitFor();
    assert.equal(await total.textContent(), "1");
    await reload();
    assert.equal(await area.inputValue(), bad);
    assert.equal(await total.textContent(), "1");
    await press(restore);
    assert.equal(await area.inputValue(), good);
    await cleared();
    await reload();
    assert.equal(await area.inputValue(), good);
    await press(restore);
    assert.equal(await area.inputValue(), bad);
    await press(restore);
    await press(check);
    await task.locator(".run-output.is-ok").waitFor();
    await press(reset);
    await press(reset);
    assert.equal(await area.inputValue(), starter);
    await cleared();
    await reload();
    assert.equal(await area.inputValue(), starter);
    await press(restore);
    assert.equal(await area.inputValue(), good);
    await press(check);
    await task.locator(".run-output.is-ok").waitFor();
    await area.focus();
    await page.keyboard.press("Tab");
    await cleared();
    const indent = await area.inputValue();
    assert.equal(indent.length, good.length + 4);
    await reload();
    assert.equal(await area.inputValue(), indent);

    // Правки во время работы Python не получают результат старого запуска.
    await area.fill("import time\ntime.sleep(1.5)\n" + good);
    // Правку вносит сама страница, когда кнопка сменила подпись: на медленной машине fill() мог бы опоздать.
    await task.evaluate((node, text) => {
      const field = node.querySelector("textarea");
      new MutationObserver((changes, observer) => {
        observer.disconnect();
        field.value = text;
        field.dispatchEvent(new Event("input", { bubbles: true }));
      }).observe(node.querySelector("[data-check]"), { childList: true });
    }, bad);
    await press(check);
    await page.waitForFunction(text => document.querySelector('[data-task="greet"] textarea').value === text, bad);
    await task.locator("[data-check]:enabled").waitFor();
    await cleared();
    await press(restore);
    assert.equal(await area.inputValue(), good);

    await state.selectOption("solved");
    assert.equal(await visible.count(), 1);
    assert.equal(await task.isVisible(), true);
    await level.selectOption("hard");
    assert.equal(await visible.count(), 0);
    assert.equal(await page.locator(".task-section:visible").count(), 0);
    assert.equal(await page.locator(".page-toc").isVisible(), false);
    assert(await page.locator("[data-filter-count]").innerText());
    await state.selectOption("unsolved");
    assert.equal(await visible.count(), await page.locator('.task[data-level="hard"]').count());
    await level.selectOption("easy");
    assert.equal(await visible.count(), easy - 1);
    assert.equal(await task.isVisible(), false);
    assert.equal(await total.textContent(), "1");
    await press(page.locator("[data-clear-filters]"));
    assert.equal(await visible.count(), all);
    assert.equal(await area.inputValue(), good);

    // Решённая задача остаётся на месте вместе с ответом до следующего выбора фильтра: страница не прыгает.
    await level.selectOption("easy");
    await state.selectOption("unsolved");
    const id = await page.locator("#data .task:not([hidden])").first().getAttribute("data-task");
    const next = page.locator('[data-task="' + id + '"]');
    await next.locator("textarea").fill(await next.locator(".solution code").textContent());
    await next.locator("[data-check]").scrollIntoViewIfNeeded();
    const before = (await next.boundingBox()).y;
    await press(next.locator("[data-check]"));
    await next.locator(".run-output.is-ok").waitFor();
    assert.equal(await total.textContent(), "2");
    assert.equal(await next.isVisible(), true);
    assert(Math.abs((await next.boundingBox()).y - before) < 40);
    await level.selectOption("all");
    assert.equal(await next.isVisible(), false);
    assert.equal(await visible.count(), all - 2);
    await reload();
    assert.equal(await total.textContent(), "2");
    assert.equal(await area.inputValue(), good);
    assert.deepEqual(errors, []);
    console.log(lang, touch ? "touch" : "mouse", "390 px OK");
  } finally {
    await context.close();
  }
}

// Клавиатура, сохранность черновика, ссылки на скрытые разделы и кнопка «Назад» на широком экране.
async function desktop(browser, lang) {
  const context = await browser.newContext({ viewport: { width: 1366, height: 850 }, serviceWorkers: "block" });
  try {
    await context.route("**/*", localFiles);
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    const folder = SITE + "/" + (lang === "ru" ? "" : lang + "/");
    await page.goto(folder + "practice.html");
    const task = page.locator('[data-task="greet"]');
    const area = task.locator("textarea");
    const check = task.locator("[data-check]");
    const restore = task.locator("[data-restore]");
    const level = page.locator("[data-filter-level]");
    const visible = page.locator(".task:not([hidden])");
    const all = await visible.count();
    const good = await task.locator(".solution code").textContent();
    const focused = locator => locator.evaluate(node => document.activeElement === node);

    // Ничего ниже поля не сдвигается при потере фокуса: первый клик доходит до каждой кнопки.
    for (const selector of ["[data-check]", "[data-hint-next]", ".solution summary"]) {
      await page.reload();
      await task.locator(".code-hint").waitFor({ state: "attached" });
      await page.evaluate(() => document.fonts.ready.then(() => true));
      await area.evaluate(node => node.scrollIntoView({ block: "start", behavior: "instant" }));
      await task.evaluate(node => Promise.all(node.getAnimations().map(a => a.finished)));
      // Обычный focus() плавно прокручивает страницу, и клик пришёлся бы по старым координатам.
      await area.evaluate(node => node.focus({ preventScroll: true }));
      const target = task.locator(selector);
      await target.evaluate(node => node.addEventListener("click", () => { window.clicked = true; }));
      // На медленной машине страница после перезагрузки прокручивается ещё раз, и кнопка уходит за край окна
      // или под липкую шапку: тогда возвращаем её на место и снова ждём остановки.
      await target.evaluate(node => new Promise(done => {
        let last = NaN, still = 0, tries = 0;
        (function look() {
          const { left, top, height } = node.getBoundingClientRect();
          still = top === last ? still + 1 : 0;
          last = top;
          if (still >= 10 && tries < 10 && !node.contains(document.elementFromPoint(left + 20, top + height * 0.75))) {
            tries++;
            node.closest(".task").querySelector("textarea").scrollIntoView({ block: "start", behavior: "instant" });
            still = 0;
          }
          if (still >= 10) done(); else requestAnimationFrame(look);
        })();
      }));
      const place = await target.boundingBox();
      await page.mouse.click(place.x + 20, place.y + place.height * 0.75, { delay: 60 });
      assert.equal(await page.evaluate(() => window.clicked), true, "первый клик: " + selector);
    }
    await page.reload();

    // Esc, Tab, Enter: из редактора к кнопке; после проверки фокус остаётся на ней.
    await area.fill(good);
    await page.keyboard.press("Escape");
    await page.keyboard.press("Tab");
    assert(await focused(check));
    await page.keyboard.press("Enter");
    await task.locator(".run-output.is-ok").waitFor({ timeout: 30000 });
    assert(await focused(check));

    // Отложенный черновик не теряется, если возвращённое решение снова поправить.
    const draft = "# мой черновик";
    await area.fill(draft);
    await restore.click();
    assert(await focused(restore));
    await area.press("End");
    await area.pressSequentially("#");
    const edited = await area.inputValue();
    const label = await restore.textContent();
    await restore.click();
    assert.equal(await area.inputValue(), edited);
    assert.notEqual(await restore.textContent(), label);
    await area.focus();
    assert.equal(await restore.textContent(), label);
    // Safari не даёт нажатой кнопке фокус: ожидание снимает сама правка, без blur.
    await restore.evaluate(node => node.click());
    assert.notEqual(await restore.textContent(), label);
    await area.pressSequentially("#");
    assert.equal(await restore.textContent(), label);
    assert.equal(await restore.evaluate(node => node.classList.contains("is-armed")), false);
    await restore.click();
    await restore.click();
    assert.equal(await area.inputValue(), good);
    await page.reload();
    assert.equal(await area.inputValue(), good);
    await restore.click();
    assert.equal(await area.inputValue(), draft);

    // Отложенный код сдали как верный: новый черновик откладывается без лишнего вопроса.
    const second = good + "\n# 2";
    await area.fill(second);
    await restore.click();
    await area.fill(second);
    await check.click();
    await task.locator(".run-output.is-ok").waitFor();
    await area.fill(draft);
    await restore.click();
    assert.equal(await area.inputValue(), second);
    // Проверка закончилась, пока кнопка ждала подтверждения: ожидание снимается.
    await area.fill("import time\ntime.sleep(1.5)\n" + good);
    // Оба нажатия в одном такте страницы: на загруженной машине Python иначе успел бы закончить раньше.
    assert.equal(await task.evaluate(node => {
      node.querySelector("[data-check]").click();
      const button = node.querySelector("[data-restore]");
      button.click();
      return button.classList.contains("is-armed");
    }), true);
    await task.locator(".run-output.is-ok").waitFor();
    assert.equal(await restore.evaluate(node => node.classList.contains("is-armed")), false);
    await restore.click();
    assert.equal(await area.inputValue(), draft);

    // Ссылка приводит к своему разделу: дальнему, скрытому фильтром и при повторном нажатии.
    const follow = async hidden => {
      if (hidden) {
        await page.locator("[data-filter-state]").selectOption("solved");
        assert.equal(await page.locator("#ent").isVisible(), false);
      }
      await page.evaluate(() => {
        const link = document.createElement("a");
        link.href = "practice.html#ent-title";
        document.body.append(link);
        link.click();
        link.remove();
      });
      await page.waitForFunction(() => {
        const top = document.getElementById("ent-title").getBoundingClientRect().top;
        return top > document.querySelector(".site-header").getBoundingClientRect().bottom && top < innerHeight / 2;
      });
      assert.equal(await visible.count(), all);
    };
    await page.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
    await follow(false);
    await follow(true);

    // «Назад»: выбранный фильтр и список задач совпадают.
    await level.selectOption("hard");
    const hard = await visible.count();
    await page.goto(folder + "progress.html");
    await page.goBack();
    await page.waitForFunction(() => document.readyState === "complete");
    assert.equal(await visible.count(), await level.inputValue() === "hard" ? hard : all);
    // Браузер вернул выбор в списке без события change.
    await page.evaluate(() => {
      document.querySelector("[data-filter-level]").value = "hard";
      window.dispatchEvent(new Event("pageshow"));
    });
    assert.equal(await visible.count(), hard);
    assert.deepEqual(errors, []);
    console.log(lang, "desktop OK");
  } finally {
    await context.close();
  }
}

// До обновления сохранялись черновик и отметка «решено», но не исходный код верного ответа.
async function oldDraft(browser) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: "block" });
  try {
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    const pending = Promise.withResolvers();
    await context.route("**/*", async route => {
      if (route.request().url() === SITE + "/assets/checker.py") await pending.promise;
      return localFiles(route);
    });
    await page.goto(SITE + "/progress.html");
    const draft = "def greet(name):\n    return 'draft'";
    await page.evaluate(code => {
      localStorage.setItem("pyweb_tasks", JSON.stringify({ greet: true, "lesson-print": true }));
      localStorage.setItem("pyweb_task_greet", JSON.stringify(code));
      localStorage.setItem("pyweb_progress", JSON.stringify({ start: ["1"] }));
    }, draft);
    await page.goto(SITE + "/practice.html#basics");
    const task = page.locator('[data-task="greet"]');
    const area = task.locator("textarea");
    const check = task.locator("[data-check]");
    assert.equal(await area.inputValue(), draft);
    assert.equal(await task.locator("[data-restore]").isVisible(), false);
    assert.equal(await page.locator("[data-tasks-count]").textContent(), "1");
    const good = await task.locator(".solution code").textContent();
    await area.fill(good);
    await check.click();
    assert(await check.isDisabled());
    await area.fill(draft);
    pending.resolve();
    await task.locator("[data-check]:enabled").waitFor();
    assert.equal(await task.locator(".run-output").isVisible(), false);
    assert.equal(await task.locator("[data-restore]").isVisible(), false);
    for (const source of [good, good + "\n# 2"]) {
      await area.fill(source);
      await check.click();
      await task.locator(".run-output.is-ok").waitFor();
    }
    await area.fill(draft);
    await page.goto(SITE + "/en/practice.html#basics");
    assert.equal(await page.locator("[data-tasks-count]").textContent(), "1");
    assert.equal(await task.locator("[data-restore]").isVisible(), false);
    assert.notEqual(await area.inputValue(), draft);
    await page.goto(SITE + "/practice.html#basics");
    assert.equal(await area.inputValue(), draft);
    await task.locator("[data-restore]").click();
    assert.equal(await area.inputValue(), good + "\n# 2");
    assert.deepEqual(await page.evaluate(() => JSON.parse(localStorage.pyweb_progress)), { start: ["1"] });
    assert.deepEqual(await page.evaluate(() => JSON.parse(localStorage.pyweb_tasks)), { greet: true, "lesson-print": true });
    assert.deepEqual(errors, []);
    console.log("Legacy draft, late checker, latest solution and language switch OK");
  } finally {
    await context.close();
  }
}

// Календарь на «Моём прогрессе» и запись дней. Время подменяется: таймеры при этом идут как обычно.
async function calendar(browser, lang) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: "block",
    timezoneId: "America/New_York" }); // не UTC и не Казахстан: видно, если день взяли по часам устройства
  try {
    await context.route("**/*", localFiles);
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    const folder = SITE + "/" + (lang === "ru" ? "" : lang + "/");
    const box = page.locator("[data-days]");
    const stored = () => page.evaluate(() => JSON.parse(localStorage.getItem("pyweb_days")));
    const day = Date.UTC(2026, 11, 23) / 86400000;
    const solve = async (id = "greet") => {
      const task = page.locator(`[data-task="${id}"]`);
      await task.locator("textarea").fill(await task.locator(".solution code").textContent());
      await task.locator("[data-check]").click();
      await task.locator(".run-output.is-ok").waitFor();
    };
    const load = async file => {
      await page.locator("[data-dash-message]").evaluate(node => { node.textContent = ""; });
      await page.locator("[data-dash-file]").setInputFiles({
        name: "p.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify(file))
      });
      await page.waitForFunction(() => document.querySelector("[data-dash-message]").textContent);
    };

    await page.clock.setFixedTime(new Date("2026-12-22T18:59:00Z"));
    // Пустой календарь; испорченное хранилище — тоже пустой.
    await page.goto(folder + "progress.html");
    for (const value of [null, "{", "7", "[1]", '{"20810":5,"x":["greet"],"20811":[]}']) {
      await page.evaluate(text => text === null ? localStorage.removeItem("pyweb_days") : localStorage.setItem("pyweb_days", text), value);
      await page.reload();
      assert.equal(await box.locator(".days-cell").count() > 77, true);
      assert.equal(await box.locator('.days-cell:not([data-level="0"])').count(), 0);
      assert.equal(await box.locator("details").count(), 0);
    }

    // 22 декабря 18:59 UTC в Алматы ещё 22-е, 19:01 — уже 23-е. Повтор за день не считается.
    await page.goto(folder + "practice.html");
    await solve();
    await solve("evens");
    await solve();
    assert.deepEqual(await stored(), { [day - 1]: ["greet", "evens"] });
    // Другая вкладка успела записать свою задачу.
    await page.evaluate(key => localStorage.setItem("pyweb_days", JSON.stringify({ [key]: ["greet", "evens", "top"] })), day - 1);
    await page.clock.setFixedTime(new Date("2026-12-22T19:01:00Z"));
    await solve();
    assert.deepEqual(await stored(), { [day - 1]: ["greet", "evens", "top"], [day]: ["greet"] });

    // Сегодня — среда: под понедельником и вторником этой недели, дальше клеток нет.
    await page.goto(folder + "progress.html");
    const today = box.locator(".days-cell.is-today");
    assert.equal(await box.locator(".days-cell").count(), 11 * 7 + 3);
    assert.equal(await today.evaluate(node => node.style.gridRow.split(" ")[0]), "4");
    assert.equal(await today.textContent(), "1");
    assert.equal(await box.locator('.days-cell:not([data-level="0"])').count(), 2);
    assert.equal(await box.locator('.days-cell[data-level="2"]').textContent(), "3");
    const labels = {
      ru: ["Пн Ср Пт", "окт ноя дек", "За 12 недель: дней с задачами — 2, верных решений — 4.", "Список по дням"],
      kk: ["Дс Ср Жм", "қаз қар жел", "12 аптада: есеп шешілген күндер — 2, дұрыс шешімдер — 4.", "Күндер тізімі"],
      en: ["Mon Wed Fri", "Oct Nov Dec", "In 12 weeks: days with exercises: 2, correct solutions: 4.", "List by day"]
    }[lang];
    assert.deepEqual([
      (await box.locator(".days-name").allTextContents()).join(" "), (await box.locator(".days-month").allTextContents()).join(" "),
      await box.locator(".days-total").textContent(), await box.locator("summary").textContent()
    ], labels);
    // Первый столбец — неделя с 5 октября: ноябрь начинается с пятого, декабрь с десятого.
    const spot = (selector, side) => box.locator(selector).evaluateAll((nodes, name) =>
      nodes.map(node => parseInt(node.style[name], 10)), side);
    assert.deepEqual(await spot(".days-name", "gridRow"), [2, 4, 6]);
    assert.deepEqual(await spot(".days-month", "gridColumn"), [2, 6, 11]);
    await box.locator("summary").click();
    const names = { ru: "декабря", kk: "желтоқсан", en: "December" };
    const items = await box.locator("li").allTextContents();
    assert(items[0].startsWith("23 " + names[lang]) && items[1].startsWith("22 " + names[lang]), items.join("; "));
    // Картинка в шапке въезжает сбоку: ждём конца анимации.
    await page.waitForFunction(() => document.documentElement.scrollWidth === 390);

    // Файл со старой версии сайта не трогает календарь, новый заменяет, испорченный отклоняется целиком.
    const [saved] = await Promise.all([page.waitForEvent("download"), page.locator("[data-dash-export]").click()]);
    const file = JSON.parse(fs.readFileSync(await saved.path(), "utf8"));
    const before = await stored();
    assert.deepEqual(file.days, before);
    const { days, ...old } = file;
    await load({ ...old, tasks: { greet: true, top: true } });
    assert.deepEqual(await stored(), before);
    assert.equal(await page.evaluate(() => JSON.parse(localStorage.pyweb_tasks).top), true);
    const everything = () => page.evaluate(() => JSON.stringify(Object.entries(localStorage).sort()));
    const kept = await everything();
    for (const wrong of [[], null, { [day]: 3 }, { "2026-12-23": ["greet"] }]) {
      await load({ ...file, tasks: {}, days: wrong });
      assert.equal(await everything(), kept);
    }
    // Память кончилась на последней записи: прежний прогресс возвращается целиком.
    await page.evaluate(() => {
      const real = Storage.prototype.setItem;
      let once = true;
      Storage.prototype.setItem = function (key, value) {
        if (key === "pyweb_days" && once) { once = false; throw new Error("quota"); }
        return real.call(this, key, value);
      };
    });
    await load({ ...file, tasks: {}, progress: { start: ["1"] }, days: { [day]: ["top"] } });
    assert.equal(await everything(), kept);
    await load({ ...file, days: { [day - 7]: ["a", "a", "b", 5, "<b>"], [day]: [7], bad: ["x"] } });
    assert.deepEqual(await stored(), { [day - 7]: ["a", "b"] });
    assert.equal(await box.locator("li").count(), 1);

    // Задачи решили в другой вкладке, а потом вернулись по «Назад»: календарь обновляется, список остаётся открытым.
    const other = await context.newPage();
    await other.goto(folder + "terms.html");
    await other.evaluate(key => localStorage.setItem("pyweb_days",
      JSON.stringify({ [key]: ["a", "b", "c", "d", "e", "f"], [key - 1]: Array.from({ length: 120 }, (_, i) => "t" + i) })), day);
    await other.close();
    await box.locator('.is-today[data-level="3"]').waitFor();
    assert.equal(await box.locator("details").evaluate(node => node.open), true);
    // Число в клетке не вылезает за её края.
    assert.deepEqual(await box.locator(".days-cell").evaluateAll(cells => cells.filter(cell => {
      const range = document.createRange();
      range.selectNodeContents(cell);
      return range.getBoundingClientRect().width > cell.getBoundingClientRect().width;
    }).map(cell => cell.textContent)), []);
    await page.evaluate(() => {
      localStorage.removeItem("pyweb_days");
      window.dispatchEvent(new PageTransitionEvent("pageshow", { persisted: true }));
    });
    assert.equal(await box.locator("li").count(), 0);
    // Пустой календарь в файл не попадает: он стёр бы дни на другом устройстве.
    const [empty] = await Promise.all([page.waitForEvent("download"), page.locator("[data-dash-export]").click()]);
    assert.equal("days" in JSON.parse(fs.readFileSync(await empty.path(), "utf8")), false);

    // Часы устройства ушли на годы вперёд и вернулись: история цела, хранится не больше 366 дней.
    await page.evaluate(last => {
      const many = {};
      for (let i = 0; i < 400; i++) many[last - i] = ["greet"];
      localStorage.setItem("pyweb_days", JSON.stringify(many));
    }, day - 1);
    await page.clock.setFixedTime(new Date("2099-01-01T00:00:00Z"));
    await page.goto(folder + "practice.html");
    await solve();
    await page.clock.setFixedTime(new Date("2026-12-22T19:01:00Z"));
    const keptDays = Object.keys(await stored()).map(Number);
    assert.equal(keptDays.length, 366);
    assert.equal(keptDays[0], day - 365);
    assert.equal(keptDays[364], day - 1);
    await page.goto(folder + "progress.html");
    assert.equal(await box.locator('.days-cell:not([data-level="0"])').count(), 11 * 7 + 2);

    // Кнопка ЕНТ на главной: на русском и казахском.
    await page.goto(folder + "index.html");
    assert.equal(await page.locator('.hero-actions a[href="ent.html"]:visible').count(), lang === "en" ? 0 : 1);

    // Прогресс не сохранился: ответ верный, но об этом сказано.
    await page.goto(folder + "practice.html");
    const plain = await page.locator('[data-task="greet"] .run-status').textContent() || "";
    assert.equal(plain, "");
    await page.evaluate(() => { Storage.prototype.setItem = () => { throw new Error("quota"); }; });
    await solve();
    const warning = { ru: "Не удалось сохранить", kk: "сақта", en: "save" }[lang];
    const answer = await page.locator('[data-task="greet"] .run-status').textContent();
    assert(answer.includes(warning), answer);
    assert.deepEqual(errors, []);
    console.log(lang, "calendar OK");
  } finally {
    await context.close();
  }
}

// Повторение трудных задач через 1, 3 и 7 дней после первого решения.
async function review(browser, lang) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: "block", timezoneId: "America/New_York" });
  try {
    await context.route("**/*", localFiles);
    const page = await context.newPage();
    page.setDefaultTimeout(90000); // Python загружается заново больше десяти раз: на медленной машине 30 секунд мало
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    const folder = SITE + "/" + (lang === "ru" ? "" : lang + "/");
    const first = Date.UTC(2026, 11, 23) / 86400000;
    const stored = () => page.evaluate(() => JSON.parse(localStorage.getItem("pyweb_review")));
    const task = id => page.locator(`[data-task="${id}"]`);
    const at = async (offset, hash = "") => {
      await page.clock.setFixedTime(new Date((first + offset) * 86400000));
      await page.goto(folder + "terms.html"); // иначе смена одного якоря не перезагружает страницу
      await page.goto(folder + "practice.html" + hash);
    };
    const run = async (id, code) => {
      await task(id).locator("textarea").fill(code);
      await task(id).locator("[data-check]").click();
      await task(id).locator("[data-check]:enabled").waitFor();
      await task(id).locator(".run-output.is-ok, .run-output.is-error").waitFor();
      return task(id).locator(".run-status").textContent();
    };
    const solve = async id => {
      const text = await run(id, await task(id).locator(".solution code").textContent());
      assert.equal(await task(id).locator(".run-output.is-ok").count(), 1, id + ": " + text);
      return text;
    };
    const due = () => page.locator(".is-due").evaluateAll(nodes => nodes.map(node => node.dataset.task));
    const names = { ru: "декабря", kk: "желтоқсан", en: "December" };
    const words = text => page.evaluate(text => window.pywebT ? window.pywebT(text) : text, text); // на русских страницах словаря нет
    const hint = () => page.locator("[data-filter-count]").textContent();
    const note = id => task(id).locator(".task-review").textContent();

    // Ученик со старыми отметками: повторять нечего, запись не появляется.
    await at(0);
    await page.evaluate(() => localStorage.setItem("pyweb_tasks", JSON.stringify({ greet: true, validate: true })));
    await at(0, "#review");
    assert.equal(await page.locator("[data-filter-state]").inputValue(), "due");
    assert.equal(await page.locator(".task:not([hidden])").count(), 0);
    assert((await hint()).includes(await words("Повторять пока нечего. Трудные задачи появятся здесь на следующий день после решения.")));
    assert.equal(await stored(), null);
    await page.locator("[data-clear-filters]").click();
    await page.evaluate(() => localStorage.setItem("pyweb_tasks", "{}"));
    await page.reload();

    // Лёгкая с первого раза и с одной ошибкой не трудная; то же неверное решение дважды — одна ошибка.
    await solve("greet");
    assert.equal(await stored(), null);
    // После верного ответа открытое решение и ошибки задачу трудной не делают.
    await task("greet").locator(".solution summary").click();
    await run("greet", "x = 1");
    await run("greet", "x = 2");
    assert.equal(await stored(), null);
    await run("words", "x = 1");
    await run("words", "x = 1");
    assert.deepEqual(await stored(), { words: { tries: 1 } });
    await solve("words");
    assert.deepEqual(await stored(), {});
    // Две разные ошибки, открытое решение и уровень «Сложная» — трудные.
    await run("evens", "x = 1");
    await run("evens", "x = 2");
    // Поиск по странице раскрывает решение сам: это не подсматривание.
    await task("slug").locator(".solution").evaluate(node => { node.open = true; });
    await task("total").locator(".solution summary").click();
    await page.waitForFunction(() => (localStorage.pyweb_review || "").includes("total"));
    assert.deepEqual(await stored(), { evens: { tries: 2 }, total: { tries: 2 } });
    await page.reload(); // попытки помнятся и после обновления
    for (const id of ["evens", "total", "validate"]) assert((await solve(id)).includes("24 " + names[lang]), id);
    const start = { first, last: first, stage: 0 };
    assert.deepEqual(await stored(), { evens: start, total: start, validate: start });
    // Повтор в тот же день и ошибка расписание не меняют.
    await solve("evens");
    await run("evens", "x = 1");
    assert.deepEqual((await stored()).evens, start);
    assert.deepEqual(await due(), []);
    await page.locator("[data-filter-state]").selectOption("due");
    assert((await hint()).includes("24 " + names[lang])); // когда зайти в следующий раз

    // На следующий день: ссылка с «Моего прогресса», фильтр, метка. Код ученика на месте.
    await at(1);
    await page.goto(folder + "progress.html");
    assert((await page.locator(".dash-review").textContent()).includes("3"));
    await page.locator(".dash-review a").click();
    await page.waitForURL(/practice\.html#review$/);
    assert.deepEqual(await page.locator(".task:not([hidden])").evaluateAll(nodes => nodes.map(node => node.dataset.task).sort()), ["evens", "total", "validate"]);
    assert((await page.locator('[value="due"]').textContent()).endsWith("(3)"));
    assert.equal(await task("evens").locator("textarea").inputValue(), "x = 1");
    await page.waitForFunction(() => {
      const top = document.querySelector("#review").getBoundingClientRect().top;
      return top >= document.querySelector(".site-header").getBoundingClientRect().bottom && top < innerHeight / 2;
    });
    // «Сбросить» советуем, только если стирать нечего: в evens лежит новый код, в total — само решение.
    const resetHint = await words("Пора повторить. Нажмите «Сбросить» и решите задачу ещё раз. Прежнее решение можно вернуть.");
    const shortHint = await words("Пора повторить. Решите задачу ещё раз.");
    assert.equal(await note("evens"), shortHint);
    assert.equal(await note("total"), resetHint);
    // Неверный ответ срок не трогает; верный засчитан, карточка с ответом остаётся на месте.
    await run("evens", "x = 3");
    assert.deepEqual((await stored()).evens, start);
    const height = () => task("evens").locator(".task-review").evaluate(node => node.offsetHeight);
    const before = await height();
    const passed = await words("Повторение засчитано.");
    assert.notEqual(await note("evens"), passed);
    assert((await solve("evens")).includes("26 " + names[lang]));
    assert.equal(await height(), before);
    assert.equal(await note("evens"), passed);
    assert.equal(await task("evens").isVisible(), true);
    assert((await page.locator('[value="due"]').textContent()).endsWith("(2)"));
    assert.deepEqual((await stored()).evens, { first, last: first + 1, stage: 1 });
    // «Сбросить» и повтор: прежнее решение возвращается.
    const good = await task("total").locator(".solution code").textContent();
    await task("total").locator("[data-reset]").evaluate(node => { node.click(); node.click(); });
    assert.notEqual(await task("total").locator("textarea").inputValue(), good);
    await task("total").locator("[data-restore]").click();
    assert.equal(await task("total").locator("textarea").inputValue(), good);

    // Верное решение возвращено, но отложен черновик: сброс стёр бы и его.
    await task("total").locator("textarea").fill("x = 5");
    await task("total").locator("[data-restore]").click();
    await page.reload();
    assert.equal(await task("total").locator("textarea").inputValue(), good);
    assert.equal(await note("total"), shortHint);
    await task("total").locator("[data-restore]").click();
    assert.equal(await task("total").locator("textarea").inputValue(), "x = 5");
    await task("total").locator("textarea").fill(good);

    // На этом языке верного решения больше нет: сброс не советуем. Срок не сохранился — повторение не засчитано.
    await page.evaluate(() => Object.keys(localStorage).filter(key => key.endsWith("total:passed")).forEach(key => localStorage.removeItem(key)));
    await page.reload();
    assert.equal(await note("total"), shortHint);
    await page.evaluate(() => {
      const real = Storage.prototype.setItem;
      Storage.prototype.setItem = function (key, value) {
        if (key === "pyweb_review") throw new Error("quota");
        return real.call(this, key, value);
      };
    });
    assert((await solve("total")).includes(await words("Не удалось сохранить прогресс: память браузера переполнена или запрещена.")));
    assert.notEqual(await note("total"), passed);
    assert.deepEqual((await stored()).total, start);
    assert.equal((await due()).includes("total"), true);

    await at(2);
    assert.deepEqual(await due(), ["total", "validate"].sort());
    await at(3);
    assert.equal((await due()).includes("evens"), true);
    await run("evens", "x = 4"); // ошибка не возвращает и на ступень назад
    assert.deepEqual((await stored()).evens, { first, last: first + 1, stage: 1 });
    assert((await solve("evens")).includes("30 " + names[lang]));
    // Опоздание: за день засчитывается одно повторение, следующее — завтра.
    await at(8);
    await solve("total");
    await solve("total");
    assert.deepEqual((await stored()).total, { first, last: first + 8, stage: 1 });
    assert((await solve("evens")).includes(await words("Все три повторения пройдены.")));
    assert.deepEqual((await stored()).evens, { first, last: first + 8, stage: 3 });
    await at(9);
    assert.deepEqual((await due()).sort(), ["total", "validate"]);
    // Пройденная до конца задача цикл не начинает заново.
    await solve("evens");
    assert.equal((await stored()).evens.stage, 3);

    // Часы спешили на годы: задача ждёт не той даты, а повторяется сейчас.
    await page.evaluate(day => localStorage.setItem("pyweb_review", JSON.stringify({ total: { first: day + 9000, last: day + 9000, stage: 0 } })), first);
    await page.reload();
    assert.deepEqual(await due(), ["total"]);
    await solve("total");
    assert.deepEqual((await stored()).total, { first: first + 9, last: first + 9, stage: 0 });
    assert.notEqual(await note("total"), await words("Повторение засчитано."));

    // Перенос файлом: старый не трогает, новый заменяет, испорченный отклоняется, чужие ключи отбрасываются.
    await page.goto(folder + "progress.html");
    const load = async file => {
      await page.locator("[data-dash-message]").evaluate(node => { node.textContent = ""; });
      await page.locator("[data-dash-file]").setInputFiles({ name: "p.json", mimeType: "application/json", buffer: Buffer.from(file) });
      await page.waitForFunction(() => document.querySelector("[data-dash-message]").textContent);
    };
    const [saved] = await Promise.all([page.waitForEvent("download"), page.locator("[data-dash-export]").click()]);
    const file = JSON.parse(fs.readFileSync(await saved.path(), "utf8"));
    const kept = await stored();
    assert.deepEqual(file.review, kept);
    const everything = () => page.evaluate(() => JSON.stringify(Object.entries(localStorage).sort()));
    const { review: ignored, ...old } = file;
    await load(JSON.stringify(old));
    assert.deepEqual(await stored(), kept);
    for (const wrong of ['[]', 'null', '7', '{"total":5}', '{"total":{"first":5,"last":4,"stage":0}}', '{"total":{"first":4,"last":5,"stage":9}}']) {
      const all = await everything();
      await load(JSON.stringify({ ...old, tasks: {} }).replace(/}$/, ',"review":' + wrong + "}"));
      assert.equal(await everything(), all, wrong);
    }
    const item = JSON.stringify({ first, last: first, stage: 0 });
    await load(JSON.stringify({ ...old, tasks: { evens: true } })
      .replace(/}$/, `,"review":{"__proto__":${item},"constructor":7,"lesson-print":${item},"evens":${item},"total":${item}}}`));
    assert.deepEqual(Object.keys(await stored()).filter(id => id !== "__proto__").sort(), ["evens", "total"]);
    // Отметка total не пришла с файлом: повторять нерешённую задачу не предлагаем.
    assert((await page.locator(".dash-review").textContent()).includes("1"));
    // Повторили в другой вкладке: «Мой прогресс» обновляется сам.
    const other = await context.newPage();
    await other.goto(folder + "terms.html");
    await other.evaluate(() => localStorage.setItem("pyweb_review", "{}"));
    await page.waitForFunction(() => !document.querySelector(".dash-review"));
    await other.close();

    // Сбой загрузки Python или проверки — не ошибка ученика.
    await page.goto(folder + "practice.html");
    await page.evaluate(() => { localStorage.removeItem("pyweb_review"); localStorage.setItem("pyweb_tasks", "{}"); });
    for (const missing of [/\/pyodide\//, /\/checker\.py/]) {
      await context.route(missing, route => route.abort());
      await page.reload();
      await run("words", "x = 1");
      assert.equal(await stored(), null, String(missing));
      await context.unroute(missing);
    }

    // Страница из офлайн-кэша старее скрипта: пункта «Повторить» и якоря в ней нет, фильтры работают.
    await page.route("**/practice.html", async route => {
      const file = path.join(ROOT, lang === "ru" ? "" : lang, "practice.html");
      const body = fs.readFileSync(file, "utf8").replace(/<option value="due">[^<]*<\/option>/, "").replace(' id="review"', "");
      assert(!body.includes('value="due"'));
      await route.fulfill({ body, contentType: "text/html" });
    });
    await at(0, "#review");
    assert.equal(await page.locator("[data-filter-state]").inputValue(), "due");
    await page.locator("[data-filter-state]").selectOption("all");
    assert(await page.locator(".task:not([hidden])").count() > 100);
    // Вернулись по «Назад», а данные сайта в другой вкладке стёрли.
    await page.evaluate(() => {
      localStorage.clear();
      document.querySelector('[data-task="greet"]').classList.add("is-solved");
      window.dispatchEvent(new PageTransitionEvent("pageshow", { persisted: true }));
    });
    assert.equal(await page.locator(".task.is-solved").count(), 0);
    assert.deepEqual(errors, []);
    console.log(lang, "review OK");
  } finally {
    await context.close();
  }
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    console.log("Chromium", browser.version());
    await oldDraft(browser);
    for (const lang of LANGS) {
      await desktop(browser, lang);
      await calendar(browser, lang);
      await review(browser, lang);
      for (const touch of [false, true]) await practice(browser, touch, lang);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
