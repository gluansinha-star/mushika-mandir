import { chromium } from 'playwright-core';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const outDir = resolve(here, '../renders');
const chrome = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const url = process.env.URL || 'http://localhost:4173/?qa=1';

const browser = await chromium.launch({
  executablePath: chrome,
  headless: true,
  args: ['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--disable-frame-rate-limit'],
});

async function run(label, viewport, fn) {
  const ctx = await browser.newContext({ viewport, deviceScaleFactor: 1, isMobile: label === 'mobile', hasTouch: label === 'mobile' });
  const page = await ctx.newPage();
  const logs = [];
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(`${m.type()}: ${m.text()}`); });
  page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
  const t0 = Date.now();
  await page.goto(url, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => window.__mm && window.__mm.state.ready, null, { timeout: 30000 });
  const loadMs = Date.now() - t0;
  await page.waitForTimeout(5500);
  if (fn) await fn(page, label);
  console.log(`[${label}] load=${loadMs}ms logs=${JSON.stringify(logs.slice(0, 6))}`);
  await ctx.close();
}

await run('desktop', { width: 1440, height: 900 }, async (page) => {
  await page.screenshot({ path: resolve(outDir, 'qa_desktop_initial.png') });
  const info = await page.evaluate(async () => {
    const mm = window.__mm;
    const gl = mm.renderer.getContext();
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    // FPS over 2s
    const t0 = performance.now();
    let frames = 0;
    await new Promise((res) => { function f() { frames++; if (performance.now() - t0 < 2000) requestAnimationFrame(f); else res(); } requestAnimationFrame(f); });
    return {
      renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'n/a',
      fps: +(frames / 2).toFixed(1),
      programs: mm.renderer.info.programs.length,
      calls: mm.renderer.info.render.calls,
      tris: mm.renderer.info.render.triangles,
      dpr: mm.renderer.getPixelRatio(),
      size: [mm.renderer.domElement.width, mm.renderer.domElement.height],
    };
  });
  console.log('[desktop] info', JSON.stringify(info));
});

await run('mobile', { width: 390, height: 844 }, async (page) => {
  await page.screenshot({ path: resolve(outDir, 'qa_mobile_initial.png') });
  await page.evaluate(() => document.querySelector('.chapter[data-id="court"]').click());
  await page.waitForTimeout(3800);
  await page.screenshot({ path: resolve(outDir, 'qa_mobile_court.png') });
  await page.evaluate(() => document.getElementById('openMaking').click());
  await page.waitForTimeout(1200);
  await page.screenshot({ path: resolve(outDir, 'qa_mobile_drawer.png') });
});

await browser.close();
console.log('QA done');
