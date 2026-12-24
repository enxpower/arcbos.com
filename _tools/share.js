// Make the 1200x630 share pictures and the icons. Needs Node.js with Playwright.
//   node _tools/share.js
// Run after changing a "share" text in _src/. The site build itself does not need it.
const fs = require("fs"), path = require("path"), http = require("http");
const { chromium } = require("playwright");
const root = path.join(__dirname, "..");
const langs = JSON.parse(fs.readFileSync(root + "/_src/site.json")).languages;
const TYPES = { ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".woff2": "font/woff2", ".css": "text/css" };
const server = http.createServer((q, r) => {
  const file = path.join(root, path.normalize(decodeURIComponent(q.url)));
  if (!file.startsWith(root + "/assets")) return r.writeHead(200, { "content-type": "text/html" }).end("<!doctype html>");
  r.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream" }).end(fs.readFileSync(file));
});
const card = (lang, title, label, photo) => `<!doctype html><html lang="${lang === "zh" ? "zh-CN" : lang}"><link rel="stylesheet" href="/assets/css/site.css"><style>
body{display:block;width:1200px;height:630px;min-height:0;overflow:hidden;background:#0D0F11;position:relative}
.photo{position:absolute;right:0;top:0;width:770px;height:433px}
.logo{position:absolute;left:56px;top:52px;width:229px;height:68px}
h1{position:absolute;left:56px;bottom:46px;width:1088px;max-width:none;font-size:${photo ? 60 : 96}px!important;line-height:1.14!important}
.tag{position:absolute;right:16px;bottom:213px;background:#0D0F11;color:#F4F6F7;font:600 38px/1 var(--sans);padding:14px 18px;border-radius:4px}
</style><body class="dark">${photo ? '<img class="photo" src="/assets/img/snowbot-lights-1672.jpg">' : ""}
<img class="logo" src="/assets/logo/arcbos-logo-dark.svg"><h1>${title}</h1>${photo ? `<div class="tag">${label}</div>` : ""}`;
server.listen(0, async () => {
  const base = "http://localhost:" + server.address().port + "/";
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  const shot = async (html, file) => {
    await page.goto(base);
    await page.setContent(html, { waitUntil: "networkidle" });
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: file });
  };
  for (const lang of langs) {
    const text = JSON.parse(fs.readFileSync(`${root}/_src/${lang}.json`));
    for (const name of Object.keys(text)) {
      if (text[name].share) await shot(card(lang, text[name].share.replace(/(?<=\S)\|(?=\S)/g, "<wbr>"), text.common["share.label"], !["privacy", "terms"].includes(name)), `${root}/assets/og/${name}-${lang}.png`);
    }
  }
  for (const size of [48, 180, 512]) {
    await page.setViewportSize({ width: size, height: size });
    await shot(`<!doctype html><body style="margin:0;background:#0D0F11"><img src="/assets/logo/favicon.svg" style="display:block;width:${size * 0.82}px;margin:${size * 0.09}px">`, `${root}/assets/logo/icon-${size}.png`);
  }
  // An .ico file is a short header followed by the PNG itself.
  const png = fs.readFileSync(`${root}/assets/logo/icon-48.png`), head = Buffer.from([0, 0, 1, 0, 1, 0, 48, 48, 0, 0, 1, 0, 32, 0, 0, 0, 0, 0, 22, 0, 0, 0]);
  head.writeUInt32LE(png.length, 14);
  fs.writeFileSync(root + "/favicon.ico", Buffer.concat([head, png]));
  await browser.close();
  server.close();
});
