// A4 核版/量测辅助（Playwright Chromium）——本机无 Chrome 时替代方案
// 用法： node a4_shot.js <谱面.html> [out.png]
// 输出： FIT=字号 与 逐行 band/notes 占用比（>1 即溢出/挤压）
// 依赖： npm i playwright && npx playwright install chromium
const { chromium } = require('playwright');

(async () => {
  const file = require('path').resolve(process.argv[2]);
  const out = process.argv[3] || null;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 794, height: 1123 }, deviceScaleFactor: 2 });
  await page.goto('file://' + file);
  await page.waitForTimeout(700);
  console.log('TITLE: ' + (await page.title()));
  const m = await page.evaluate(() => {
    const inner = document.querySelector('.page .inner');
    const bands = [...document.querySelectorAll('.band')].map(b => +(b.scrollHeight / b.clientHeight).toFixed(3));
    const ns = [...document.querySelectorAll('.notes')].map(box => {
      let sum = 0;
      for (const c of box.children) sum += c.scrollWidth;
      return +((sum + 5 * box.children.length) / box.clientWidth).toFixed(3);
    });
    return {
      innerScroll: inner.scrollHeight, innerClient: inner.clientHeight,
      bandMax: Math.max(...bands), bandList: bands,
      noteMax: Math.max(...ns), noteList: ns
    };
  });
  console.log('MEASURE: ' + JSON.stringify(m));
  if (out) {
    await page.evaluate(() => { const e = document.querySelector('.screenhint'); if (e) e.style.display = 'none'; });
    await page.waitForTimeout(250);
    await (await page.$('.page')).screenshot({ path: require('path').resolve(out) });
    console.log('SHOT: ' + out);
  }
  await browser.close();
})();
