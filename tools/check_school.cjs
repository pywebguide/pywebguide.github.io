/* Курс для школы в настоящем браузере: урок с циклом while, пробные тесты на время, итоговый тест и сертификат.
   Python настоящий (локальный Pyodide), сеть закрыта. Запуск такой же, как у check_practice.cjs:

     node tools/check_school.cjs         # ru, kk
     node tools/check_school.cjs kk      # один язык */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "..");
const SITE = "https://pywebguide.github.io";
const TYPES = { ".wasm": "application/wasm", ".js": "text/javascript", ".woff2": "font/woff2" };

const only = process.argv.slice(2).filter(arg => ["ru", "kk"].includes(arg));
const LANGS = only.length ? only : ["ru", "kk"];
const SAY = {
  ru: {
    flood: "Код напечатал слишком много", few: "программе не хватило данных", late: "Время вышло",
    ask: "Без ответа: 19", lost: "Результат не сохранился"
  },
  kk: {
    flood: "Код тым көп мәтін шығарғандықтан", few: "бағдарламаға дерек жетпей қалды", late: "Уақыт бітті",
    ask: "Жауапсыз сұрақ: 19", lost: "Нәтиже сақталмады"
  }
};

async function localFiles(route) {
  const url = new URL(route.request().url());
  const file = path.resolve(ROOT, "." + decodeURIComponent(url.pathname));
  if (url.origin !== SITE || !file.startsWith(ROOT + path.sep)) return route.abort();
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) return route.fulfill({ status: 404, body: "" });
  return route.fulfill({ path: file, contentType: TYPES[path.extname(file)] });
}

/* Новый ученик: чистая память браузера. body получает функцию, которая открывает страницу курса в новой вкладке */
async function student(browser, lang, body) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: "block", reducedMotion: "reduce" });
  const errors = [];
  await context.route("**/*", localFiles);
  try {
    await body(async file => {
      const page = await context.newPage();
      page.on("pageerror", error => errors.push(file + ": " + error.message));
      await page.goto(SITE + "/" + (lang === "kk" ? "kk/" : "") + file);
      return page;
    }, context);
    assert.deepEqual(errors, []);
  } finally {
    await context.close();
  }
}

const stored = (page, key) => page.evaluate(name => JSON.parse(localStorage.getItem(name)), key);

async function lesson(browser, lang) {
  await student(browser, lang, async open => {
    const page = await open("school-11.html");
    const block = page.locator('.code-block[data-run="python"]').first();
    const code = block.locator("textarea").first();
    const data = block.locator(".code-input textarea");
    const run = async text => { await code.fill(text); await block.locator(".run-btn:enabled").click(); };
    const failed = text => block.locator(".run-output.is-error", { hasText: text }).waitFor({ timeout: 60000 });
    const printed = async text => {
      await block.locator(".run-btn:enabled").waitFor({ timeout: 60000 });
      assert.equal(await block.locator(".run-text").textContent(), text);
    };

    // Бесконечный цикл с print останавливается сам и не роняет вкладку, Python после него остаётся загруженным
    await run("while True:\n    print(1)");
    await failed(SAY[lang].flood);
    await run('while True:\n    print(1, end=" ")');
    await failed(SAY[lang].flood);
    await run('print("ok")\nprint("конец", end="")');
    await printed("ok\nконец\n");
    await run('print("ә" * 30000)');
    await printed("ә".repeat(10000) + "…\n");

    // input(): поле данных появляется вместе с input() в коде, пустая строка в нём — нажатый Enter
    assert.equal(await data.isVisible(), false);
    await run('name = input("? ")\nprint(name + "!")');
    await failed(SAY[lang].few);
    await data.fill("Дана");
    await run('name = input("? ")\nprint(name + "!")');
    await printed("? Дана\nДана!\n");
    await data.fill("\n");
    await run('name = input("? ")\nprint(name + "!")');
    await printed("? \n!\n");

    // Цикл бесконечный только на других данных: проверка задачи тоже останавливает вывод сама, не дожидаясь 10 секунд
    const halves = page.locator(".task").nth(1);
    await halves.locator("textarea").first().fill("n = int(input())\nwhile n != 40:\n    print(n)\nprint(3)");
    await halves.locator("[data-check]").click();
    await halves.locator(".run-output.is-error", { hasText: SAY[lang].flood }).waitFor({ timeout: 60000 });

    // Все задачи решены — урок сам отмечается пройденным, и это видно на странице курса в другой вкладке
    const board = await open("school.html");
    for (const task of await page.locator(".task").all()) {
      await task.locator("textarea").first().fill(await task.locator(".solution code").textContent());
      await task.locator("[data-check]").click();
      await task.locator(".run-output.is-ok").waitFor({ timeout: 60000 });
    }
    assert(await page.locator("input[data-step]").first().isChecked());
    await board.locator('[data-lesson="11"].is-done').waitFor();
  });
  console.log(lang, "lesson OK");
}

/* Ответить на все вопросы пробного теста: верно или неверно */
function answer(page, wrong) {
  return page.evaluate(bad => {
    document.querySelectorAll("#school-test fieldset[data-type]").forEach(group => {
      const right = group.dataset.answer;
      if (group.dataset.type === "match") {
        group.querySelectorAll("select").forEach((field, i) => {
          const value = right.split(",")[i];
          field.value = bad ? Array.from(field.options, item => item.value).find(item => item && item !== value) : value;
          field.dispatchEvent(new Event("change", { bubbles: true }));
        });
        return;
      }
      const fields = Array.from(group.querySelectorAll("input"));
      const wrongOnes = fields.filter(field => !right.includes(field.value)).slice(0, group.dataset.type === "many" ? 3 : 1);
      fields.forEach(field => {
        const want = bad ? wrongOnes.includes(field) : right.includes(field.value);
        if (field.checked !== want) field.click();
      });
    });
  }, wrong);
}

async function trial(browser, lang) {
  await student(browser, lang, async (open, context) => {
    let page = await open("school-test-1.html");
    const begin = tab => tab.locator("[data-test-start]").click();
    const first = tab => tab.locator("#school-test fieldset[data-type]").first().locator("input").nth(1);
    const form = tab => tab.locator("#school-test");
    const finish = tab => tab.locator("[data-test-finish]");
    const score = async tab => parseInt(await tab.locator("[data-test-score]").textContent(), 10);

    assert.equal(await form(page).isVisible(), false);
    await begin(page);
    assert.equal(await page.locator("#school-test fieldset[data-type]").count(), 20);
    // Кнопка «Начать» скрылась, но фокус остался в тесте
    assert(await page.evaluate(() => document.getElementById("school-test").contains(document.activeElement)));
    await first(page).check();

    // Второй тест не стирает черновик первого, перезагрузка не стирает ответы
    const second = await open("school-test-2.html");
    await begin(second);
    await first(second).check();
    await page.reload();
    assert(await form(page).isVisible());
    assert(await first(page).isChecked());
    assert.deepEqual(Object.keys(await stored(page, "pyweb_school_run")), ["1", "2"]);

    // Пока есть вопросы без ответа, первое нажатие «Завершить» только переспрашивает
    await finish(page).click();
    assert((await finish(page).textContent()).includes(SAY[lang].ask));
    assert(await form(page).isVisible());

    // Тот же тест во второй вкладке: ответы общие, законченный закрывается везде
    const twin = await open("school-test-1.html");
    assert(await first(twin).isChecked());
    await answer(page, false);
    await twin.waitForFunction(() => /20/.test(document.querySelector("[data-test-count]").textContent.split(/\D+/)[1]));
    await finish(page).click();
    assert.equal(await score(page), 25);
    await twin.locator("[data-test-intro]").waitFor();
    assert.equal(await form(twin).isVisible(), false);
    assert.deepEqual(Object.keys(await stored(page, "pyweb_school_run")), ["2"]);

    // Пересдача хуже: лучший результат остаётся, темы для повторения перечислены
    await page.locator("[data-test-again]").click();
    await begin(page);
    await answer(page, true);
    await finish(page).click();
    assert.equal(await score(page), 0);
    assert((await page.locator("[data-test-weak] a").count()) > 3);
    assert.equal((await stored(page, "pyweb_school")).tests["1"].best, 25);

    // Время вышло, пока страница была закрыта: тест проверен сам
    const setStart = minutes => page.evaluate(shift => {
      localStorage.setItem("pyweb_school_run", JSON.stringify({ 1: { start: Date.now() + shift * 60000, answers: {} } }));
    }, minutes);
    await setStart(-41);
    await page.reload();
    assert((await page.locator("[data-test-note]").textContent()).includes(SAY[lang].late));
    // Часы телефона перевели назад, до перезагрузки или на открытой странице: тест идёт, но больше 40 минут не станет
    await setStart(30);
    await page.reload();
    assert(await form(page).isVisible());
    await page.evaluate(() => { const now = Date.now; Date.now = () => now() - 30 * 60000; });
    await page.waitForTimeout(1200); // время на странице обновляется два раза в секунду
    assert.equal(await page.locator("[data-test-time]").textContent(), "40:00");

    // Память браузера запрещена: тест проходится до конца, но страница честно говорит, что результат не сохранён
    await page.evaluate(() => localStorage.clear());
    await context.addInitScript(() => { Storage.prototype.setItem = () => { throw new DOMException("full", "QuotaExceededError"); }; });
    page = await open("school-test-3.html");
    await begin(page);
    await answer(page, false);
    await finish(page).click();
    assert.equal(await score(page), 25);
    assert((await page.locator("[data-test-note]").textContent()).includes(SAY[lang].lost));
  });
  console.log(lang, "trial test OK");
}

async function certificate(browser, lang) {
  const send = async (page, right) => {
    await page.evaluate(count => {
      document.querySelectorAll("form fieldset[data-answer]").forEach((group, i) => {
        const value = i < count ? group.dataset.answer : ["a", "b", "c", "d"].find(letter => letter !== group.dataset.answer);
        group.querySelector('input[value="' + value + '"]').click();
      });
    }, right);
    await page.locator('.quiz-actions button[type="submit"]').click();
  };
  const project = page => page.evaluate(() => {
    const tasks = {};
    document.querySelector("[data-school-conditions]").dataset.b.split(" ").forEach(id => { tasks[id] = true; });
    localStorage.setItem("pyweb_tasks", JSON.stringify(tasks));
  });

  await student(browser, lang, async open => {
    const page = await open("school-40.html");
    const paper = page.locator("#certificate");
    await send(page, 16);
    assert.equal(await paper.isVisible(), false);
    // Проект дорешали в другой вкладке: сертификат открывается без перезагрузки
    await project(await open("school-40.html"));
    await paper.waitFor();
    // Пересдача на 15 из 20 его не отнимает
    await send(page, 15);
    assert(await paper.isVisible());
    assert.equal((await stored(page, "pyweb_school")).final.best, 16);
    await page.reload();
    assert(await paper.isVisible());
  });

  // Не загрузился school.js: условие проекта не проверено, сертификата нет
  await student(browser, lang, async (open, context) => {
    await context.route("**/assets/school.js", route => route.abort());
    const page = await open("school-40.html");
    await send(page, 20);
    assert.equal(await page.locator("#certificate").isVisible(), false);
  });
  console.log(lang, "certificate OK");
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    console.log("Chromium", browser.version());
    for (const lang of LANGS) await Promise.all([lesson, trial, certificate].map(part => part(browser, lang)));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
