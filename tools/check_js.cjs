/* Проверка JavaScript-примеров: каждый блок data-run="js" и data-run="page" запускается кнопкой «Запустить»
   в настоящем Chromium, ровно так, как у читателя (тот же features.js и то же изолированное окно).

   Пример считается рабочим, если:
     - в консоли нет ошибок (Uncaught …, console.error);
     - пример data-run="js" что-то вывел в консоль;
     - вывод совпадает с <pre class="step-output" data-check="js">, если такой блок (или <div class="step-result">
       с ним) стоит сразу после примера.
   В примерах-страницах (data-run="page") после запуска заполняются все поля ввода и нажимаются все кнопки:
   обработчики событий тоже не должны падать.

   Запросы к https://pywebguide.github.io/ отдаются из файлов репозитория, остальная сеть закрыта.
   Нужен пакет playwright с Chromium. Код выхода 1 при ошибках.

     node tools/check_js.cjs                  # javascript.html
     node tools/check_js.cjs en               # en/javascript.html
     node tools/check_js.cjs --show           # напечатать вывод каждого примера
     node tools/check_js.cjs drafts/javascript.html
*/
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "..");
const args = process.argv.slice(2);
const LANG = args.find((arg) => arg === "en" || arg === "kk") || "";
const DRAFT = args.find((arg) => arg.endsWith(".html"));
const PAGE = DRAFT ? path.resolve(DRAFT) : path.join(ROOT, LANG, "javascript.html");
const SHOW = args.includes("--show");
const TYPES = { ".json": "application/json", ".js": "text/javascript", ".html": "text/html", ".css": "text/css", ".txt": "text/plain" };
// Что вводить в поля примеров-страниц
const SAMPLE = { "": ["Купить хлеб", "3"], en: ["Buy bread", "3"], kk: ["Нан сатып алу", "3"] }[LANG];

function norm(text) {
  return text.split("\n").map((line) => line.replace(/\s+$/, "")).filter(Boolean).join("\n");
}

async function settle(page, box) {
  // Ждём, пока окно сообщит, что страница загрузилась, и ещё немного — на fetch и таймеры
  await page.waitForFunction((element) => {
    const status = element.querySelector(".run-status");
    return !element.hidden && status && !/…$/.test(status.textContent);
  }, box, { timeout: 10000 }).catch(() => {});
  await page.waitForTimeout(800);
}

async function play(page, frame) {
  const actions = [];
  for (const input of await frame.$$("input, textarea")) {
    const type = (await input.getAttribute("type")) || "text";
    if (["checkbox", "radio", "submit", "button", "hidden"].includes(type)) continue;
    await input.fill(type === "number" ? SAMPLE[1] : SAMPLE[0]).catch(() => {});
    actions.push("ввод");
  }
  for (const selector of ["input[type=checkbox]", "button, input[type=submit], input[type=button]"]) {
    const count = (await frame.$$(selector)).length;
    for (let index = 0; index < count; index++) {
      const items = await frame.$$(selector);
      if (!items[index]) break;
      await items[index].click({ timeout: 2000 }).catch(() => {});
      actions.push("клик");
      await page.waitForTimeout(150);
    }
  }
  return actions.length;
}

(async () => {
  if (!fs.existsSync(PAGE)) {
    console.log("Нет файла", PAGE);
    process.exit(1);
  }
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1200, height: 900 } });
  await context.route("**/*", (route) => {
    const url = route.request().url();
    if (url.startsWith("file:") || url.startsWith("data:") || url.startsWith("about:")) return route.continue();
    if (url.startsWith("https://pywebguide.github.io/")) {
      const local = path.join(ROOT, decodeURIComponent(new URL(url).pathname));
      if (local.startsWith(ROOT) && fs.existsSync(local) && fs.statSync(local).isFile()) {
        return route.fulfill({
          status: 200,
          body: fs.readFileSync(local),
          headers: { "content-type": TYPES[path.extname(local)] || "application/octet-stream", "access-control-allow-origin": "*" },
        });
      }
      return route.fulfill({ status: 404, body: "Not Found", headers: { "access-control-allow-origin": "*" } });
    }
    return route.abort();
  });
  const page = await context.newPage();
  const errors = [];
  // pageerror приходит и из окон с примерами: такие ошибки уже видны в выводе примера, о них скажет проверка ниже
  const pageErrors = [];
  const printed = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));
  page.on("dialog", (dialog) => dialog.dismiss().catch(() => {}));
  await page.goto("file://" + PAGE, { waitUntil: "load" });

  const blocks = await page.$$('.code-block[data-run="js"], .code-block[data-run="page"]');
  let number = 0;
  for (const block of blocks) {
    number += 1;
    const mode = await block.getAttribute("data-run");
    const label = (await block.$eval(".code-head span", (span) => span.textContent.trim()).catch(() => "")) || `пример ${number}`;
    const expected = await block.evaluate((element) => {
      const next = element.nextElementSibling;
      const pre = next && (next.matches('pre.step-output[data-check="js"]') ? next : next.querySelector('.step-result > pre.step-output[data-check="js"], :scope.step-result > pre.step-output[data-check="js"]'));
      return pre ? pre.textContent : null;
    });
    await block.scrollIntoViewIfNeeded();
    await (await block.$(".run-btn")).click();
    const box = await block.$(".run-output");
    await settle(page, box);
    let actions = 0;
    if (mode === "page") {
      const frame = await (await block.$("iframe.run-preview")).contentFrame();
      actions = await play(page, frame);
      await page.waitForTimeout(500);
    }
    const result = await box.evaluate((element) => ({
      text: element.querySelector(".run-text").textContent,
      status: element.querySelector(".run-status").textContent,
      failed: element.classList.contains("is-error"),
    }));
    printed.push(result.text);
    if (SHOW) console.log(`--- ${label} [${mode}${actions ? `, действий: ${actions}` : ""}]\n${result.text || "(" + result.status + ")"}\n`);
    if (result.failed) errors.push(`«${label}»: ошибка в консоли:\n${result.text}`);
    else if (mode === "js" && !result.text.trim()) errors.push(`«${label}»: пример ничего не вывел в консоль`);
    if (expected !== null && norm(expected) !== norm(result.text)) {
      errors.push(`«${label}»: вывод расходится со страницей.\nНа странице:\n${expected}\nНа самом деле:\n${result.text}`);
    }
  }
  await browser.close();
  for (const message of pageErrors) {
    if (!printed.some((text) => text.includes(message))) errors.push(`ошибка на самой странице: ${message}`);
  }
  for (const error of errors) console.log("ОШИБКА", error, "\n");
  console.log(`Примеров JavaScript: ${blocks.length}, ошибок: ${errors.length}`);
  process.exit(errors.length ? 1 : 0);
})().catch((error) => {
  console.log("ОШИБКА", error.message);
  process.exit(1);
});
