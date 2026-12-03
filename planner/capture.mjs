// Grab planner frames with headless Chromium.
// Usage: node planner/capture.mjs SHOT OUTDIR [t1 t2 ...]
//   with times: grab only those (peek); without: grab every frame of the plan as fNNNN.png
import { createServer } from "node:http";
import { readFile, mkdir } from "node:fs/promises";
import { extname, join, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require("playwright")); }
catch { ({ chromium } = require(join(process.execPath, "../../lib/node_modules/playwright"))); }

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const [shot, outdir, ...times] = process.argv.slice(2);
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".png": "image/png" };

const server = createServer(async (req, res) => {
  try {
    const p = join(ROOT, decodeURIComponent(new URL(req.url, "http://x").pathname));
    if (!p.startsWith(ROOT)) throw new Error("outside");
    res.writeHead(200, { "content-type": TYPES[extname(p)] || "application/octet-stream" });
    res.end(await readFile(p));
  } catch { res.writeHead(404); res.end(); }
}).listen(0, "127.0.0.1");
await new Promise((r) => server.once("listening", r));

await mkdir(outdir, { recursive: true });
const browser = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
const page = await browser.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 1 });
page.on("pageerror", (e) => console.error("pageerror:", e.message));
await page.goto(`http://127.0.0.1:${server.address().port}/planner/index.html?shot=${shot}&capture=1`);
await page.waitForFunction("window.plannerReady === true", null, { timeout: 60000 });
const canvas = page.locator("canvas");
const plan = await page.evaluate("window.plan");
const list = times.length ? times.map(Number) : [...Array(Math.round(plan.duration * plan.fps)).keys()].map((f) => f / plan.fps);
for (let i = 0; i < list.length; i++) {
  await page.evaluate(`window.renderAt(${list[i]})`);
  const name = times.length ? `peek_${list[i]}.png` : `f${String(i).padStart(4, "0")}.png`;
  await canvas.screenshot({ path: join(outdir, name) });
}
await browser.close();
server.close();
console.log(`captured ${list.length} -> ${outdir}`);
