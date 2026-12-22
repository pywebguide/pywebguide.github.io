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
    await press(check);
    await task.locator("[data-check]:disabled").waitFor();
    await area.fill(bad);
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
      await target.evaluate(node => new Promise(done => {
        let last = NaN, still = 0;
        (function look() {
          const top = node.getBoundingClientRect().top;
          still = top === last ? still + 1 : 0;
          last = top;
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
    await check.click();
    await task.locator("[data-check]:disabled").waitFor();
    await restore.click();
    assert.equal(await restore.evaluate(node => node.classList.contains("is-armed")), true);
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

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    console.log("Chromium", browser.version());
    await oldDraft(browser);
    for (const lang of LANGS) {
      await desktop(browser, lang);
      for (const touch of [false, true]) await practice(browser, touch, lang);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
