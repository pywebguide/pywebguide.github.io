/* Регрессии практики на настоящей странице, с локальным Pyodide и checker.py.
   node tools/check_practice.cjs (Playwright + Chromium, как для check_js.cjs). */
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "..");
const SITE = "https://pywebguide.github.io";
const TYPES = { ".wasm": "application/wasm", ".js": "text/javascript", ".woff2": "font/woff2" };

async function localFiles(route) {
  const url = new URL(route.request().url());
  const file = path.resolve(ROOT, "." + decodeURIComponent(url.pathname));
  if (url.origin !== SITE || !file.startsWith(ROOT + path.sep)) return route.abort();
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
    await area.fill("import time\ntime.sleep(0.6)\n" + good);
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

    // Сразу после решения карточка должна покинуть список нерешённых.
    await level.selectOption("easy");
    await state.selectOption("unsolved");
    const next = visible.first();
    await next.locator("textarea").fill(await next.locator(".solution code").textContent());
    await press(next.locator("[data-check]"));
    await page.waitForFunction(() => document.querySelector("[data-tasks-count]").textContent === "2");
    assert.equal(await visible.count(), easy - 2);
    await reload();
    assert.equal(await total.textContent(), "2");
    assert.equal(await area.inputValue(), good);
    assert.deepEqual(errors, []);
    console.log(lang, touch ? "touch" : "mouse", "390 px OK");
  } finally {
    await context.close();
  }
}

// До обновления сохранялись черновик и отметка «решено», но не исходный код верного ответа.
async function oldDraft(browser) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: "block" });
  try {
    const page = await context.newPage();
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
    for (const lang of ["ru", "kk", "en"]) {
      for (const touch of [false, true]) await practice(browser, touch, lang);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
